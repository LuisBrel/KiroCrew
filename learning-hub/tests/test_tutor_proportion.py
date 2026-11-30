"""Validated numeric exercises follow the ordinary Tutor scenario contract."""
import asyncio
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from backend import gateway_routes
from backend import render_bridge as rb
from backend import tutor_modes


CONTOUR = ('Two hills rise 60 m. Hill A runs 200 m and Hill B runs 600 m. '
           'Can I change the horizontal distance and see which hill gets steeper?')
LEVER = ('Put a 4 N force 0.30 m left of a lever pivot and let me move a 2 N force on the right. '
         'Can I predict the balance point and then check my answer?')
PRICE = 'Use a slider to adjust the quantity at a unit price of €2.40 and compare the total to a €18 budget.'
SPEED = 'Let me vary the travel time at a fixed speed of 18 km/h and see the distance.'
SPEC = {'mode': 'proportion', 'title': 'Contour gradients', 'operation': 'constant-over-input',
        'input': {'label': 'Hill A horizontal run', 'unit': 'm', 'min': 100, 'max': 800, 'step': 25, 'value': 200},
        'constant': {'label': 'Vertical rise', 'unit': 'm', 'value': 60},
        'result': {'label': 'Hill A gradient', 'unit': '%', 'format': 'percent'},
        'reference': {'label': 'Hill B gradient', 'value': 0.1}}


def fence(data):
    return '```lh-scenario\n' + json.dumps(data) + '\n```'


@pytest.mark.parametrize(('question', 'expected'), [
    (CONTOUR, 'proportion'), (LEVER, 'proportion'), (PRICE, 'proportion'), (SPEED, 'proportion'),
    ('Let me adjust 4 in the directly proportional relationship with a fixed factor.', 'proportion'),
    ('Explain why the elevation over 200 m gives a steeper slope.', None),
    ('Show me a slider to vary 3 in a quadratic.', None),
    ('Give me two independent sliders to adjust the terrain elevation and the horizontal run at 50 m.', None),
    ('Use a slider for a unit price of €2 and let me drag and drop expense items.', None),
    ('Slide between dates.', None), ('Give me a slider to change the elevation.', None),
    ('A cycle route is 54 km. Compare its speed at 2 hours. Do not use a slider.', None),
    (PRICE + ' No number inputs, please.', None),
    (PRICE + ' Plain text only.', None), (PRICE + ' Skip the controls.', None),
    ('Use only the table below. ' + CONTOUR, None), (LEVER + ' Wait for my attempt.', None),
    (LEVER + ' Let me work through it independently.', None),
])
def test_routes_only_supported_adjustment_requests(question, expected):
    assert tutor_modes.requested_scenario('interdisciplinary-knowledge', question, {}) == expected


@pytest.mark.parametrize('local', [False, True])
def test_ordinary_tutor_provider_receives_bound_contract(monkeypatch, local):
    course = 'interdisciplinary-knowledge'
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-proportional-test', messages=[])
    record = {'course': {'title': 'Interdisciplinary Knowledge'}}
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *a, **k: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *a, **k: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *a, **k: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *a, **k: None)

    for question, mode, resource, expected in ((PRICE, 'default', False, True), (LEVER, 'default', False, True),
            ('Use only this message. ' + CONTOUR, 'default', False, False),
            (PRICE, 'portfolio', False, False), (PRICE, 'default', True, False)):
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
            None, course, record, selected, slot, mode, question, resource=resource,
            local_source={} if local else None, reply_metadata=metadata))
        assert metadata.get('learningHubRequestedScenario') == ('proportion' if expected else None)
        assert prompt.count('```lh-scenario') == int(expected)
        if expected:
            assert 'Copy the actual given quantities and units' in prompt
            assert 'The app computes and reveals it locally' in prompt
            assert '"target":"result"' in prompt and 'Use target "input"' in prompt


def test_renderer_emits_only_valid_data_for_an_authorized_completed_mode():
    data = {**SPEC, 'prediction': 'Which slope is steeper?', 'title': '<em>Hill slopes</em>'}
    content = 'Use rise over horizontal run.\n\n' + fence(data) + '\n\n' + fence(data)
    result = rb.render_request({'items': [{'id':'a','text':content,'scenario':'proportion'},
                                          {'id':'b','text':content}, {'id':'c','text':content,'scenario':'compare'}]})
    yes, no, other = (item['html'] for item in result['items'])
    assert rb.safe_fragment(yes)
    assert 'Use rise over horizontal run.' in yes and 'Use rise over horizontal run.' in no
    assert yes.count('data-part="proportion"') == 1 and 'data-mode="proportion"' in yes
    assert '&lt;em&gt;Hill slopes&lt;/em&gt;' in yes and '&quot;operation&quot;' in yes
    assert 'data-part="proportion"' not in no + other and 'Which slope is steeper?' not in no + other
    assert 'lh-scenario' not in rb.render_text(fence(data)[:-3], scenario='proportion')['html']


def test_percent_format_supplies_a_blank_unit_for_either_adjusted_hill():
    data = deepcopy(SPEC)
    data['input'].update(label='Hill B horizontal distance', value=600, step=50)
    data['result'].update(label='Hill B average grade', unit='')
    data['reference'].update(label='Hill A average grade (200 m)', value=0.3)
    html = rb.render_text(fence(data), scenario='proportion')['html']
    assert 'data-mode="proportion"' in html and '&quot;unit&quot;: &quot;%&quot;' in html
    assert 'Hill B horizontal distance' in html and 'Hill A average grade (200 m)' in html


def test_input_prediction_requires_a_fixed_reference_and_known_target():
    data = {**SPEC, 'prediction': {'target': 'input', 'prompt': 'Which run will match the other slope?'}}
    actual = rb.render_text(fence(data), scenario='proportion')['html']
    assert 'data-mode="proportion"' in actual and '&quot;target&quot;: &quot;input&quot;' in actual
    del data['reference']
    assert 'could not be displayed' in rb.render_text(fence(data), scenario='proportion')['html']
    data['prediction']['target'] = 'result'
    assert 'data-mode="proportion"' in rb.render_text(fence(data), scenario='proportion')['html']


@pytest.mark.parametrize(('key', 'value'), [
    ('operation', 'eval'), ('operation', []), ('constant.value', True), ('constant.value', float('nan')),
    ('constant.value', 2_000_000), ('input.value', 212), ('input.step', 0), ('input.min', 0),
    ('input.max', 806), ('input.step', 0.01), ('input.label', ''), ('reference.value', '0.1'),
    ('result.unit', 'm'), ('result.unit', None), ('prediction', {'html':'<script>alert(1)</script>'}),
    ('prediction', {'target':'both','prompt':'Guess'}), ('onClick', 'alert(1)'),
])
def test_invalid_specs_leave_a_safe_unavailable_note(key, value):
    data = deepcopy(SPEC)
    parent, sep, child = key.partition('.')
    if sep:
        data[parent][child] = value
    else:
        data[parent] = value
    out = rb.render_text(fence(data), scenario='proportion')['html']
    assert 'could not be displayed' in out and 'data-config=' not in out and 'alert(1)' not in out
