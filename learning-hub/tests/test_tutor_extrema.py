"""Bind only a bounded cubic and two exact intervals for a requested reveal."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_extrema


EXACT = ('Make an interactive candidate table and small plot for f(x) = x³ − 12x. Let me toggle the domain between '
         '[−3, 5/2] and (−3, 5/2], and show the stationary points alongside both endpoint markers. I want to predict the '
         'absolute maximum and minimum on the closed interval. Hide those two answers until I click Reveal. '
         'If a live panel is unavailable, give me one self-contained HTML file or code block I can open locally.')
ANSWER = {'formula': 'f(x) = x³ − 12x', 'domains': 'toggle the domain between [−3, 5/2] and (−3, 5/2]', 'reveal': 'Reveal'}


def test_frozen_and_alternative_inputs_have_exact_signed_spans():
    assert tutor_extrema.select('math-analysis', EXACT, 'default', 'default') == ANSWER
    alternate = 'Plot extrema of `f(x)=-x^3 + 3*x^2 + 2` and switch between [-0.5, 2/1] and (-1 / 2, 2). Reveal my results.'
    assert tutor_extrema.select('math-analysis', alternate, 'default', 'default') == {
        'formula': 'f(x)=-x^3 + 3*x^2 + 2', 'domains': 'switch between [-0.5, 2/1] and (-1 / 2, 2)', 'reveal': 'Reveal'}
    assert tutor_extrema.select('math-analysis', EXACT.replace('− 12x', '+ 6x'), 'default', 'default')
    assert not tutor_extrema.select('statistics', EXACT, 'default', 'default')


@pytest.mark.parametrize('question', [
    EXACT.replace('x³ − 12x', 'sin(x)'),
    EXACT.replace('x³ − 12x', 'x³(x+2)'),
    EXACT.replace('x³ − 12x', 'x³ - 2x'),  # irrational stationary points are outside the exact-number grammar
    EXACT.replace('x³ − 12x', 'x³ - 0.5x'),
    EXACT.replace('x³ − 12x', '25x³ + 1'),
    EXACT.replace('5/2]', '5/0]'),
    EXACT.replace('[−3, 5/2]', '[3, 5/2]'),
    EXACT.replace('[−3, 5/2]', '[−3, 6/2]'),
    EXACT.replace('[−3, 5/2]', '(−3, 5/2]'),
    EXACT.replace('[−3, 5/2]', '[-30, 5/2]'),
    EXACT.replace('click Reveal', 'ask for the answer'),
    EXACT + ' Use f(x)=x^3 instead.',
    EXACT + ' Also try [0,1].',
    'Use only the excerpt below. ' + EXACT,
    EXACT + ' Text only.',
    EXACT + ' No plot, please.',
    EXACT + ' Let me solve it without any help.',
    'I changed to (−3, 5/2]. Which extrema change?',
])
def test_selector_does_not_infer_unsupported_math_or_scope(question):
    assert not tutor_extrema.select('math-analysis', question, 'default', 'default')


@pytest.mark.parametrize('local', [False, True])
def test_gateway_attaches_exact_current_inputs_and_reveal_guidance(monkeypatch, local):
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-extrema-test', messages=[{'role': 'user', 'content': EXACT}])
    record = {'course': {'title': 'Math Analysis'}}
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    for question, mode, resource, mounts in [(EXACT, 'default', False, True), (EXACT, 'auto', False, True),
            (EXACT, 'coach', False, False), (EXACT, 'default', True, False), ('What is the maximum?', 'default', False, False)]:
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, 'math-analysis', record, selected, slot, mode, question,
            resource=resource, local_source={} if local else None, reply_metadata=metadata))
        assert metadata.get('learningHubExtrema') == (ANSWER if mounts else None)
        assert ('Point to the endpoint markers and the Reveal button' in prompt) is mounts
