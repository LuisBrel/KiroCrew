"""The app binds an iterator demonstration to a current, complete literal example."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_iterator


EXAMPLE = "samples = ['léaf, mint', -6, True, None, 'foo']; left = iter(samples); right = left"
QUESTION = f'Build a stepper. Use {EXAMPLE}. Let me try the controls with an empty trace.'


@pytest.mark.parametrize('question', [
    QUESTION,
    'Add buttons for `xs = [1, "two", False,]; u = iter(xs); v = u`.',
    'Make this interactive: `xs = []`; `u = iter(xs)`; `v = u`.',
    'Can we step through this?\n```python\nxs = ["can\'t", "🍏"]\nu = iter(xs)\nv = u\n```',
])
def test_exact_binding_supports_multiple_names_literals_and_source_formats(question):
    bound = tutor_iterator.select('python', question, 'default', 'default')
    assert bound and set(bound) == {'binding', 'request'}
    assert all(value in question for value in bound.values())
    assert not tutor_iterator.select('oop-functional-python', question, 'default', 'default')


@pytest.mark.parametrize('question', [
    f'Explain this example. {EXAMPLE}.',
    f'Do not include a stepper. {EXAMPLE}.',
    f'I want plain text only. Build a stepper for {EXAMPLE}.',
    f'Let me solve this without any help. Can I have a stepper? {EXAMPLE}.',
    f'Use only the source excerpt below. {QUESTION}',
    QUESTION.replace("'léaf, mint'", 'lambda: 7'),
    QUESTION.replace("'léaf, mint'", "open('/tmp/item')"),
    QUESTION.replace("'léaf, mint'", '2 + 3'),
    QUESTION.replace("'léaf, mint'", 'None, None, None, None, None, None, None, None, None, None'),
    QUESTION.replace('left = iter(samples)', 'list = iter(other)'),
    QUESTION.replace('left = iter(samples)', 'left = iter(samples[:])'),
    QUESTION.replace('right = left', 'left = left'),
    QUESTION.replace('right = left', 'right = iter(samples)'),
    QUESTION.replace('right = left.', 'right = left[1].'),
    QUESTION.replace('right = left.', 'right = left or None.'),
    QUESTION.replace('right = left.', 'right = left + [] .'),
    QUESTION.replace('right', 'def'),
    QUESTION.replace('right', '__debug__'),
    f'Build a stepper.\n```python\n{EXAMPLE}\nprint(next(left))\n```',
    f'Build a stepper.\n{EXAMPLE}\nnext(left)',
    f'Build a stepper.\n{EXAMPLE}\nsamples.sort()',
    QUESTION.replace('right', 'iter'),
    'Use a different definition, iter = replacement. ' + QUESTION,
    QUESTION.replace('right = left.', 'right = left; right = iter(samples).'),
    QUESTION + ' Replace right = iter(samples) instead.',
    QUESTION + ' Also show x = [4]; a = iter(x); b = a.',
])
def test_selector_declines_other_execution_and_mismatched_scope(question):
    assert not tutor_iterator.select('python', question, 'default', 'default')


@pytest.mark.parametrize('local', [False, True])
def test_real_tutor_route_attaches_only_eligible_current_learner_example(monkeypatch, local):
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-iterator-test', messages=[{'role': 'user', 'content': QUESTION}])
    record = {'course': {'title': 'Python'}}
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)

    cases = [(QUESTION, 'default', False, True), (QUESTION, 'auto', False, True),
             (QUESTION, 'coach', False, False), (QUESTION, 'default', True, False),
             ('Now reassign right = iter(samples).', 'default', False, False)]
    for question, mode, resource, mounts in cases:
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, 'python', record, selected, slot, mode, question,
            resource=resource, local_source={} if local else None, reply_metadata=metadata))
        expected = {'binding': EXAMPLE, 'request': 'stepper'} if mounts else None
        assert metadata.get('learningHubIterator') == expected
        assert ('The app adds a shared list-iterator stepper' in prompt) is mounts
