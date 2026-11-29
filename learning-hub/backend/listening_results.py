"""Learner-saved, section-scoped listening exercise results."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3

import practice


MODES = ('audio_played', 'assisted_after_playback', 'transcript_without_playback', 'answers_without_playback')
ATTEMPT_ID = re.compile(r'^[0-9a-f]{32}$')
SCHEMA = """
CREATE TABLE IF NOT EXISTS listening_attempts (
  attempt_id TEXT PRIMARY KEY,
  course_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  studio_id TEXT NOT NULL,
  mode TEXT NOT NULL,
  correct INTEGER NOT NULL,
  questions INTEGER NOT NULL,
  request_sha256 TEXT NOT NULL,
  ts TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS listening_attempts_scope ON listening_attempts(course_id, section_id, ts);
"""


def ledger_path(db_path=None):
    # Keep explicit saves outside the rebuildable metrics database.
    folder = Path(db_path).parent if db_path is not None else practice.tutor_root()
    return folder / 'listening.sqlite3'


def save(course, section, studio, payload, *, now=None, db_path=None):
    if not isinstance(payload, dict) or set(payload) != {'attempt_id', 'mode', 'answers'}:
        raise ValueError('A listening result needs an attempt ID, practice mode and answers')
    attempt_id, mode, answers = payload['attempt_id'], payload['mode'], payload['answers']
    if (not isinstance(attempt_id, str) or not ATTEMPT_ID.fullmatch(attempt_id)
            or mode not in MODES or not isinstance(answers, list) or not 1 <= len(answers) <= 12
            or any(type(answer) is not int or not 0 <= answer < 6 for answer in answers)):
        raise ValueError('Invalid listening practice result')
    studio_id = studio['id']
    fingerprint = hashlib.sha256(json.dumps([course, section, studio_id, mode, answers]).encode()).hexdigest()
    path = ledger_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=5)) as conn, conn:
        conn.executescript(SCHEMA)
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute(
            'SELECT request_sha256, correct, questions, ts FROM listening_attempts WHERE attempt_id = ?',
            (attempt_id,),
        ).fetchone()
        if row is not None:
            saved_hash, correct, question_count, stamp = row
            if saved_hash != fingerprint:
                raise ValueError('This listening attempt ID was already used for a different result')
        else:
            questions = studio['questions']
            question_count = len(questions)
            if len(answers) != question_count or any(answer >= len(q['options']) for answer, q in zip(answers, questions)):
                raise ValueError('Supply one valid answer for each question in this listening studio')
            correct = sum(answer == q['correct'] for answer, q in zip(answers, questions))
            stamp = practice.iso(practice.as_datetime(now))
            conn.execute(
                '''INSERT INTO listening_attempts
                   (attempt_id, course_id, section_id, studio_id, mode, correct, questions, request_sha256, ts)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (attempt_id, course, section, studio_id, mode, correct, question_count, fingerprint, stamp),
            )
    return {'attempt_id': attempt_id, 'course_id': course, 'section_id': section, 'studio_id': studio_id,
            'mode': mode, 'correct': correct, 'questions': question_count, 'saved_at': stamp,
            'duplicate': row is not None}


def summarize(course, section, start, end, *, db_path=None):
    path = ledger_path(db_path)
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path, timeout=5)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'listening_attempts'").fetchone():
            return None
        rows = conn.execute(
            '''SELECT mode, COUNT(*), SUM(correct), SUM(questions) FROM listening_attempts
               WHERE course_id = ? AND section_id = ? AND ts BETWEEN ? AND ? GROUP BY mode''',
            (course, section, start, end),
        ).fetchall()
    if not rows:
        return None
    return {
        'playback_source': 'browser_reported',
        'score_type': 'immediate_question_answers',
        'conditions': {mode: {'results': count, 'correct': correct, 'questions': questions}
                       for mode, count, correct, questions in rows},
    }
