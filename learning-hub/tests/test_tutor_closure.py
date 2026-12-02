"""Bind only a bounded closure example or one explicit adjacent lambda change."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_closure


EXAMPLE = "def make(): followed by indented calls = []; for word in ('mint',-4,'sage'): calls.append(lambda: word); return calls"
QUESTION = f'Build a stepper for {EXAMPLE}. Hide the results until Call all.'
CAPTURE = 'Change just the lambda to lambda word=word: word. Trace the same steps before Call all.'
FENCED = '''Make an interactive example:
```python
def generate():
    readers = []
    for key in [True, 'a, b', None]:
        readers.append(lambda key=key: key)
    return readers
```
'''


def user(content):
    return {'role': 'user', 'content': content}


@pytest.mark.parametrize('question', [QUESTION, FENCED, QUESTION.replace("('mint',-4,'sage')", "( 'sole', )")])
def test_exact_examples_bind(question):
    proof = tutor_closure.select('python', question, 'default', 'default')
    assert proof and set(proof) == {'binding', 'request'}
    assert all(value in question for value in proof.values())
    assert not tutor_closure.select('computer-vision', question, 'default', 'default')


@pytest.mark.parametrize('question', [
    QUESTION.replace('Build a stepper', 'Explain this'),
    QUESTION + ' No stepper this time.',
    'Use only the excerpt below. ' + QUESTION,
    QUESTION.replace('lambda: word', 'lambda: word.upper()'),
    QUESTION.replace('lambda: word', 'lambda word=alternate: word'),
    QUESTION.replace("('mint',-4,'sage')", "('one')"),
    QUESTION.replace("('mint',-4,'sage')", 'make_items()'),
    QUESTION.replace("('mint',-4,'sage')", "(['nested'], 2)"),
    QUESTION.replace("('mint',-4,'sage')", '[0, 1, 2, 3, 4, 5, 6, 7, 8]'),
    FENCED.replace('    return readers', '        return readers'),
    FENCED.replace('    return readers', '    print(readers)\n    return readers'),
    QUESTION + f' And also {EXAMPLE}.',
])
def test_other_source_or_execution_is_unbound(question):
    assert not tutor_closure.select('python', question, 'default', 'default')


def test_delta_is_limited_to_the_previous_user_initializer_and_exact_variable():
    rows = [user(QUESTION), {'role': 'assistant', 'content': 'This can be stepped.'}]
    result = tutor_closure.select('python', CAPTURE, 'default', 'default', rows)
    assert result == {'binding': EXAMPLE, 'request': 'stepper', 'replacement': 'Change just the lambda to lambda word=word: word'}
    assert not tutor_closure.select('python', CAPTURE, 'default', 'default', rows + [user('Explain this in plain text.')])
    assert not tutor_closure.select('python', CAPTURE, 'default', 'default', [{'role': 'assistant', 'content': QUESTION}])
    assert not tutor_closure.select('python', CAPTURE.replace('word', 'other'), 'default', 'default', rows)
    assert not tutor_closure.select('python', CAPTURE.replace('word=word:', 'word=word.upper():'), 'default', 'default', rows)
    assert tutor_closure.select('python', 'Replace the lambda with lambda: key. Trace it.', 'default', 'default', [user(FENCED)])


@pytest.mark.parametrize('local', [False, True])
def test_gateway_attaches_the_guard_and_withholding_guidance(monkeypatch, local):
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-closure-test', messages=[user(QUESTION)])
    record = {'course': {'title': 'Python'}}
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    for question, mode, resource, mounts in [(QUESTION, 'default', False, True), (CAPTURE, 'auto', False, True),
            (CAPTURE, 'coach', False, False), (QUESTION, 'default', True, False)]:
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, 'python', record, selected, slot, mode, question,
            resource=resource, local_source={} if local else None, reply_metadata=metadata))
        expected = tutor_closure.select('python', question, mode, 'default', slot.messages) if mounts else None
        assert metadata.get('learningHubClosure') == expected
        assert ('Call all is enabled after the final creation step' in prompt) is mounts


def test_native_closure_prompt_uses_one_activity_even_with_an_html_fallback_request(monkeypatch):
    question = QUESTION + ' If a live panel is unavailable, give me a self-contained HTML file.'
    slot = SimpleNamespace(key='offline-closure-test', messages=[])
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {
        'available_tools': {'simulators': ['scope-frame-stepper']},
    })
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    metadata = {}
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, 'python', {'course': {'title': 'Python'}},
        {'id': 'new', 'carry_context': False}, slot, 'default', question, reply_metadata=metadata))
    assert metadata.get('learningHubClosure')
    assert 'Point to the controls it provides' in prompt
    assert 'Use the installed scope-frame-stepper simulator' not in prompt
    assert 'write one complete `html` code block' not in prompt
