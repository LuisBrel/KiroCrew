"""Only explicit chronology practice may bind exact, comparable learner input."""
from types import SimpleNamespace
import asyncio

import pytest

from backend import gateway_routes, tutor_chronology


HISTORY = ('A town diary dated 1848 says the old bridge closed; a 1905 memoir says it stayed open. '
           'Let me sort two evidence cards by when they were written, then decide what else to check. '
           'Keep the final judgment open.')
NOTEBOOK = ('Let me order these three cards by date.\n'
            '2014-06-09: A notebook says that the sensor worked.\n'
            '2014-06-05: A bench log records a broken lead.\n'
            '2014-06-12: An incident record reports a timing mismatch.\n'
            'Arrange from earliest to latest and keep reliability open.')
COURSE = 'interdisciplinary-knowledge'


def test_chronology_preserves_the_supplied_observation_and_its_original_date():
    assert tutor_chronology.select(COURSE, HISTORY) == {'direction': 'earliest', 'cards': [
        {'date': '1848', 'text': 'A town diary dated 1848 says the old bridge closed;'},
        {'date': '1905', 'text': 'a 1905 memoir says it stayed open.'},
    ]}
    assert tutor_chronology.select('computer-vision', NOTEBOOK)['cards'][1] == {
        'date': '2014-06-05', 'text': '2014-06-05: A bench log records a broken lead.',
    }
    assert tutor_chronology.select('computer-vision', NOTEBOOK.replace('earliest to latest', 'latest to earliest'))['direction'] == 'latest'


@pytest.mark.parametrize('message', [
    'Use only this message. ' + HISTORY,
    HISTORY + ' Plain-text only.',
    HISTORY + ' Skip the controls.',
    HISTORY + ' I want to practice independently.',
    HISTORY + ' Wait for my attempt in chat.',
    HISTORY + ' Give me the correct order.',
    HISTORY + ' Show the order immediately.',
    HISTORY + ' Sort the cards for me.',
    HISTORY.replace('Let me sort two evidence cards by when they were written, then decide what else to check.',
                    'Explain which document was written earlier.'),
    HISTORY.replace('Let me sort two evidence cards by when they were written, then decide what else to check.',
                    'Can you sort the two evidence cards by when they were written?'),
    HISTORY.replace('1848', '1848–1850'),
    HISTORY.replace('1905', '1848'),
    HISTORY.replace('1905', '1905-03-21'),
    HISTORY.replace('1905', '1905 BCE'),
    HISTORY.replace('two evidence cards', 'three evidence cards'),
    'I first examined these in 2001. When I returned, I brought two records. ' + HISTORY,
    NOTEBOOK.replace('2014-06-05', '2014-06-31'),
    NOTEBOOK.replace('2014-06-05', '2014/06/05'),
    '```\n' + HISTORY + '\n```',
])
def test_unclear_or_restricted_requests_leave_the_ordinary_tutor_reply(message):
    assert tutor_chronology.select(COURSE, message) is None


@pytest.mark.parametrize('local', [False, True])
def test_turn_prompt_binds_authored_cards_on_ordinary_complete_reply(monkeypatch, local):
    monkeypatch.setattr(gateway_routes, 'course_outline', lambda *args, **kw: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'build_course_brief', lambda *args, **kw: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, 'choose_handoff', lambda *args, **kw: None)
    monkeypatch.setattr(gateway_routes._tutor_engine, 'iu_guideline_context', lambda *args, **kw: None)
    record = {'course': {'title': 'Interdisciplinary Knowledge'}}
    selected, slot = {'id': 'synthetic', 'carry_context': False}, SimpleNamespace(key='isolated-chronology', messages=[])

    def turn(message, mode='default', resource=False):
        metadata = {}
        prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
            None, COURSE, record, selected, slot, mode, message, resource=resource,
            local_source={} if local else None, reply_metadata=metadata))
        return prompt, metadata

    prompt, meta = turn(HISTORY)
    assert meta == {'learningHubChronology': tutor_chronology.select(COURSE, HISTORY)}
    assert 'Move up, Move down and Check order buttons' in prompt
    assert 'Leave the order and its result to the exercise' in prompt and 'without giving a conclusion' in prompt
    for prompt, metadata in (turn('Use only this message. ' + HISTORY), turn(HISTORY, 'portfolio'), turn(HISTORY, resource=True)):
        assert 'learningHubChronology' not in metadata and 'interactive ordering exercise' not in prompt
