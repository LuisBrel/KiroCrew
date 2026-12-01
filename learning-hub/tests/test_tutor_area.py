"""The signed-area widget is authorized by the current bounded learner request."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_area


COURSE = 'math-analysis'
QUESTION = 'I keep mixing signed integral and area. Use f(x)=x on [-1,2] and start with a sketch or simple visual.'
FROZEN = ('For f(x) = x − 1 on [−1, 3], find the signed integral and geometric area. Use a small labeled sketch '
          'or two labeled triangle regions. Explain which value changes when I count the below-axis region as positive.')


@pytest.mark.parametrize(('question', 'enabled'), [
    (QUESTION, True),
    (FROZEN, True),
    ('Sketch the signed integral of f(x)=x−1 on [−1,3].', True),
    ('Draw a sketch for the signed integral of |x−1| on the closed interval [−1,2].', True),
    (r'Plot the signed area of \(f(x)=3x−1\) on \([-1.125,2.25]\).', True),
    ('Shade the geometric area of y = -2x on [0,2].', True),
    ('Compare the signed integral and geometric area of f(x)=x on [-1,2].', False),
    ('How do I check each triangle for the integral of |x-1| on [-1,2]?', False),
    ('Sketch f(x)=x on [-1,2].', False),
    (QUESTION.replace('=x', '=x^2-1'), False),
    (QUESTION.replace('=x', '=3x^0+1'), False),
    (QUESTION.replace('=x', '=|x+1|-1'), False),
    (QUESTION.replace('=x', '=14x'), False),
    (QUESTION.replace('[-1,2]', '[-1,20]'), False),
    (QUESTION.replace('[-1,2]', '[2,-1]'), False),
    (QUESTION.replace('[-1,2]', '[2,2]'), False),
    (QUESTION.replace('[-1,2]', '[-1,2)'), False),
    (QUESTION.replace('[-1,2]', '[-1,2] then [0,3]'), False),
    (QUESTION + ' Then use f(x)=x^2 here.', False),
    ('Sketch the signed integral of x on [−1,3]. Actually f(x)=x^2.', False),
    (QUESTION + ' No graph this time.', False),
    (QUESTION + ' Plain text only.', False),
    (QUESTION + ' No answer until I reply.', False),
    (QUESTION + ' Let me calculate it first.', False),
    (QUESTION + ' Save your feedback until I answer.', False),
    ('Use only the source excerpt below. ' + QUESTION, False),
    ('```\n' + QUESTION + '\n```', False),
])
def test_binding_is_narrow(question, enabled):
    proof = tutor_area.select(COURSE, question)
    assert bool(proof) is enabled
    if proof:
        assert proof['binding'] in question and proof['request'] in question
        assert list(proof) == ['binding', 'request']
    assert not tutor_area.select('statistics', question)


@pytest.mark.parametrize('local', [False, True])
def test_normal_tutor_prompt_carries_only_current_area_binding(monkeypatch, local):
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-area-test', messages=[{'role': 'user', 'content': QUESTION}])
    record = {'course': {'title': 'Math Analysis'}}
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    examples = [(QUESTION, 'default', False, True), ('I counted both positively. Is 2.5 correct?', 'default', False, False),
                (QUESTION, 'portfolio', False, False), (QUESTION, 'default', True, False),
                (QUESTION + ' Wait for my attempt.', 'default', False, False)]
    for question, mode, resource, expected in examples:
        meta = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, COURSE, record, selected, slot, mode, question,
            resource=resource, local_source={} if local else None, reply_metadata=meta))
        assert meta.get('learningHubArea') == (tutor_area.select(COURSE, question) if expected else None)
        assert ('The app will put the exact requested signed-area graph' in prompt) is expected
