"""The signed control selection uses current explicit givens and learner pacing."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_distributions


GEOMETRIC = (
    'A real geometric sequence has first term 6 and third term 1.5. Make a compact formula map for recovering the '
    'common ratio, finding a finite sum and deciding whether an infinite sum exists. Find every possible ratio and '
    'each infinite sum. Show the first four partial sums side by side for each possible sequence, and tell me what '
    'one extra observation distinguishes them.'
)
BINOMIAL = (
    'For X binomial, give a purpose-first formula map to recover n and p from available information. Work the case '
    'with mean 12 and variance 9 and verify both. Explain what you can recover if p=0 and the mean is 0, and compare '
    'the variance to a Poisson model at mean 12.'
)
CONVERGENCE_PRACTICE = (
    'Use an interactive geometric series explorer with a₁ = 3 and r = −1/2. Let me predict whether it converges, '
    'check my prediction, and then reveal results.'
)
MEAN_PRACTICE = (
    'Use an interactive binomial explorer with n = 8 and p = 25%. Let me predict the mean and check my prediction. '
    'Do not reveal the answer.'
)


def select(course, question):
    return tutor_distributions.select(course, question, 'default', 'default')


def test_frozen_examples_keep_their_own_givens():
    assert select('math-analysis', GEOMETRIC) == {
        'kind': 'geometric-series', 'givens': {'first': '6', 'index': 3, 'term': '3/2'}, 'count': 4,
        'bindings': ['first term 6', 'third term 1.5'], 'stage': 'live', 'request': 'Show the first four partial sums',
    }
    assert select('statistics', BINOMIAL) == {
        'kind': 'binomial-distribution', 'givens': {'mean': '12', 'variance': '9'},
        'bindings': ['mean 12 and variance 9'], 'stage': 'live', 'request': 'purpose-first formula map',
    }


@pytest.mark.parametrize(('course', 'question', 'givens'), [
    ('math-analysis', r'Use an interactive geometric series explorer with \(a_{1}=3\) and \(q=-\frac{1}{2}\).',
     {'first': '3', 'ratio': '-1/2'}),
    ('math-analysis', 'Display an interactive geometric series with common ratio −1 and first term −2.5.',
     {'first': '-5/2', 'ratio': '-1'}),
    ('statistics', r'Use an interactive binomial explorer with \(\mu=12\) and \(v=12\).',
     {'mean': '12', 'variance': '12'}),
    ('statistics', 'Use an interactive binomial explorer for p=0 and the mean is 0.', {'p': '0', 'mean': '0'}),
    ('statistics', 'Use a binomial widget for variance 0 and mean 12.', {'mean': '12', 'variance': '0'}),
    ('statistics', 'Use a binomial widget for Binomial(12, .5).', {'n': '12', 'p': '1/2'}),
    ('statistics', 'For a binomial count with n=8 and mean 2, let me change its parameters.', {'n': '8', 'mean': '2'}),
])
def test_direct_reverse_and_boundary_givens(course, question, givens):
    assert select(course, question)['givens'] == givens


@pytest.mark.parametrize(('course', 'question'), [
    ('math-analysis', 'Explain a geometric series with first term 6 and ratio .5 in two sentences.'),
    ('math-analysis', GEOMETRIC + ' Plain text only.'),
    ('math-analysis', GEOMETRIC + ' Use only the excerpt below.'),
    ('math-analysis', 'Use an interactive geometric series with first term 6 and ratio −1/0.'),
    ('math-analysis', 'Use an interactive geometric series with first term 6, ratio .5 and third term 1.'),
    ('math-analysis', 'Use an interactive geometric series with first term 6 + 2 and ratio .5.'),
    ('math-analysis', 'Use an interactive geometric series with ratio .5.'),
    ('statistics', 'Use an interactive binomial explorer with n=2.5 and p=.5.'),
    ('statistics', 'Use an interactive binomial explorer with n=8 and p=110%.'),
    ('statistics', 'Use a negative-binomial widget with n=8 and p=.5.'),
    ('statistics', 'Use an interactive binomial explorer with Binomial(2,.5) and Binomial(5,.2).'),
    ('statistics', 'What is the binomial mean when n=8 and p=.25? Only the number.'),
    ('statistics', BINOMIAL + ' No interactive controls.'),
    ('math-analysis', BINOMIAL),
])
def test_unrequested_unbound_and_source_limited_turns_keep_original_reply_path(course, question):
    assert select(course, question) is None


def test_predict_check_reveal_and_chat_timing_are_independent():
    geometric = select('math-analysis', CONVERGENCE_PRACTICE)
    assert (geometric['stage'], geometric['check'], geometric['reveal'], geometric['attempt']) == ('predict', 'convergence', True, True)
    binomial = select('statistics', MEAN_PRACTICE)
    assert (binomial['stage'], binomial['check'], binomial['reveal'], binomial['attempt']) == ('predict', 'mean', False, True)
    chat = select('statistics', MEAN_PRACTICE + ' I want to answer in chat.')
    assert chat['stage'] == 'predict' and 'check' not in chat and 'reveal' not in chat


@pytest.mark.parametrize('local', [False, True])
def test_gateway_records_current_problem_and_sends_matching_guidance(monkeypatch, local):
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-distribution-test', messages=[])
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    for course, question, resource, mounts in [
        ('math-analysis', GEOMETRIC, False, True),
        ('math-analysis', CONVERGENCE_PRACTICE, False, True),
        ('statistics', BINOMIAL, False, True),
        ('statistics', MEAN_PRACTICE, False, True),
        ('statistics', BINOMIAL, True, False),
        ('statistics', BINOMIAL + ' No sliders.', False, False),
    ]:
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, course, {'course': {'title': course}},
            selected, slot, 'default', question, resource=resource, local_source={} if local else None,
            reply_metadata=metadata))
        assert metadata.get('learningHubDistribution') == (select(course, question) if mounts else None)
        assert ('A native Learning Hub control is attached to this reply' in prompt) is mounts
        assert prompt.endswith('Learner message:\n' + question)


SERIES_JOURNEY = (
    'I know a geometric series starts at a₁ = 8 and has a₃ = 2. Give me an interactive ratio control for these terms '
    'and their partial sums. Let me enter a ratio and predict the infinite sum, then check my prediction when I ask. '
    'Keep possible answers hidden for now.',
    'On the same example, my prediction is that r = −1/2 is possible and the infinite sum is 16. Check it. Then show '
    'both possible ratios and the first four partial sums for each.',
    'Keep a₁ = 8 and use the same control to compare r = −1 and r = 1. What changes in the first few terms and partial '
    'sums, and does either setting have a finite limit?',
    'What single extra observation would settle which ratio fits the original example? Keep the original a₁ = 8 and a₃ = 2.',
)
BINOMIAL_JOURNEY = (
    'I will record whether each of 6 independent seed trays sprouts, each with chance p = 1/3. Give me an interactive '
    'way to change the number of trays n and the chance p and inspect the whole distribution for the number X that '
    'sprout, plus its mean and variance. Let me predict before revealing what happens when n doubles.',
    'I predict that changing only n from 6 to 12 with p still 1/3 will double the mean and quadruple the variance. '
    'Check my prediction and show the actual new values in the same example.',
    'Now keep n = 12 and use the same control to compare p = 0 and p = 1. Show where the probability is concentrated '
    'and what happens to the mean and variance.',
)


@pytest.mark.parametrize(('course', 'turns', 'preview', 'original', 'changed', 'boundary'), [
    ('math-analysis', SERIES_JOURNEY, 'finite', {'first': '8', 'index': 3, 'term': '2'}, {'ratio': '-1/2'}, {'ratio': '-1'}),
    ('statistics', BINOMIAL_JOURNEY, 'baseline', {'n': '6', 'p': '1/3'}, {'n': '12', 'p': '1/3'}, {'n': '12', 'p': '0'}),
])
def test_frozen_priority_followups_use_prior_learner_givens_only(course, turns, preview, original, changed, boundary):
    prior = []
    specs = []
    for turn in turns:
        specs.append(tutor_distributions.select(course, turn, 'auto', 'guided', prior))
        prior += [{'role': 'user', 'content': turn}, {'role': 'assistant', 'content': 'Use a different starting example.'}]
    first, second, third = specs[:3]
    assert first['preview'] == preview and first['stage'] == 'predict'
    assert first['givens'] == second['givens'] == third['givens'] == original
    assert second['settings'] == changed and third['settings'] == boundary
    assert second['stage'] == third['stage'] == 'live'
    assert not select(course, turns[1]) and not select(course, turns[2])
    if len(specs) == 4:
        assert specs[3] is None
    assert tutor_distributions.select(course, turns[1], 'auto', 'guided',
        [prior[0], {'role': 'user', 'content': 'Change subjects to probability in a new example.'}]) is None
