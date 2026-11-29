"""Per-conversation learner choices and handoff receipts. No learning evidence is written here."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import sqlite3

import study_timer

_DDL = """
CREATE TABLE IF NOT EXISTS conversations (
    slot_key TEXT PRIMARY KEY,
    mode TEXT NOT NULL DEFAULT 'auto',
    approach TEXT,
    trigger TEXT,
    learner_turns INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS suggestions (
    id TEXT PRIMARY KEY,
    slot_key TEXT NOT NULL,
    state TEXT NOT NULL,
    attempt INTEGER NOT NULL DEFAULT 0,
    proposed_turn INTEGER,
    retry_retired INTEGER NOT NULL DEFAULT 0,
    payload TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS tutor_one_pending
ON suggestions(slot_key) WHERE state = 'proposed';
CREATE INDEX IF NOT EXISTS tutor_suggestions_by_slot ON suggestions(slot_key);
CREATE TABLE IF NOT EXISTS suggestion_activities (
    kind TEXT NOT NULL,
    artifact_id TEXT NOT NULL,
    slot_key TEXT NOT NULL,
    suggestion_id TEXT NOT NULL,
    attempt INTEGER NOT NULL,
    PRIMARY KEY(kind, artifact_id),
    UNIQUE(suggestion_id, attempt)
);
"""


@contextmanager
def _db():
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(_DDL)
        conn.execute("BEGIN IMMEDIATE")
        for table, column, definition in (
            ("suggestions", "attempt", "INTEGER NOT NULL DEFAULT 0"),
            ("suggestions", "proposed_turn", "INTEGER"),
            ("suggestions", "retry_retired", "INTEGER NOT NULL DEFAULT 0"),
            ("conversations", "learner_turns", "INTEGER NOT NULL DEFAULT 0"),
        ):
            if any(row[1] == column for row in conn.execute(f"PRAGMA table_info({table})")):
                continue
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
            if column == "attempt":
                conn.execute("UPDATE suggestions SET attempt = 1 WHERE state IN ('accepted', 'failed', 'executed', 'completed')")
        conn.commit()
        with conn:
            yield conn
    finally:
        conn.close()


def _path():
    return study_timer._app_data() / "tutor" / "tutor-decisions.sqlite3"


def _suggestion(row):
    return {**json.loads(row["payload"]), "id": row["id"], "state": row["state"], "attempt": row["attempt"]} if row else None


def read(slot_key):
    if not _path().is_file():
        return {"mode": "auto", "approach": None, "trigger": None, "suggestion": None}
    with _db() as conn:
        row = conn.execute("SELECT mode, approach, trigger FROM conversations WHERE slot_key = ?", (slot_key,)).fetchone()
        pending = conn.execute("SELECT * FROM suggestions WHERE slot_key = ? AND state IN ('proposed', 'failed') "
                               "ORDER BY (state = 'proposed') DESC, rowid DESC LIMIT 1", (slot_key,)).fetchone()
    return {**(dict(row) if row else {"mode": "auto", "approach": None, "trigger": None}),
            "suggestion": _suggestion(pending)}


def set_mode(slot_key, mode):
    with _db() as conn:
        changed = conn.execute("INSERT INTO conversations(slot_key, mode) VALUES (?, ?) "
                               "ON CONFLICT(slot_key) DO UPDATE SET mode = excluded.mode, approach = NULL, trigger = NULL "
                               "WHERE mode <> excluded.mode",
                               (slot_key, mode)).rowcount
        if changed:
            _retire_pending(conn, slot_key)
    return read(slot_key)


def _retire_pending(conn, slot_key):
    conn.execute("UPDATE suggestions SET state = 'superseded' WHERE slot_key = ? AND state IN ('proposed', 'failed')", (slot_key,))
    conn.execute("UPDATE suggestions SET retry_retired = 1 WHERE slot_key = ? AND state = 'accepted'", (slot_key,))


def record_turn(slot_key, approach, trigger, suggestion=None, *, learner_turn=None):
    with _db() as conn:
        conn.execute("INSERT INTO conversations(slot_key, approach, trigger, learner_turns) VALUES (?, ?, ?, ?) "
                     "ON CONFLICT(slot_key) DO UPDATE SET approach = excluded.approach, trigger = excluded.trigger, "
                     "learner_turns = MAX(conversations.learner_turns + 1, excluded.learner_turns)",
                     (slot_key, approach, trigger, learner_turn or 1))
        if suggestion:
            action = suggestion["action"]
            active = conn.execute("SELECT * FROM suggestions WHERE slot_key = ? AND state IN ('proposed', 'failed', 'accepted')",
                                  (slot_key,))
            turn = conn.execute("SELECT learner_turns FROM conversations WHERE slot_key = ?", (slot_key,)).fetchone()[0]
            fingerprint = json.dumps([slot_key, action["kind"], action["params"], turn if learner_turn is not None else None],
                                     sort_keys=True, ensure_ascii=False)
            identifier = "sg-" + hashlib.sha256(fingerprint.encode()).hexdigest()[:24]
            same_active = any(_same_action(_suggestion(row)["action"], action) for row in active)
            suppressed = suggestion.get("source") == "recommended" and _proactive_suppressed(conn, slot_key, action, turn)
            if not same_active and not suppressed and not conn.execute("SELECT 1 FROM suggestions WHERE id = ?", (identifier,)).fetchone():
                _retire_pending(conn, slot_key)
                conn.execute("INSERT INTO suggestions(id, slot_key, state, proposed_turn, payload) VALUES (?, ?, 'proposed', ?, ?)",
                             (identifier, slot_key, turn, json.dumps(suggestion, ensure_ascii=False)))
    return read(slot_key)


def _same_action(left, right):
    return left["kind"] == right["kind"] and left["params"] == right["params"]


def _proactive_suppressed(conn, slot_key, action, turn):
    latest = conn.execute("SELECT MAX(proposed_turn) FROM suggestions WHERE slot_key = ?", (slot_key,)).fetchone()[0]
    if latest is not None and turn - latest < 2:
        return True
    return any(_same_action(_suggestion(row)["action"], action) for row in conn.execute(
        "SELECT * FROM suggestions WHERE slot_key = ? AND state = 'declined'", (slot_key,)))


_TRANSITIONS = {
    "accepted": ("proposed", "failed"),
    "declined": ("proposed", "failed"),
    "executed": ("accepted",),
    "failed": ("accepted",),
}
_ACTIVITY_ACTIONS = {"exam": "start_mock_exam", "voice": "copy_gemini_prompt"}


def decide(slot_key, identifier, decision, attempt):
    if not isinstance(identifier, str) or len(identifier) != 27 or not identifier.startswith("sg-"):
        raise ValueError("Invalid suggestion")
    if not isinstance(decision, str) or decision not in _TRANSITIONS:
        raise ValueError("Unknown suggestion decision")
    if type(attempt) is not int or not 0 <= attempt <= 2 ** 31 - 1:
        raise ValueError("Invalid suggestion attempt")
    with _db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM suggestions WHERE id = ? AND slot_key = ?", (identifier, slot_key)).fetchone()
        if row is None:
            raise ValueError("Unknown suggestion for this conversation")
        allowed = _TRANSITIONS[decision]
        marks = ",".join("?" for _ in allowed)
        state = "superseded" if decision == "failed" and row["retry_retired"] else decision
        changed = conn.execute(f"UPDATE suggestions SET state = ?, attempt = attempt + ? "
                               f"WHERE id = ? AND slot_key = ? AND attempt = ? AND state IN ({marks})",
                               (state, int(decision == "accepted"), identifier, slot_key, attempt, *allowed)).rowcount
        row = conn.execute("SELECT * FROM suggestions WHERE id = ? AND slot_key = ?", (identifier, slot_key)).fetchone()
        return {"suggestion": _suggestion(row), "changed": bool(changed)}


def bind_activity(slot_key, identifier, attempt, kind, artifact_id):
    """Associate an authoritative worker's artifact with one accepted attempt."""
    if kind not in _ACTIVITY_ACTIONS or not isinstance(artifact_id, str) or not artifact_id:
        return False
    with _db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM suggestions WHERE id = ? AND slot_key = ? AND attempt = ?",
                           (identifier, slot_key, attempt)).fetchone()
        if not row or row["state"] not in ("accepted", "executed", "completed") or _suggestion(row)["action"]["kind"] != _ACTIVITY_ACTIONS[kind]:
            return False
        conn.execute("INSERT OR IGNORE INTO suggestion_activities(kind, artifact_id, slot_key, suggestion_id, attempt) "
                     "VALUES (?, ?, ?, ?, ?)", (kind, artifact_id, slot_key, identifier, attempt))
        bound = conn.execute("SELECT 1 FROM suggestion_activities WHERE kind = ? AND artifact_id = ? AND slot_key = ? "
                             "AND suggestion_id = ? AND attempt = ?", (kind, artifact_id, slot_key, identifier, attempt)).fetchone()
        if bound and row["state"] == "accepted":
            conn.execute("UPDATE suggestions SET state = 'executed' WHERE id = ?", (identifier,))
        return bool(bound)


def eligible_activity(slot_key, identifier, attempt, kind):
    if kind not in _ACTIVITY_ACTIONS or not _path().is_file():
        return False
    with _db() as conn:
        row = conn.execute("SELECT * FROM suggestions WHERE id = ? AND slot_key = ? AND attempt = ? "
                           "AND state IN ('accepted', 'executed') AND retry_retired = 0",
                           (identifier, slot_key, attempt)).fetchone()
        return bool(row and _suggestion(row)["action"]["kind"] == _ACTIVITY_ACTIONS[kind])


def activity_for(kind, artifact_id):
    if not _path().is_file():
        return None
    with _db() as conn:
        row = conn.execute("SELECT slot_key, suggestion_id, attempt FROM suggestion_activities WHERE kind = ? AND artifact_id = ?",
                           (kind, artifact_id)).fetchone()
        return dict(row) if row else None


def complete_activity(kind, artifact_id):
    """Record completion only from an app worker that has verified the artifact's result."""
    if not _path().is_file():
        return False
    with _db() as conn:
        return bool(conn.execute("UPDATE suggestions SET state = 'completed' WHERE state = 'executed' AND EXISTS "
                                 "(SELECT 1 FROM suggestion_activities a WHERE a.kind = ? AND a.artifact_id = ? "
                                 "AND a.suggestion_id = suggestions.id AND a.attempt = suggestions.attempt)",
                                 (kind, artifact_id)).rowcount)
