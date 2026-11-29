"""Signed Study listening saves and their separate Tutor evidence."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / 'learning-protocol'
sys.path.insert(0, str(ROOT / 'backend'))
import listening_results
import metrics_store
import practice
import render_bridge
import server
import tutor_context
from coaching_engine import build_course_brief


CATALOG = json.loads((PROTOCOL / 'knowledge/german-a1-b2/listening-studios.json').read_bytes())
STUDIO = next(row for row in CATALOG['studios'] if row['id'] == 'DE-LISTEN-C1-AUSWERTUNG')
ANSWERS = [question['correct'] for question in STUDIO['questions']]
GENERAL = f"/api/courses/german/study/s-29-1/listening/{STUDIO['id']}/results"
SPECIALIST = f"/api/courses/german-c1/study/s-11-2/listening/{STUDIO['id']}/results"


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(render_bridge, 'protocol_root', lambda explicit=None: PROTOCOL)
    monkeypatch.setattr(practice, 'tutor_root', lambda: tmp_path)
    monkeypatch.setattr(practice.study_timer, '_app_data', lambda: tmp_path)
    return tmp_path


def test_signed_listening_rescores_each_mode_without_affecting_quick_checks(isolated):
    for index, mode in enumerate(listening_results.MODES):
        answers = list(ANSWERS)
        if index == 0:
            answers[0] = (answers[0] + 1) % len(STUDIO['questions'][0]['options'])
        body = {'attempt_id': f'{index:032x}', 'mode': mode, 'answers': answers}
        result = server.dispatch(None, 'POST', GENERAL, body)
        assert (result['course_id'], result['section_id'], result['studio_id'], result['mode']) == (
            'german', 's-29-1', STUDIO['id'], mode,
        )
        assert result['correct'] == len(answers) - (index == 0)
        assert result['questions'] == len(answers) and not result['duplicate']
        assert server.dispatch(None, 'POST', GENERAL, body) == {**result, 'duplicate': True}

    with sqlite3.connect(listening_results.ledger_path()) as conn:
        columns = {row[1] for row in conn.execute('PRAGMA table_info(listening_attempts)')}
        assert 'answers' not in columns
        assert conn.execute('SELECT COUNT(*) FROM listening_attempts').fetchone()[0] == 4
    metrics_store.rebuild_from_canonical()
    metrics = metrics_store.get_course_metrics('german', section_id='s-29-1', sync=False)
    assert metrics['evidence']['graded_checks'] == {'attempts': 0, 'correct': 0}
    evidence = metrics['evidence']['listening_practice']
    assert evidence['playback_source'] == 'browser_reported' and evidence['score_type'] == 'immediate_question_answers'
    assert set(evidence['conditions']) == set(listening_results.MODES)
    assert evidence['conditions']['audio_played'] == {'results': 1, 'correct': len(ANSWERS)-1, 'questions': len(ANSWERS)}
    for course, section, slot in (('german', 's-29-2', None), ('german-c1', 's-11-2', None),
                                  ('german', 's-29-1', 'learning-german-fresh')):
        scoped = metrics_store.get_course_metrics(course, section_id=section, slot_key=slot, sync=False)
        assert 'listening_practice' not in scoped['evidence']

    outline = {'units': [{'id': 'u29', 'title': 'Listening and mediation', 'sections': [
        {'id': 's-29-1', 'title': 'Listening to a longer lecture'},
    ]}]}
    scope = {'section_id': 's-29-1', 'topic_id': 'section-29.1', 'outline': outline,
             'record': {'course_id': 'german', 'progress': {'course_id': 'german', 'attempts': []}}}
    carried = build_course_brief(None, 'german', **scope)
    assert tutor_context.learner_evidence(carried)['listening_practice'] == evidence
    fresh = build_course_brief(None, 'german', **scope, slot_key='learning-german-fresh', history=False)
    assert 'listening_practice' not in tutor_context.learner_evidence(fresh)


def test_listening_retry_is_atomic_and_scope_and_input_are_validated(isolated):
    body = {'attempt_id': 'a'*32, 'mode': 'audio_played', 'answers': ANSWERS}
    assert not server.needs_hub(GENERAL.split('/')[2:])
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts = list(pool.map(lambda _: server.dispatch(None, 'POST', GENERAL, body), range(8)))
    assert sum(not receipt['duplicate'] for receipt in receipts) == 1
    assert len({receipt['saved_at'] for receipt in receipts}) == 1
    with pytest.raises(ValueError, match='already used'):
        server.dispatch(None, 'POST', SPECIALIST, body)
    with pytest.raises(ValueError, match='already used'):
        server.dispatch(None, 'POST', GENERAL, {**body, 'mode': 'assisted_after_playback'})
    with pytest.raises(KeyError):
        server.dispatch(None, 'POST', GENERAL.replace('s-29-1', 's-29-2'), body)
    with pytest.raises(KeyError):
        server.dispatch(None, 'GET', GENERAL, {})
    with pytest.raises(ValueError):
        server.dispatch(None, 'POST', f'{GENERAL}?ignore=1', body)
    other = {**body, 'attempt_id': 'b'*32}
    for bad in ({**other, 'answers': [True]*len(ANSWERS)}, {**other, 'answers': []},
                {**other, 'answers': [5]*len(ANSWERS)}, {**other, 'mode': 'verified_spoken'},
                {**other, 'correct': len(ANSWERS)}):
        with pytest.raises(ValueError):
            server.dispatch(None, 'POST', GENERAL, bad)
    assert server.dispatch(None, 'POST', SPECIALIST, other)['duplicate'] is False
