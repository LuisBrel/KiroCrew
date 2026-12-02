"""A native visual binds only to explicit current learner inputs."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_fraction_bars


EXACT = ('I can never remember what the bottom number in a fraction is doing. Can you show me with a '
         'same-size bar for halves and thirds, then let me try 1/2 + 1/3?')
ALTERNATE = ('Draw fraction bars for 2/3 + 1/4. Let me switch to matching-sized pieces.')
EXPECTED = {'request': 'show me with a same-size bar', 'expression': '1/2 + 1/3', 'common': False}


def select(question, course='math-analysis', mode='default', approach='default'):
    return tutor_fraction_bars.select(course, question, mode, approach)


def test_original_partition_only_for_independent_try():
    assert select(EXACT) == EXPECTED
    assert select(EXACT + ' Let me toggle the common denominator.') == EXPECTED
    assert select(ALTERNATE, mode='auto', approach='guided') == {
        'request': 'Draw fraction bars', 'expression': '2/3 + 1/4', 'common': True}
    assert select(ALTERNATE + ' No hints.')['common'] is False
    assert select(ALTERNATE.replace('1/4', '1/11'))['common'] is False


@pytest.mark.parametrize('question', [
    'Help me try 1/2 + 1/3.',
    'Let me try 2/3 − 1/4 alone. Just tell me what working I should hand in.',
    'Draw fraction bars for 1/2 + 1/3 + 2.',
    'Draw fraction bars for 1 - 1/2 + 1/3.',
    'Draw fraction bars for 1/0 + 1/3.',
    'Draw fraction bars for -1/2 + 1/3.',
    'Draw fraction bars for 1/2 + 3/3.',
    'Draw fraction bars for 1/2 + 1/2.',
    'Draw fraction bars for 1/2 + 1/13.',
    'Draw fraction bars for 1/2 + 1/3. Give me the final answer.',
    'Do not draw fraction bars for 1/2 + 1/3.',
    'Use only the excerpt below. ' + EXACT,
    EXACT + ' Plain text only.',
    EXACT + ' Show me source code.',
    EXACT + ' Do it manually.',
    EXACT.replace('halves and thirds', 'fifths and quarters'),
    EXACT + ' No widgets.',
])
def test_unrequested_unsupported_and_scoped_requests_use_normal_path(question):
    assert select(question) is None


@pytest.mark.parametrize('local', [False, True])
def test_gateway_binds_only_native_teaching_turns_without_answer_guidance(monkeypatch, local):
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-fraction-test', messages=[])
    record = {'course': {'title': 'Math Analysis'}}
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    for course, question, mode, resource, mounts in [
        ('math-analysis', EXACT, 'default', False, True),
        ('math-analysis', EXACT, 'auto', False, True),
        ('math-analysis', EXACT, 'coach', False, False),
        ('math-analysis', EXACT, 'default', True, False),
        ('math-analysis', EXACT + ' No widgets.', 'default', False, False),
        ('statistics', EXACT, 'default', False, False),
    ]:
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(None, course, record, selected, slot, mode, question,
            resource=resource, local_source={} if local else None, reply_metadata=metadata))
        assert metadata.get('learningHubFractionBars') == (EXPECTED if mounts else None)
        assert ('Leave the sum, conversions and choice of denominator to the learner' in prompt) is mounts
        assert prompt.endswith('Learner message:\n' + question)
