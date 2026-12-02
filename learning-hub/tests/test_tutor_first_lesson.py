"""A signed first lesson is scoped to a fresh, explicit start through each course route."""

import asyncio
import json
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend import gateway_routes as route, tutor_first_lesson as starter
from backend.course_catalog import COURSES, COURSE_TITLES


OPENERS = {
    'math-analysis': 'I want to learn the foundations of math from scratch. Please start teaching me.',
    'python': 'I want to learn Python, but I have never programmed in anything. Can we start at the very beginning?',
    'german': 'I want to learn to speak German from scratch. I don’t know any German yet. Can we start?',
    'cloud-computing': 'I’m completely new to cloud computing. I use a phone and laptop, but I’ve never dealt with servers. '
                       'Could you start teaching me from there?',
}
FOLLOWUPS = {
    'math-analysis': 'I can count the buttons, but I get mixed up when I see 8 − 3. I thought I should keep the 3 buttons '
                     'and take away the 8. Can you show me what the numbers mean?',
    'python': 'I tried name = "Mia" and then print("name"). It wrote name. I thought the computer already knew I meant Mia. '
              'What am I missing?',
    'german': 'I keep saying Ich bin aus Nora when I want to say my name. I thought aus was the word I needed. '
              'Can you fix just that bit?',
    'cloud-computing': 'If the photo is stored online and I turn Wi-Fi off on my phone, does that delete the photo or just '
                       'stop me seeing it? Assume the phone has no mobile data and hasn’t downloaded a copy.',
}
GENERIC = "I'm completely new to this course. Please teach me from scratch."
TOPIC = 'P0.17'
GUIDE = {'unit': 'u7', 'section': TOPIC}
MARKER = 'ADVANCED SECTION MARKER'


def selected_slot(course, messages=()):
    key = f'learning-{course}-new'
    selected = {'id': 'new', 'topic_id': TOPIC, 'guide_location': GUIDE, 'slot_key': key,
                'carry_context': True, 'agent': f'learning-hub--{course}'}
    slot = SimpleNamespace(key=key, running=False, messages=list(messages), model='')
    slot.append = lambda role, content, *, meta=None: slot.messages.append({'role': role, 'content': content, 'meta': meta})
    record = {'course': {'title': COURSE_TITLES[course], 'topics': [{'id': TOPIC, 'title': MARKER}]},
              'progress': {'sessions': [selected]}}
    return selected, slot, record


def expect_card(course, question, metadata):
    card = metadata[starter.KEY]
    assert card['course'] == course and card['request'] == question
    assert card['scope'] == [TOPIC, 'u7', TOPIC]
    assert card['check'].count('?') == 1 and card['check'].endswith('?')
    assert all(0 < len(card[key]) <= 160 for key in ('title', 'idea', 'example', 'check'))
    return card


@pytest.mark.parametrize('course', COURSES)
def test_signed_send_dispatches_exact_starter_for_each_registered_course(monkeypatch, tmp_path, course):
    question = OPENERS.get(course, GENERIC)
    selected, slot, record = selected_slot(course)
    state = SimpleNamespace(_background_tasks=set(), push_slots_update=lambda: None)
    hub = SimpleNamespace(resume=lambda course_id: record if course_id == course else pytest.fail('foreign course'))
    verified = {'agent': selected['agent'], 'tool_grants': (f'@learning-hub:{course}',)}
    monkeypatch.setattr(route, '_admit', AsyncMock(return_value=(course, verified)))
    monkeypatch.setattr(route, 'load_hub', lambda: (hub, {'state_root': tmp_path}))
    monkeypatch.setattr(route, '_slot', AsyncMock(return_value=(state, slot)))
    monkeypatch.setattr(route, 'check_slot', lambda *args: None)
    monkeypatch.setattr(route, 'inspect_host', lambda course_id: verified if course_id == course else pytest.fail('foreign course'))
    monkeypatch.setattr(route, 'with_model_choice', lambda current, *args: current)
    monkeypatch.setattr(route, 'read_effort_choice', lambda key: None)
    monkeypatch.setattr(route, '_slot_effort_capabilities', lambda *args: (False, []))
    monkeypatch.setattr(route, 'course_outline', lambda *args, **kwargs: pytest.fail('read unrelated guide'))
    monkeypatch.setattr(route._coaching_engine, 'build_course_brief', lambda *args, **kwargs: pytest.fail('read course brief'))
    monkeypatch.setattr(route._history_grants, 'issue', lambda *args: pytest.fail('issued history grant'))
    monkeypatch.setattr(route._tutor_context, 'remember', lambda *args: None)
    monkeypatch.setattr(route._tutor_decisions, 'read', lambda key: {'mode': 'auto'})
    monkeypatch.setattr(route._tutor_decisions, 'record_turn', lambda *args, **kwargs: {})
    runner = AsyncMock()

    async def dispatch(turn, **kwargs):
        await turn

    monkeypatch.setitem(sys.modules, 'kiro_crew.dashboard.chat_runner', SimpleNamespace(_run_chat=runner))
    monkeypatch.setitem(sys.modules, 'kiro_crew.dashboard.turn_dispatch', SimpleNamespace(bounded_chat_turn=dispatch))
    request = SimpleNamespace(json=AsyncMock(return_value={'slot_key': slot.key, 'message': question}))

    async def send():
        assert (await route.send(request)).status == 200
        await slot.task

    asyncio.run(send())
    runner.assert_awaited_once()
    assert runner.await_args.args[:2] == (state, slot)
    assert len(slot.messages) == 1
    row = slot.messages[0]
    assert (row['role'], row['content']) == ('user', question)
    card = expect_card(course, question, row['meta'])
    prompt = runner.await_args.args[2]
    lesson = _shown_lesson(prompt)
    assert lesson['idea'] == card['idea'] and lesson['example'] == card['example'] and lesson['check'] == card['check']
    assert 'Reply only with Ready' in prompt
    assert TOPIC not in prompt and MARKER not in prompt and '<section_reference>' not in prompt
    assert prompt.endswith('Learner message:\n' + question)


def _shown_lesson(prompt):
    assert prompt.count('<shown_first_lesson>') == 1
    return json.loads(prompt.split('<shown_first_lesson>\n', 1)[1].split('\n</shown_first_lesson>', 1)[0])


@pytest.fixture
def prompt(monkeypatch):
    monkeypatch.setattr(
        route, 'course_outline', lambda *args, **kwargs: {'source': 'published', 'units': [
            {'id': 'u7', 'title': MARKER, 'sections': [{'id': TOPIC, 'title': MARKER}]}]},
    )
    monkeypatch.setattr(route._render_bridge, 'teaching_reference', lambda *args, **kwargs: {'summary': MARKER})
    monkeypatch.setattr(route._tutor_references, 'select', lambda *args: [])
    monkeypatch.setattr(route._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_context, 'earlier_study', lambda *args: {})

    def build(course, question, messages=(), *, mode='auto', scope=None, resource=False):
        selected, slot, record = selected_slot(course, messages)
        if scope is not None:
            selected['guide_location'] = scope
        metadata = {}
        text, *_ = asyncio.run(route._turn_prompt(None, course, record, selected, slot, mode, question,
                                                   resource=resource, local_source={}, reply_metadata=metadata))
        return text, metadata

    return build


@pytest.mark.parametrize('course', OPENERS)
def test_local_starter_and_first_feedback_use_the_exact_card_instead_of_unrelated_topic(prompt, course):
    question = OPENERS[course]
    opening, metadata = prompt(course, question)
    expect_card(course, question, metadata)
    starter_row = {'role': 'user', 'content': question, 'meta': metadata}
    reply = {'role': 'assistant', 'content': 'This provider companion is not the visible lesson.'}
    feedback, feedback_metadata = prompt(course, FOLLOWUPS[course], [starter_row, reply])
    assert starter.KEY not in feedback_metadata and feedback_metadata.get(starter.CONTINUATION_KEY) is True
    assert _shown_lesson(feedback) == _shown_lesson(opening)
    assert 'make the smallest correction using their numbers or wording' in feedback
    assert TOPIC not in feedback and MARKER not in feedback and '<section_reference>' not in feedback
    assert 'Reply only with Ready' not in feedback
    assert feedback.endswith('Learner message:\n' + FOLLOWUPS[course])


@pytest.mark.parametrize('question,mode,resource', [
    ("I'm new to math. Explain why 8−3 is 5 with buttons.", 'auto', False),
    (OPENERS['math-analysis'] + ' No activity.', 'auto', False),
    (OPENERS['math-analysis'] + ' Reply in German.', 'auto', False),
    (OPENERS['math-analysis'] + ' Give me a diagnostic first.', 'auto', False),
    (OPENERS['math-analysis'] + ' Use only the excerpt below.', 'auto', False),
    ('Ich möchte Mathe von Grund auf lernen. Kannst du anfangen?', 'auto', False),
    (OPENERS['math-analysis'], 'guided', False),
    (OPENERS['math-analysis'], 'coach', False),
    (OPENERS['math-analysis'], 'auto', True),
])
def test_specific_manual_nonenglish_and_source_paths_remain_normal(prompt, question, mode, resource):
    text, metadata = prompt('math-analysis', question, mode=mode, resource=resource)
    assert starter.KEY not in metadata and '<shown_first_lesson>' not in text


def test_new_location_new_topic_and_unsigned_history_keep_normal_scope(prompt):
    course = 'math-analysis'
    opening = OPENERS[course]
    _, metadata = prompt(course, opening)
    row = {'role': 'user', 'content': opening, 'meta': metadata}
    for question, messages, scope in (
        ('Switch to inequalities and explain interval notation.', [row], None),
        ('Use only my current message. Explain what I wrote.', [row], None),
        (FOLLOWUPS[course], [row], {'unit': 'u7', 'section': 'different'}),
        (FOLLOWUPS[course], [{**row, 'meta': {}}], None),
        (FOLLOWUPS[course], [row, {'role': 'user', 'content': 'The answer is seven.'}], None),
    ):
        text, meta = prompt(course, question, messages, scope=scope)
        assert not meta.get(starter.CONTINUATION_KEY) and '<shown_first_lesson>' not in text
        assert 'Use only my current message' in question or MARKER in text


def test_second_followup_keeps_the_starter_scope_and_independent_task_boundary(prompt):
    course = 'math-analysis'
    opening = OPENERS[course]
    _, meta = prompt(course, opening)
    first = {'role': 'user', 'content': opening, 'meta': meta}
    _, continuation = prompt(course, FOLLOWUPS[course], [first])
    second = {'role': 'user', 'content': FOLLOWUPS[course], 'meta': continuation}
    request = ('Show how to keep track of eight buttons, two more and then three removed. '
               'Give me one fresh one to do on my own.')
    text, condition = prompt(course, request, [first, second])
    assert condition.get(starter.CONTINUATION_KEY) is True
    assert '<shown_first_lesson>' in text and MARKER not in text
    assert "Keep the new task's method, setup, hints and solution out" in text
    text, _ = prompt(course, 'What is the next topic?', [first, second, {'role': 'user', 'content': request, 'meta': condition}])
    assert '<shown_first_lesson>' not in text
