"""Verify native dispatch is bound to the exact subtraction practice inputs."""

import asyncio
from types import SimpleNamespace

import pytest

from backend import tutor_fold


EXACT = ('Build a visual Step button to compare a left fold and a right fold using subtraction on [4, 1, 2] with a '
         'starting value of 10. Define the two conventions in the display and show each actual operation as I step. '
         'Let me predict each final total before I reveal it. If a live panel is unavailable, give me one self-contained '
         'HTML file or code block I can open locally.')
ALTERNATE = ('Make a stepper comparing right and left folds with subtraction on `[−3, 0, +7,]`. Start at `−2` and '
             'reveal each total separately.')


@pytest.mark.parametrize(('question', 'values', 'start'), [
    (EXACT, [4, 1, 2], 10), (ALTERNATE, [-3, 0, 7], -2),
    ('Step through left and right folds using subtraction of [0]. Initial accumulator: +9. Reveal each total.', [0], 9),
    ('Step through left and right folds using subtraction on [-99,99,-99,99,1,1,1,1]. Start = -99. Reveal.',
     [-99, 99, -99, 99, 1, 1, 1, 1], -99),
])
def test_selects_bounded_literal_examples(question, values, start):
    assert tutor_fold.select('oop-functional-python', question, 'default', 'default') == {'values': values, 'start': start}


@pytest.mark.parametrize('question', [
    EXACT.replace('[4, 1, 2]', '[]'),
    EXACT.replace('[4, 1, 2]', '[-100, 1, 2]'),
    EXACT.replace('[4, 1, 2]', '[1, 2, 3, 4, 5, 6, 7, 8, 9]'),
    EXACT.replace('[4, 1, 2]', '[4*2, 1, 2]'),
    EXACT.replace('[4, 1, 2]', '[4.0, 1, 2]'),
    EXACT.replace('[4, 1, 2]', '[4, 1, [2]]'),
    EXACT.replace('[4, 1, 2]', '[4, True, 2]'),
    EXACT.replace('of 10.', 'of 1/2.'),
    EXACT.replace('of 10.', 'of 10 - 2.'),
    EXACT.replace('of 10.', 'of 10.5.'),
    EXACT + ' Use [8, 9] too.',
    EXACT + ' Start at 20.',
    EXACT.replace('subtraction', 'addition'),
    EXACT + ' Then compare multiplication.',
    EXACT.replace('a right fold', 'another left fold'),
    EXACT.replace('I reveal it', 'I ask for it'),
    EXACT + ' No stepper.',
    EXACT + ' Text only.',
    'Use only the excerpt below. ' + EXACT,
    EXACT + ' Let me solve it without any help.',
    '```python\n' + EXACT + '\n```',
    'Correct the first two right-fold operations and explain why reversing the list alone is insufficient.',
])
def test_rejects_ambiguous_or_out_of_scope_requests(question):
    assert tutor_fold.select('oop-functional-python', question, 'default', 'default') is None


@pytest.mark.parametrize('local', [False, True])
def test_gateway_attaches_fold_to_the_current_course_and_keeps_totals_withheld(monkeypatch, local):
    from backend import gateway_routes

    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-fold-test', messages=[])
    record = {'course': {'title': 'Object-Oriented and Functional Python'}}
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    for course, mode, resource, mounts in [
        ('oop-functional-python', 'default', False, True), ('oop-functional-python', 'auto', False, True),
        ('oop-functional-python', 'coach', False, False), ('oop-functional-python', 'default', True, False),
        ('python', 'default', False, False),
    ]:
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, course, record, selected, slot, mode, EXACT,
            resource=resource, local_source={} if local else None, reply_metadata=metadata))
        assert metadata.get('learningHubFold') == ({'values': [4, 1, 2], 'start': 10} if mounts else None)
        assert ('without listing the arithmetic trace, supplying either total' in prompt) is mounts
        if mounts:
            assert 'learningHubRequestedExplorer' not in metadata and 'learningHubRequestedScenario' not in metadata
