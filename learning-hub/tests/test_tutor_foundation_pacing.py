import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes
from backend.course_catalog import COURSES


INTRO = "I'm new to this course. Teach me the first useful idea with a small example."


def user(content):
    return {'role': 'user', 'content': content}


@pytest.fixture
def tutor_prompt(monkeypatch):
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {
        'source': 'published', 'units': [{'id': 'unit-0-foundations', 'title': 'Foundations',
                                         'sections': [{'id': 's-0-1', 'title': 'First lesson'}]}],
    })
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {
        'recommended_mode': {'recommended_mode': 'guided', 'trigger': 'requested_plan'},
    })
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._render_bridge, 'teaching_reference', lambda *args, **kwargs: {
        'definition': 'A relevant qualified course definition.',
    })
    monkeypatch.setattr(gateway_routes._tutor_references, 'select', lambda *args, **kwargs: [])
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)

    def prompt(course, message=INTRO, *, prior=(), mode='auto', local=True):
        selected = {'id': 'new', 'carry_context': False, 'guide_location': {
            'unit': 'unit-0-foundations', 'section': 's-0-1',
        }}
        slot = SimpleNamespace(key=f'foundations-{course}', messages=list(prior))
        return asyncio.run(gateway_routes._turn_prompt(
            None, course, {'course': {'title': course}}, selected, slot, mode, message,
            tools=(f'@learning-hub:{course}',), local_source={} if local else None, reply_metadata={},
        ))

    return prompt


@pytest.mark.parametrize('course', COURSES)
def test_registered_course_starts_a_lesson_from_a_foundation_request(tutor_prompt, course):
    prompt, approach, _, handoff, *_ = tutor_prompt(course)
    assert approach == 'guided' and handoff is None
    assert 'Begin with the first useful idea' in prompt
    assert 'Begin the actual lesson' in prompt and '3 numbered entry paths' not in prompt
    assert 'explain its concrete meaning first, then use a matching course definition' in prompt
    assert 'Discuss guide coverage only when' in prompt and prompt.endswith(INTRO)
    assert prompt.index('</section_reference>') < prompt.index('Omit syllabus IDs')


def test_uses_the_new_example_and_respects_pace_changes_in_the_same_chat(tutor_prompt):
    earlier = [user('I’m just starting sequences. Use a simple example.'),
               {'role': 'assistant', 'content': 'One worked example.'}]
    confused = 'I divided by the last value. Why is that wrong?'
    prompt, *_ = tutor_prompt('math-analysis', confused, prior=earlier, local=False)
    assert "show the corrected step with the learner's own example" in prompt
    advanced = 'Skip the beginner explanation now. Give exactly two equations and the answer.'
    prompt, *_ = tutor_prompt('math-analysis', advanced, prior=earlier)
    assert 'one small, exact example' not in prompt and 'equation count' in prompt
    prompt, *_ = tutor_prompt('math-analysis', 'Can you generalize that to any ε?', prior=[*earlier, user(advanced)])
    assert 'move past introductory pacing' in prompt
    reset = 'Actually, I’ve forgotten what x² means when x is negative. Use x = −3.'
    prompt, *_ = tutor_prompt('math-analysis', reset, prior=[*earlier, user(advanced)])
    assert 'Begin with the first useful idea' in prompt and 'equation count' not in prompt


def test_staged_practice_and_source_only_keep_their_own_boundaries(tutor_prompt):
    prompt, *_ = tutor_prompt('sql-databases', "I've never written SQL. Show what the columns mean. Don't answer yet.")
    assert 'Begin with the first useful idea' in prompt and 'Give only the explanation, hint or worked step' in prompt
    prompt, *_ = tutor_prompt('math-analysis', 'Let me try 2/3 − 1/4 alone. Just tell me what working I should hand in.', prior=[user(INTRO)])
    assert 'Begin with the first useful idea' not in prompt and '<section_reference>' not in prompt
    assert "new task's inputs and what to submit" in prompt and 'Restate the current task' in prompt
    prompt, *_ = tutor_prompt('math-analysis', 'Give me a full roadmap from scratch.', prior=[user(INTRO)])
    assert 'Begin with the first useful idea' not in prompt and 'Provide the requested plan or diagnostic' in prompt
    prompt, *_ = tutor_prompt('math-analysis', 'Use only the text in this message. What does 2 mean here?', prior=[user(INTRO)])
    assert '<tutor_coaching>' not in prompt
