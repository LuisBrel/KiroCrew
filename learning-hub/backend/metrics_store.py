"""Derived SQLite analytics cache and ephemeral learning telemetry store.

Canonical mastery, study timer totals, spaced-repetition cards, and Gemini Live
transcripts continue to live exclusively in Learning Protocol and the append-only
JSONL files (``ledger.jsonl``, ``cards.jsonl``, ``voice-sessions.jsonl``).
This SQLite store (``<app data>/tutor/metrics.sqlite3``) serves two roles:
1. Rebuildable materialized views (`study_events`, `coaching_snapshots`) kept in
   sync via ``(inode, size)`` watermarks so tutor/coach analytics stay fast.
2. Non-authoritative interactive telemetry & operational ledgers
   (`check_attempts`, `worksheet_runs`, `study_plans`, `outreach_log`).
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import listening_results
import practice
import study_timer
from course_catalog import COURSE_TITLES, COURSES

SCHEMA_VERSION = "1"
MAX_STUDY_EVENTS = 100_000
MAX_CHECK_ATTEMPTS = 50_000
MAX_WORKSHEET_RUNS = 50_000
MAX_PLANS_PER_COURSE = 20
MAX_STUDY_PLAN_DAYS = 365

_DDL = """
CREATE TABLE IF NOT EXISTS schema_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS study_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_uid TEXT NOT NULL UNIQUE,
  ts TEXT NOT NULL,
  course_id TEXT NOT NULL,
  unit_id TEXT,
  section_id TEXT,
  topic_id TEXT,
  event_type TEXT NOT NULL,
  mode TEXT,
  model TEXT,
  outcome TEXT,
  duration_sec INTEGER DEFAULT 0,
  metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_study_events_course_ts ON study_events(course_id, ts);
CREATE INDEX IF NOT EXISTS idx_study_events_course_topic ON study_events(course_id, topic_id);
CREATE INDEX IF NOT EXISTS idx_study_events_type_ts ON study_events(event_type, ts);

CREATE TABLE IF NOT EXISTS check_attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  course_id TEXT NOT NULL,
  section_id TEXT,
  topic_id TEXT,
  slot_key TEXT,
  check_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  correct INTEGER NOT NULL CHECK(correct IN (0, 1)),
  attempts_count INTEGER NOT NULL DEFAULT 1,
  hint_used INTEGER NOT NULL DEFAULT 0,
  concept_tag TEXT
);
CREATE INDEX IF NOT EXISTS idx_check_attempts_course_sec ON check_attempts(course_id, section_id, ts);
CREATE TABLE IF NOT EXISTS check_event_receipts (
  course_id TEXT NOT NULL,
  slot_key TEXT NOT NULL,
  event_id TEXT NOT NULL,
  ts TEXT NOT NULL,
  PRIMARY KEY(course_id, slot_key, event_id)
);

CREATE TABLE IF NOT EXISTS worksheet_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  course_id TEXT NOT NULL,
  section_id TEXT,
  slot_key TEXT,
  language TEXT NOT NULL CHECK(language IN ('python', 'sql')),
  ok INTEGER NOT NULL CHECK(ok IN (0, 1)),
  duration_ms INTEGER DEFAULT 0,
  error_kind TEXT
);
CREATE INDEX IF NOT EXISTS idx_worksheet_runs_course_ts ON worksheet_runs(course_id, ts);
CREATE INDEX IF NOT EXISTS idx_worksheet_runs_course_section ON worksheet_runs(course_id, section_id, ts);

CREATE TABLE IF NOT EXISTS study_plans (
  id TEXT PRIMARY KEY,
  course_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  horizon_days INTEGER NOT NULL DEFAULT 1,
  plan_json TEXT NOT NULL,
  source TEXT NOT NULL CHECK(source IN ('auto', 'tutor', 'coach')),
  status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft', 'active', 'completed', 'dismissed'))
);
CREATE INDEX IF NOT EXISTS idx_study_plans_course ON study_plans(course_id, created_at);

CREATE TABLE IF NOT EXISTS outreach_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  channel TEXT NOT NULL CHECK(channel IN ('reminders', 'imessage')),
  course_id TEXT,
  dedup_key TEXT NOT NULL UNIQUE,
  title_or_preview TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('previewed', 'sent', 'failed', 'blocked')),
  receipt_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_outreach_channel_ts ON outreach_log(channel, ts);

CREATE TABLE IF NOT EXISTS coaching_snapshots (
  course_id TEXT PRIMARY KEY,
  updated_at TEXT NOT NULL,
  source_hash TEXT NOT NULL,
  summary_json TEXT NOT NULL
);
"""


def default_db_path() -> Path:
    return practice.tutor_root() / "metrics.sqlite3"


def _now_iso(now: datetime | None = None) -> str:
    dt = now or datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(ts: str | None) -> datetime | None:
    if not isinstance(ts, str) or not ts.strip():
        return None
    raw = ts.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _quarantine_corrupt(path: Path) -> None:
    if path.exists():
        bad = path.with_name(f"{path.name}.corrupt.{int(time.time())}")
        try:
            os.replace(path, bad)
        except OSError:
            pass
    for suffix in ("-wal", "-shm"):
        side = path.with_name(path.name + suffix)
        if side.exists():
            try:
                side.unlink()
            except OSError:
                pass


def _open_raw(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(_DDL)
    if not any(row[1] == "slot_key" for row in conn.execute("PRAGMA table_info(worksheet_runs)")):
        try:
            conn.execute("ALTER TABLE worksheet_runs ADD COLUMN slot_key TEXT")
        except sqlite3.OperationalError as exc:
            if "duplicate column name" not in str(exc):
                raise
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta(key, value) VALUES (?, ?)",
        ("schema_version", SCHEMA_VERSION),
    )
    # Replay only card reviews once. Older readers indexed them under ingestion time.
    if conn.execute("INSERT OR IGNORE INTO schema_meta(key, value) VALUES ('cards_reviewed_at', '1')").rowcount:
        conn.execute("DELETE FROM study_events WHERE event_type = 'card_review'")
        conn.execute("DELETE FROM schema_meta WHERE key = 'watermark:cards'")
    conn.commit()


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path is not None else default_db_path()
    try:
        conn = _open_raw(path)
        conn.execute("SELECT name FROM sqlite_master LIMIT 1").fetchall()
        row = conn.execute(
            "SELECT value FROM schema_meta WHERE key = 'schema_version'"
        ).fetchone() if conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_meta'"
        ).fetchone() else None
        if row is not None and row["value"] != SCHEMA_VERSION:
            conn.close()
            _quarantine_corrupt(path)
            conn = _open_raw(path)
        init_db(conn)
        return conn
    except sqlite3.DatabaseError:
        try:
            conn.close()
        except Exception:
            pass
        _quarantine_corrupt(path)
        conn = _open_raw(path)
        init_db(conn)
        return conn


def _uid(*parts: object) -> str:
    joined = "|".join(str(p or "") for p in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:32]


def _canonical_files() -> dict[str, Path]:
    return {
        "study_ledger": study_timer.ledger_path(),
        "cards": practice.cards_path(),
        "voice_sessions": practice.tutor_root() / "voice-sessions.jsonl",
    }


def _file_sig(path: Path) -> dict[str, int]:
    if not path.is_file():
        return {"inode": 0, "size": 0}
    st = path.stat()
    return {"inode": int(getattr(st, "st_ino", 0)), "size": int(st.st_size)}


def _read_watermark(conn: sqlite3.Connection, key: str) -> dict[str, int] | None:
    row = conn.execute("SELECT value FROM schema_meta WHERE key = ?", (f"watermark:{key}",)).fetchone()
    if row is None:
        return None
    try:
        val = json.loads(row["value"])
        return {"inode": int(val.get("inode", 0)), "size": int(val.get("size", 0))}
    except (ValueError, TypeError):
        return None


def _write_watermark(conn: sqlite3.Connection, key: str, sig: dict[str, int]) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta(key, value) VALUES (?, ?)",
        (f"watermark:{key}", json.dumps(sig)),
    )


def _ingest_study_ledger(conn: sqlite3.Connection, path: Path, offset: int) -> None:
    if not path.is_file():
        return
    with path.open("rb") as fh:
        fh.seek(offset)
        raw_bytes = fh.read()
    for idx, line_bytes in enumerate(raw_bytes.splitlines()):
        line = line_bytes.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        course = str(row.get("course_id") or "").strip()
        if course not in COURSES:
            continue
        ts = str(row.get("ended_at") or row.get("started_at") or _now_iso())
        kind = str(row.get("kind") or row.get("status") or "focus")
        event_type = "focus_cancel" if kind == "cancelled" else "focus_stop"
        dur = int(row.get("counted_seconds") or 0)
        entry_id = row.get("id") or f"{offset}:{idx}"
        uid = _uid("ledger", entry_id, ts, course, dur)
        meta = {"reason": row.get("reason") or "", "goal": row.get("goal") or ""}
        conn.execute(
            """INSERT OR IGNORE INTO study_events
               (source_uid, ts, course_id, unit_id, section_id, topic_id, event_type, mode, model, outcome, duration_sec, metadata_json)
               VALUES (?, ?, ?, NULL, NULL, ?, ?, NULL, NULL, ?, ?, ?)""",
            (uid, ts, course, row.get("topic_id") or None, event_type, kind, max(0, dur), json.dumps(meta, ensure_ascii=False)),
        )


def _ingest_cards(conn: sqlite3.Connection, path: Path, offset: int) -> None:
    if not path.is_file():
        return
    with path.open("rb") as fh:
        fh.seek(offset)
        raw_bytes = fh.read()
    for idx, line_bytes in enumerate(raw_bytes.splitlines()):
        line = line_bytes.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        course = str(row.get("course_id") or "").strip()
        if course not in COURSES:
            continue
        ts = str(row.get("reviewed_at") or row.get("at") or _now_iso())
        card_id = str(row.get("card_id") or "")
        grade = row.get("grade")
        uid = _uid("card", card_id, ts, grade, row.get("topic_id"), offset + idx)
        outcome = "lapse" if isinstance(grade, int) and grade < 3 else "pass"
        conn.execute(
            """INSERT OR IGNORE INTO study_events
               (source_uid, ts, course_id, unit_id, section_id, topic_id, event_type, mode, model, outcome, duration_sec, metadata_json)
               VALUES (?, ?, ?, NULL, NULL, ?, 'card_review', NULL, NULL, ?, 0, ?)""",
            (uid, ts, course, row.get("topic_id") or None, outcome, json.dumps({"card_id": card_id, "grade": grade})),
        )


def _ingest_voice_sessions(conn: sqlite3.Connection, path: Path, offset: int) -> None:
    if not path.is_file():
        return
    with path.open("rb") as fh:
        fh.seek(offset)
        raw_bytes = fh.read()
    for idx, line_bytes in enumerate(raw_bytes.splitlines()):
        line = line_bytes.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        course = str(row.get("course_id") or "").strip()
        if course not in COURSES:
            continue
        ts = str(row.get("ingested_at") or _now_iso())
        sid = str(row.get("session_id") or f"{offset}:{idx}")
        rep = row.get("report") if isinstance(row.get("report"), dict) else {}
        uid = _uid("voice", sid, course, ts)
        conn.execute(
            """INSERT OR IGNORE INTO study_events
               (source_uid, ts, course_id, unit_id, section_id, topic_id, event_type, mode, model, outcome, duration_sec, metadata_json)
               VALUES (?, ?, ?, NULL, NULL, NULL, 'voice_import', NULL, NULL, 'ingested', 0, ?)""",
            (
                uid,
                ts,
                course,
                json.dumps(
                    {
                        "session_id": sid,
                        "doubts": len(rep.get("doubts_and_questions") or []),
                        "misconceptions": len(rep.get("mistakes_and_misconceptions") or []),
                    },
                    ensure_ascii=False,
                ),
            ),
        )


def sync_from_canonical(conn: sqlite3.Connection | None = None, db_path: Path | None = None) -> dict[str, Any]:
    """Incrementally sync canonical JSONL sources using (inode, size) watermarks."""
    own_conn = conn is None
    conn = conn or connect(db_path)
    try:
        files = _canonical_files()
        need_rebuild = False
        offsets: dict[str, int] = {}
        sigs: dict[str, dict[str, int]] = {}
        for name, path in files.items():
            sig = _file_sig(path)
            sigs[name] = sig
            prev = _read_watermark(conn, name)
            if prev is None:
                offsets[name] = 0
            elif sig["inode"] != prev["inode"] or sig["size"] < prev["size"]:
                need_rebuild = True
                break
            else:
                offsets[name] = prev["size"]

        if need_rebuild:
            if own_conn:
                conn.close()
                conn = None
            return rebuild_from_canonical(db_path=db_path)

        changed = []
        for name, path in files.items():
            sig = sigs[name]
            off = offsets[name]
            if sig["size"] > off or _read_watermark(conn, name) is None:
                if name == "study_ledger":
                    _ingest_study_ledger(conn, path, off)
                elif name == "cards":
                    _ingest_cards(conn, path, off)
                elif name == "voice_sessions":
                    _ingest_voice_sessions(conn, path, off)
                _write_watermark(conn, name, sig)
                changed.append(name)
        conn.commit()
        return {"rebuilt": False, "synced": changed}
    finally:
        if own_conn and conn is not None:
            conn.close()


def rebuild_from_canonical(db_path: Path | None = None) -> dict[str, Any]:
    """Atomically rebuild derived study_events from canonical files into a fresh temp SQLite DB."""
    path = Path(db_path) if db_path is not None else default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    preserved: dict[str, list[tuple[Any, ...]]] = {}
    if path.is_file():
        try:
            old = _open_raw(path)
            worksheet_slot = ("slot_key" if any(row[1] == "slot_key" for row in old.execute("PRAGMA table_info(worksheet_runs)"))
                              else "NULL AS slot_key")
            for table, cols in (
                ("check_attempts", "ts,course_id,section_id,topic_id,slot_key,check_id,kind,correct,attempts_count,hint_used,concept_tag"),
                ("check_event_receipts", "course_id,slot_key,event_id,ts"),
                ("worksheet_runs", f"ts,course_id,section_id,language,ok,duration_ms,error_kind,{worksheet_slot}"),
                ("study_plans", "id,course_id,created_at,horizon_days,plan_json,source,status"),
                ("outreach_log", "ts,channel,course_id,dedup_key,title_or_preview,status,receipt_json"),
            ):
                if old.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
                    preserved[table] = [tuple(r) for r in old.execute(f"SELECT {cols} FROM {table}").fetchall()]
            old.close()
        except sqlite3.DatabaseError:
            preserved = {}

    tmp = path.with_name(f"{path.name}.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp")
    conn = _open_raw(tmp)
    try:
        init_db(conn)
        for table, cols, rows in (
            ("check_attempts", "ts,course_id,section_id,topic_id,slot_key,check_id,kind,correct,attempts_count,hint_used,concept_tag", preserved.get("check_attempts", [])),
            ("check_event_receipts", "course_id,slot_key,event_id,ts", preserved.get("check_event_receipts", [])),
            ("worksheet_runs", "ts,course_id,section_id,language,ok,duration_ms,error_kind,slot_key", preserved.get("worksheet_runs", [])),
            ("study_plans", "id,course_id,created_at,horizon_days,plan_json,source,status", preserved.get("study_plans", [])),
            ("outreach_log", "ts,channel,course_id,dedup_key,title_or_preview,status,receipt_json", preserved.get("outreach_log", [])),
        ):
            if rows:
                marks = ",".join(["?"] * len(rows[0]))
                conn.executemany(f"INSERT OR IGNORE INTO {table} ({cols}) VALUES ({marks})", rows)

        files = _canonical_files()
        _ingest_study_ledger(conn, files["study_ledger"], 0)
        _ingest_cards(conn, files["cards"], 0)
        _ingest_voice_sessions(conn, files["voice_sessions"], 0)
        for name, fpath in files.items():
            _write_watermark(conn, name, _file_sig(fpath))
        prune_retention(conn)
        conn.commit()
    finally:
        conn.close()
    os.replace(tmp, path)
    for suffix in ("-wal", "-shm"):
        side = tmp.with_name(tmp.name + suffix)
        if side.exists():
            try:
                side.unlink()
            except OSError:
                pass
    return {"rebuilt": True, "synced": list(_canonical_files().keys())}


def prune_retention(conn: sqlite3.Connection, *, now: datetime | None = None) -> None:
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    cut_365 = (ref - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cut_180 = (ref - timedelta(days=180)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cut_90 = (ref - timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cut_48h = (ref - timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")

    conn.execute("DELETE FROM study_events WHERE ts < ?", (cut_365,))
    conn.execute(
        "DELETE FROM study_events WHERE id NOT IN (SELECT id FROM study_events ORDER BY ts DESC, id DESC LIMIT ?)",
        (MAX_STUDY_EVENTS,),
    )
    conn.execute("DELETE FROM check_attempts WHERE ts < ?", (cut_180,))
    conn.execute(
        "DELETE FROM check_attempts WHERE id NOT IN (SELECT id FROM check_attempts ORDER BY ts DESC, id DESC LIMIT ?)",
        (MAX_CHECK_ATTEMPTS,),
    )
    conn.execute("DELETE FROM worksheet_runs WHERE ts < ?", (cut_180,))
    conn.execute(
        "DELETE FROM worksheet_runs WHERE id NOT IN (SELECT id FROM worksheet_runs ORDER BY ts DESC, id DESC LIMIT ?)",
        (MAX_WORKSHEET_RUNS,),
    )
    conn.execute("DELETE FROM outreach_log WHERE ts < ? OR (status = 'previewed' AND ts < ?)", (cut_90, cut_48h))
    courses = [r[0] for r in conn.execute("SELECT DISTINCT course_id FROM study_plans").fetchall()]
    for cid in courses:
        conn.execute(
            """DELETE FROM study_plans WHERE course_id = ? AND id NOT IN (
                 SELECT id FROM study_plans WHERE course_id = ? ORDER BY created_at DESC LIMIT ?
               )""",
            (cid, cid, MAX_PLANS_PER_COURSE),
        )


def record_check_attempt(
    course_id: str,
    *,
    check_id: str,
    kind: str,
    correct: bool,
    attempts_count: int = 1,
    hint_used: bool = False,
    section_id: str | None = None,
    topic_id: str | None = None,
    slot_key: str | None = None,
    concept_tag: str | None = None,
    event_id: str | None = None,
    now: datetime | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    if not isinstance(check_id, str) or not check_id.strip() or len(check_id) > 128:
        raise ValueError("Invalid check_id")
    if kind not in ("mcq", "numeric", "cloze"):
        raise ValueError("Unsupported check kind")
    if event_id is not None and (not isinstance(event_id, str) or not 1 <= len(event_id) <= 200
                                 or not isinstance(slot_key, str) or len(slot_key) > 200
                                 or not slot_key.startswith(f"learning-{course_id}-")):
        raise ValueError("Check event needs a valid course session and event ID")
    stamp = _now_iso(now)
    attempts = max(1, min(20, int(attempts_count)))
    conn = connect(db_path)
    try:
        if event_id is not None and not conn.execute(
            "INSERT OR IGNORE INTO check_event_receipts(course_id, slot_key, event_id, ts) VALUES (?, ?, ?, ?)",
            (course_id, slot_key, event_id, stamp),
        ).rowcount:
            return {"recorded": False, "duplicate": True, "course_id": course_id, "check_id": check_id}
        conn.execute(
            """INSERT INTO check_attempts
               (ts, course_id, section_id, topic_id, slot_key, check_id, kind, correct, attempts_count, hint_used, concept_tag)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                stamp,
                course_id,
                str(section_id)[:128] if section_id else None,
                str(topic_id)[:128] if topic_id else None,
                str(slot_key)[:200] if slot_key else None,
                check_id.strip(),
                kind,
                1 if correct else 0,
                attempts,
                1 if hint_used else 0,
                str(concept_tag)[:128] if concept_tag else None,
            ),
        )
        conn.execute(
            """INSERT OR IGNORE INTO study_events
               (source_uid, ts, course_id, unit_id, section_id, topic_id, event_type, mode, model, outcome, duration_sec, metadata_json)
               VALUES (?, ?, ?, NULL, ?, ?, 'check_attempt', NULL, NULL, ?, 0, ?)""",
            (
                _uid("check", course_id, stamp, check_id, correct, uuid.uuid4().hex),
                stamp,
                course_id,
                str(section_id)[:128] if section_id else None,
                str(topic_id)[:128] if topic_id else None,
                "pass" if correct else "fail",
                json.dumps({"check_id": check_id, "kind": kind, "attempts_count": attempts}),
            ),
        )
        conn.commit()
        return {"recorded": True, "ts": stamp, "course_id": course_id, "check_id": check_id, "correct": bool(correct)}
    finally:
        conn.close()


def record_worksheet_run(
    course_id: str,
    *,
    language: str,
    ok: bool,
    duration_ms: int = 0,
    section_id: str | None = None,
    slot_key: str | None = None,
    error_kind: str | None = None,
    now: datetime | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    if slot_key is not None and (not isinstance(slot_key, str) or len(slot_key) > 200 or
                                 not slot_key.startswith(f"learning-{course_id}-")):
        raise ValueError("Invalid worksheet course session")
    lang = "sql" if str(language).strip().lower() == "sql" else "python"
    stamp = _now_iso(now)
    dur = max(0, min(600_000, int(duration_ms)))
    conn = connect(db_path)
    try:
        conn.execute(
            """INSERT INTO worksheet_runs
               (ts, course_id, section_id, language, ok, duration_ms, error_kind, slot_key)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                stamp,
                course_id,
                str(section_id)[:128] if section_id else None,
                lang,
                1 if ok else 0,
                dur,
                str(error_kind)[:64] if error_kind else None,
                slot_key,
            ),
        )
        conn.execute(
            """INSERT OR IGNORE INTO study_events
               (source_uid, ts, course_id, unit_id, section_id, topic_id, event_type, mode, model, outcome, duration_sec, metadata_json)
               VALUES (?, ?, ?, NULL, ?, NULL, 'worksheet_run', 'apply', NULL, ?, ?, ?)""",
            (
                _uid("ws", course_id, stamp, lang, ok, uuid.uuid4().hex),
                stamp,
                course_id,
                str(section_id)[:128] if section_id else None,
                "execution-ok" if ok else "execution-error",
                max(0, dur // 1000),
                json.dumps({"language": lang, "error_kind": error_kind or ""}),
            ),
        )
        conn.commit()
        return {"recorded": True, "ts": stamp, "course_id": course_id, "language": lang, "ok": bool(ok)}
    finally:
        conn.close()


def record_mode_event(
    course_id: str,
    *,
    from_mode: str,
    to_mode: str,
    reason: str = "",
    section_id: str | None = None,
    source: str = "manual",
    now: datetime | None = None,
    db_path: Path | None = None,
) -> None:
    if course_id not in COURSES:
        return
    stamp = _now_iso(now)
    conn = connect(db_path)
    try:
        conn.execute(
            """INSERT OR IGNORE INTO study_events
               (source_uid, ts, course_id, unit_id, section_id, topic_id, event_type, mode, model, outcome, duration_sec, metadata_json)
               VALUES (?, ?, ?, NULL, ?, NULL, 'mode_switch', ?, NULL, ?, 0, ?)""",
            (
                _uid("mode", course_id, stamp, from_mode, to_mode, uuid.uuid4().hex),
                stamp,
                course_id,
                str(section_id)[:128] if section_id else None,
                to_mode[:32],
                source[:32],
                json.dumps({"from": from_mode, "to": to_mode, "reason": reason[:200]}, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def save_study_plan(
    course_id: str,
    plan_payload: dict[str, Any],
    *,
    source: str = "coach",
    horizon_days: int = 1,
    status: str = "active",
    plan_id: str | None = None,
    now: datetime | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    if source not in ("auto", "tutor", "coach"):
        raise ValueError("Invalid plan source")
    if status not in ("draft", "active", "completed", "dismissed"):
        raise ValueError("Invalid plan status")
    stamp = _now_iso(now)
    pid = plan_id or ("plan-" + uuid.uuid4().hex[:16])
    horizon = max(1, min(MAX_STUDY_PLAN_DAYS, int(horizon_days)))
    conn = connect(db_path)
    try:
        conn.execute(
            """INSERT OR REPLACE INTO study_plans (id, course_id, created_at, horizon_days, plan_json, source, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (pid, course_id, stamp, horizon, json.dumps(plan_payload, ensure_ascii=False), source, status),
        )
        prune_retention(conn, now=now)
        conn.commit()
        return {"id": pid, "course_id": course_id, "created_at": stamp, "horizon_days": horizon, "source": source, "status": status, "plan": plan_payload}
    finally:
        conn.close()


def get_study_plan(plan_id: str, *, db_path: Path | None = None) -> dict[str, Any] | None:
    if not isinstance(plan_id, str) or not plan_id:
        return None
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT id, course_id, created_at, horizon_days, plan_json, source, status FROM study_plans WHERE id = ?",
            (plan_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "course_id": row["course_id"],
            "created_at": row["created_at"],
            "horizon_days": row["horizon_days"],
            "source": row["source"],
            "status": row["status"],
            "plan": json.loads(row["plan_json"]),
        }
    finally:
        conn.close()


def list_study_plans(course_id: str, *, limit: int = 5, db_path: Path | None = None) -> list[dict[str, Any]]:
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    return list_all_study_plans(course_id=course_id, limit=max(1, min(20, int(limit))), db_path=db_path)


def list_all_study_plans(*, course_id: str | None = None, limit: int = 20,
                         db_path: Path | None = None) -> list[dict[str, Any]]:
    if course_id is not None and course_id not in COURSES:
        raise ValueError("Unknown course")
    if type(limit) is not int or not 1 <= limit <= MAX_PLANS_PER_COURSE * len(COURSES):
        raise ValueError("Invalid study-plan limit")
    where = "WHERE course_id = ?" if course_id is not None else ""
    params = (limit,) if course_id is None else (course_id, limit)
    conn = connect(db_path)
    try:
        rows = conn.execute(
            f"""SELECT id, course_id, created_at, horizon_days, plan_json, source, status
                FROM study_plans {where} ORDER BY created_at DESC, rowid DESC LIMIT ?""",
            params,
        ).fetchall()
        out = []
        for row in rows:
            try:
                body = json.loads(row["plan_json"])
            except ValueError:
                body = {}
            out.append({
                "id": row["id"],
                "course_id": row["course_id"],
                "created_at": row["created_at"],
                "horizon_days": row["horizon_days"],
                "source": row["source"],
                "status": row["status"],
                "plan": body,
            })
        return out
    finally:
        conn.close()


def check_outreach_allowed(
    channel: str,
    *,
    dedup_key: str,
    cooldown_hours: float = 0.0,
    max_24h: int = 10,
    now: datetime | None = None,
    db_path: Path | None = None,
) -> tuple[bool, str]:
    if channel not in ("reminders", "imessage"):
        return False, "invalid_channel"
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    cut_24h = (ref - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn = connect(db_path)
    try:
        existing = conn.execute(
            "SELECT status FROM outreach_log WHERE dedup_key = ?", (dedup_key,)
        ).fetchone()
        if existing is not None and existing["status"] == "sent":
            return False, "duplicate_dedup_key"
        sent_count = conn.execute(
            "SELECT COUNT(*) AS n FROM outreach_log WHERE channel = ? AND status = 'sent' AND ts >= ?",
            (channel, cut_24h),
        ).fetchone()["n"]
        if sent_count >= max_24h:
            return False, f"rate_limit_24h:{max_24h}"
        if cooldown_hours > 0:
            cut_cd = (ref - timedelta(hours=cooldown_hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
            recent = conn.execute(
                "SELECT ts FROM outreach_log WHERE channel = ? AND status = 'sent' AND ts >= ? ORDER BY ts DESC LIMIT 1",
                (channel, cut_cd),
            ).fetchone()
            if recent is not None:
                return False, f"cooldown_active:{cooldown_hours}h"
        return True, "ok"
    finally:
        conn.close()


def log_outreach(
    channel: str,
    *,
    course_id: str | None,
    dedup_key: str,
    title_or_preview: str,
    status: str,
    receipt: dict[str, Any] | None = None,
    now: datetime | None = None,
    db_path: Path | None = None,
) -> None:
    if channel not in ("reminders", "imessage"):
        raise ValueError("Invalid outreach channel")
    if status not in ("previewed", "sent", "failed", "blocked"):
        raise ValueError("Invalid outreach status")
    stamp = _now_iso(now)
    conn = connect(db_path)
    try:
        conn.execute(
            """INSERT OR REPLACE INTO outreach_log
               (ts, channel, course_id, dedup_key, title_or_preview, status, receipt_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                stamp,
                channel,
                course_id,
                dedup_key,
                title_or_preview[:400],
                status,
                json.dumps(receipt or {}, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_course_metrics(
    course_id: str,
    *,
    section_id: str | None = None,
    topic_id: str | None = None,
    slot_key: str | None = None,
    now: datetime | None = None,
    sync: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    ref = ref.astimezone(timezone.utc)
    cut_7d = (ref - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cut_30d = (ref - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cut_24h = (ref - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = _now_iso(ref)

    if sync and not slot_key:
        sync_from_canonical(db_path=db_path)
    conn = connect(db_path)
    try:
        sec_rows = conn.execute(
            "SELECT ts, duration_sec FROM study_events WHERE course_id = ? AND event_type = 'focus_stop' AND ts BETWEEN ? AND ?",
            (course_id, cut_30d, end),
        ).fetchall() if not slot_key else []
        focus_7d_sec = sum(int(r["duration_sec"] or 0) for r in sec_rows if r["ts"] >= cut_7d)
        focus_30d_sec = sum(int(r["duration_sec"] or 0) for r in sec_rows)
        active_days = {r["ts"][:10] for r in sec_rows if int(r["duration_sec"] or 0) > 0}

        base = "course_id = ? AND ts BETWEEN ? AND ?"
        base_args = (course_id, cut_30d, end)
        if slot_key:
            base += " AND slot_key = ?"
            base_args += (slot_key,)
        checks = conn.execute(f"SELECT COUNT(*) AS n, SUM(correct) AS passed FROM check_attempts WHERE {base}",
                              base_args).fetchone()
        chk_total, chk_passed = checks["n"], checks["passed"] or 0
        condition, scope_args = "", ()
        if section_id:
            condition, scope_args = " AND section_id = ?", (section_id,)
            if topic_id:
                condition += " AND (topic_id = ? OR topic_id IS NULL)"
                scope_args += (topic_id,)
        elif topic_id:
            condition, scope_args = " AND topic_id = ?", (topic_id,)
        sec_chk_rows = conn.execute(
            f"SELECT ts, correct, attempts_count, hint_used FROM check_attempts WHERE {base}{condition} ORDER BY ts DESC, id DESC",
            base_args + scope_args,
        ).fetchall() if condition else []
        consecutive_misses_24h = 0
        for r in sec_chk_rows:
            if r["ts"] < cut_24h:
                break
            if int(r["correct"]) == 0:
                consecutive_misses_24h += 1
            else:
                break
        sec_passed = sum(1 for r in sec_chk_rows if int(r["correct"]) == 1)
        assisted = [r for r in sec_chk_rows if r["hint_used"] or r["attempts_count"] > 1]
        independent = [r for r in sec_chk_rows if not r["hint_used"] and r["attempts_count"] == 1]

        ws_rows = conn.execute(
            f"SELECT ts, section_id, language, ok FROM worksheet_runs WHERE {base} ORDER BY ts DESC, id DESC",
            base_args,
        ).fetchall()
        ws_sec_rows = [r for r in ws_rows if section_id and r["section_id"] == section_id]
        card_rows = conn.execute(
            "SELECT outcome FROM study_events WHERE course_id = ? AND event_type = 'card_review' AND ts BETWEEN ? AND ?",
            (course_id, cut_30d, end),
        ).fetchall() if not slot_key else []
        voice_count = conn.execute(
            "SELECT COUNT(*) AS n FROM study_events WHERE course_id = ? AND event_type = 'voice_import'",
            (course_id,),
        ).fetchone()["n"] if not slot_key else None

        summary = {
            "course_id": course_id,
            "focus_minutes_7d": round(focus_7d_sec / 60.0, 1),
            "focus_minutes_30d": round(focus_30d_sec / 60.0, 1),
            "active_days_30d": len(active_days),
            "check_attempts_total": chk_total,
            "check_pass_rate": round(chk_passed / chk_total, 3) if chk_total else None,
            "section_attempts": len(sec_chk_rows),
            "section_passed": sec_passed,
            "section_consecutive_misses_24h": consecutive_misses_24h,
            "worksheet_runs_total": len(ws_rows),
            "worksheet_runs_section": len(ws_sec_rows),
            "worksheet_execution_ok_section": sum(int(r["ok"]) for r in ws_sec_rows),
            "worksheet_passed_section": 0,  # legacy compatibility: execution contains no correctness grade
            "worksheet_last_language": ws_rows[0]["language"] if ws_rows else None,
            "card_reviews_30d": len(card_rows),
            "card_lapses_30d": sum(1 for r in card_rows if r["outcome"] == "lapse"),
            "voice_imports_total": voice_count,
            "evidence": {
                "window_days": 30,
                "scope": {"course_id": course_id, "section_id": section_id, "topic_id": topic_id, "slot_key": slot_key},
                "graded_checks": {"correct": sec_passed, "attempts": len(sec_chk_rows)},
                "assisted_checks": {"correct": sum(int(r["correct"]) for r in assisted), "attempts": len(assisted)},
                "independent_checks": {"correct": sum(int(r["correct"]) for r in independent), "attempts": len(independent)},
                "worksheet_execution": {"succeeded": sum(int(r["ok"]) for r in ws_sec_rows), "runs": len(ws_sec_rows)},
            },
        }
        if course_id in ('german', 'german-c1') and section_id and not slot_key:
            listening = listening_results.summarize(course_id, section_id, cut_30d, end, db_path=db_path)
            if listening is not None:
                summary['evidence']['listening_practice'] = listening
        if not (section_id or topic_id or slot_key):
            src_hash = hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()[:16]
            conn.execute(
                "INSERT OR REPLACE INTO coaching_snapshots(course_id, updated_at, source_hash, summary_json) VALUES (?, ?, ?, ?)",
                (course_id, end, src_hash, json.dumps(summary, ensure_ascii=False)),
            )
            conn.commit()
        return summary
    finally:
        conn.close()


def get_overview_metrics(*, now: datetime | None = None, sync: bool = True, db_path: Path | None = None) -> dict[str, Any]:
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    conn = connect(db_path)
    try:
        if sync:
            sync_from_canonical(conn=conn, db_path=db_path)
    finally:
        conn.close()
    per_course = {}
    for cid in COURSES:
        m = get_course_metrics(cid, now=ref, sync=False, db_path=db_path)
        per_course[cid] = {
            "title": COURSE_TITLES.get(cid, cid),
            **m,
        }
    return {
        "updated_at": _now_iso(ref),
        "total_focus_minutes_7d": round(sum(v["focus_minutes_7d"] for v in per_course.values()), 1),
        "total_check_attempts": sum(v["check_attempts_total"] for v in per_course.values()),
        "total_worksheet_runs": sum(v["worksheet_runs_total"] for v in per_course.values()),
        "courses": per_course,
    }
