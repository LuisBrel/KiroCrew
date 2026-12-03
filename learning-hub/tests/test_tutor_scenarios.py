"""The normal Tutor prompt and shared renderer agree on finite, non-scoring scenarios."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from backend import gateway_routes
from backend import coaching_engine
from backend import render_bridge as rb
from backend import tutor_modes


@pytest.mark.parametrize(("course", "topic", "simulator"), [
    ("math-analysis", "geometric series", "series-ratio-plot"),
    ("statistics", "Bayes", "bayes-explorer"),
    ("computer-vision", "convolution", "conv2d-stepper"),
    ("sql-databases", "left join", "sql-join-explorer"),
    ("python", "scope", "scope-frame-stepper"),
    ("oop-functional-python", "MRO", "mro-dispatch-stepper"),
    ("artificial-intelligence", "BFS", "search-mdp-stepper"),
    ("german", "word order", "german-syntax-builder"),
    ("german-c1", "Satzklammer", "german-syntax-builder"),
    ("spanish", "ser and estar", "spanish-contrast-lab"),
    ("cloud-computing", "redundancy", "cloud-sla-architecture-sim"),
    ("interdisciplinary-knowledge", "evidence and inference", "argument-evidence-mapper"),
    ("communication-business", "negotiation", "comm-framework-studio"),
])
def test_explicit_course_explorers_work_without_an_open_section(course, topic, simulator):
    features = coaching_engine._course_features(
        course, outline=None, section=None, unit=None, history=False, tool_grants=(f"@learning-hub:{course}",))
    assert "open_section" not in features["allowlisted_actions"]
    message = f"Give me an interactive example of {topic}."
    for approach in ("default", "guided", "coach", "apply"):
        assert tutor_modes.requested_explorer(course, message, features, approach) == simulator
    assert tutor_modes.requested_explorer(course, message + " Wait for my answer.", features, "guided") is None
    assert tutor_modes.requested_explorer(course, message, features, "case_study") is None
    assert tutor_modes.requested_explorer(course, message, {}, "default") is None


def test_brief_explanation_keeps_the_explicit_explorer_deliverable():
    message = ("Give me an interactive geometric series ratio explorer with first term 1, "
               "starting ratio 0.5 and 12 terms. Keep the explanation brief.")
    brief = {"available_tools": {"simulators": ["series-ratio-plot"]}}
    frame = tutor_modes.coaching_frame("default", "manual", brief, course_id="math-analysis",
                                      user_message=message, intent="teaching")
    assert "explicit reply scope" in frame
    assert "working fenced JSON block" in frame
    assert '"sim_id"' in frame and "series-ratio-plot" in frame

    plain = tutor_modes.coaching_frame("default", "manual", brief, course_id="math-analysis",
                                      user_message=message + " No widgets.", intent="teaching")
    assert "lh-sim" not in plain


SWITCH = ('Let me switch between a vent fully open and fully closed on a greenhouse airflow diagram. '
          'Assume outside air is cooler and the fan is off.')
REVEAL = ('Ask me to predict first which spoon handle feels warm sooner in the same cup of warm water. '
          'Put the explanation behind a reveal button I can press.')
REVEAL_DATA = {"mode": "reveal", "title": "Spoon handles", "prompt": "Which handle warms sooner?",
               "text": "With comparable dimensions, the metal handle usually transfers heat faster."}


def fence(data):
    return "```lh-scenario\n" + json.dumps(data) + "\n```"


@pytest.mark.parametrize(('course', 'message', 'expected'), [
    ('interdisciplinary-knowledge', SWITCH, 'compare'),
    ('interdisciplinary-knowledge', 'A diagram I can switch from June to December.', 'compare'),
    ('interdisciplinary-knowledge', REVEAL, 'reveal'),
    ('communication-business', 'Dos botones para comparar un plazo fijo con una fecha estimada.', 'compare'),
    ('cloud-computing', 'Provide an interactive comparison of the two billing calendars.', 'compare'),
    ('interdisciplinary-knowledge', 'Compare the two greenhouse vents.', None),
    ('interdisciplinary-knowledge', 'Help me choose between ventilators.', None),
    ('interdisciplinary-knowledge', 'Use only the table below. ' + SWITCH, None),
    ('interdisciplinary-knowledge', SWITCH + ' Just text, please.', None),
    ('interdisciplinary-knowledge', SWITCH + ' Skip the controls.', None),
    ('interdisciplinary-knowledge', REVEAL + ' Wait for my attempt.', None),
    ('interdisciplinary-knowledge', REVEAL + ' I want to work through it independently.', None),
    ('interdisciplinary-knowledge', SWITCH + ' Actually give me a slider.', None),
    ('interdisciplinary-knowledge', 'Can I tap a control to sort the cards?', None),
    ('interdisciplinary-knowledge', 'An interactive comparison that can run my code.', None),
    ('spanish', 'Pídeme que escriba mis propias frases. ' + REVEAL, None),
])
def test_scope_is_selected_for_explicit_finite_intent(course, message, expected):
    assert tutor_modes.requested_scenario(course, message, {}) == expected


@pytest.mark.parametrize('local', [False, True])
def test_native_turn_prompt_adds_the_same_scenario_contract_for_either_provider(monkeypatch, local):
    course = 'interdisciplinary-knowledge'
    record = {'course': {'title': 'Interdisciplinary Knowledge'}}
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-scenario-test', messages=[])
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *a, **k: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *a, **k: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *a, **k: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *a, **k: None)

    def build(message, *, mode='default', resource=False):
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
            None, course, record, selected, slot, mode, message, resource=resource,
            local_source={} if local else None, reply_metadata=metadata))
        return prompt, metadata

    prompt, metadata = build(REVEAL)
    assert metadata == {'learningHubRequestedScenario': 'reveal'}
    assert prompt.count('```lh-scenario') == 1
    assert 'Keep the title, prompt and surrounding reply free of the solution' in prompt
    assert 'If the learner asks for a hint, leave the answer out entirely' in prompt
    for prompt, metadata in (build('Use only this message: ' + SWITCH), build(SWITCH, resource=True),
                             build(SWITCH, mode='portfolio'), build(SWITCH + ' Plain text only.')):
        assert '```lh-scenario' not in prompt and 'learningHubRequestedScenario' not in metadata
    assert tutor_modes.requested_scenario('sql-databases', 'An interactive comparison of left join and inner join.',
                                          {'simulators': ['sql-join-explorer']}) is None


def test_reveal_is_only_rendered_for_a_completed_authorized_mode_and_preserves_surrounding_prose():
    text = 'Make a prediction.\n\n' + fence(REVEAL_DATA)
    actual = rb.render_request({'items': [{'id': 'a', 'text': text, 'scenario': 'reveal'}, {'id': 'b', 'text': text}]})
    authorized, ordinary = (row['html'] for row in actual['items'])
    assert '<details><summary>Reveal explanation</summary>' in authorized
    assert 'Make a prediction.' in authorized and REVEAL_DATA['text'] in authorized
    assert 'Make a prediction.' in ordinary and REVEAL_DATA['text'] not in ordinary
    assert 'lh-scenario' not in ordinary and 'lh-scenario' not in rb.render_text(text[:-3])['html']
    assert REVEAL_DATA['text'] not in rb.render_text(text, scenario='reveal', engines={})['html']
    assert 'Make a prediction.' in rb.render_text(fence(REVEAL_DATA) + '\n\nMake a prediction.')['html']


@pytest.mark.parametrize('data', [
    {**REVEAL_DATA, 'onClick': 'alert(1)'},
    {**REVEAL_DATA, 'text': 'x' * 1_201},
    {**REVEAL_DATA, 'title': ''},
    {'mode': 'compare', 'title': 'Cases', 'states': [{'label': 'Same', 'text': 'A'}, {'label': 'same ', 'text': 'B'}]},
    {'mode': 'compare', 'title': 'Cases', 'states': [{'label': str(i), 'text': 'Case'} for i in range(5)]},
])
def test_invalid_fields_never_render_as_a_widget_or_answer_dump(data):
    html = rb.render_text(fence(data), scenario=data['mode'])['html']
    assert 'could not be displayed' in html and '<details' not in html and REVEAL_DATA['text'] not in html


def test_comparison_opens_first_state_escapes_text_and_uses_the_existing_svg_renderer():
    flow = {'kind': 'flow', 'title': 'Air path', 'alt_text': 'An inlet, a vent and an outlet.',
            'nodes': ['Inlet', 'Open vent', 'Outlet']}
    data = {'mode': 'compare', 'title': '<b>Two cases</b>', 'states': [
        {'label': 'Vent open', 'text': '<script>alert(1)</script>', 'visual': flow},
        {'label': 'Vent closed', 'text': 'Air path stops here.', 'visual': {'kind': 'image_asset', 'src': 'https://x.invalid'}},
    ]}
    reply = fence(data) + '\n\n' + fence(data) + '\n\n````markdown\n' + fence(data) + '\n````'
    html = rb.render_text(reply, scenario='compare')['html']
    assert rb.safe_fragment(html)
    assert html.count('data-part="scenario"') == 1 and html.count('<details open>') == 1
    assert '<script>' not in html and '&lt;script&gt;alert(1)&lt;/script&gt;' in html
    assert 'class="lh-visual"' in html and 'An inlet, a vent and an outlet.' in html
    assert 'Air path stops here.' in html and 'https://x.invalid' in html  # Quoted outer code still reads as code.
    assert 'https://x.invalid' not in rb.render_text(fence(data), scenario='compare')['html']


@pytest.mark.parametrize("message,contract", [
    ("Let me change the starting note from C to D. Can I predict the notes before you reveal them?", '"answer"'),
    ("Can I change the material from copper to glass? I want to predict the result before the reveal.", '"answer"'),
    ("Start with a green light, then let me add blue followed by red. Show the color.", '"swatch"'),
])
def test_explicit_finite_choices_offer_the_matching_contract(message, contract):
    assert tutor_modes.requested_scenario("interdisciplinary-knowledge", message, {}) == "compare"
    assert contract in tutor_modes.scenario_guidance("compare", message)
    for suffix in (" Text only.", " I want to work through it independently.", " Wait for my reply.", " Wait until I answer."):
        assert tutor_modes.requested_scenario("interdisciplinary-knowledge", message + suffix, {}) is None


@pytest.mark.parametrize("message", [
    "Let me change the pressure from 100 to 200 kPa. Let me predict the result before you reveal it.",
    "Start with red paint, then let me add green and then blue.",
    "Start with green light, then let me add red and adjust the intensity.",
    "I want to change from one school to another. What are the options?",
])
def test_continuous_and_unrequested_choices_do_not_select_a_finite_card(message):
    assert tutor_modes.requested_scenario("interdisciplinary-knowledge", message, {}) is None


def test_prediction_keeps_the_swatch_hidden_and_validates_each_color():
    spec = {"mode": "compare", "title": "Colors of light", "states": [
        {"label": "Green", "text": "The emitter glows green.", "swatch": "#00ff00"},
        {"label": "Green + blue", "text": "Predict the color.", "answer": "Both make cyan.", "swatch": "#00ffff"},
    ]}
    html = rb.render_text(fence(spec), scenario="compare")["html"]
    assert rb.safe_fragment(html) and 'fill="#00ff00"' in html
    assert 'Reveal answer</summary><div class="lh-scenario-body" hidden><p>Both make cyan.' in html
    assert 'fill="#00ffff"' in html
    for bad in (True, {}, "cyan", "#00ffff;background:url(https://example.invalid)"):
        spec["states"][1]["swatch"] = bad
        result = rb.render_text(fence(spec), scenario="compare")["html"]
        assert "could not be displayed" in result and "Both make cyan." not in result


def test_open_example_can_leave_its_optional_answer_empty():
    data = {"mode": "compare", "title": "Scale transposition", "states": [
        {"label": "Given scale", "text": "Start in C.", "answer": ""},
        {"label": "New scale", "text": "Predict the accidentals.", "answer": "F sharp and C sharp."},
    ]}
    reply = rb.render_text(fence(data), scenario="compare")["html"]
    assert 'data-mode="compare"' in reply and reply.count("Reveal answer") == 1
    assert 'hidden><p>F sharp and C sharp.</p>' in reply
