"""Explicit, person-operated study timer and an append-only study ledger.

Why this module exists. The app used to infer "active study" from a course
session's ``started_at`` -- any tutor chat that was never closed made the
overview claim a session was running (45+ hours of accrued "study" in the
installed data). That is false: an open chat is not study, page presence is not
study, a checkpoint is not study. Study time is now only ever what the person
explicitly STARTED on the timer and the wall-clock spans the timer itself
recorded.

Rules this module keeps:

* The timer is explicit. Nothing starts accruing without a start call from the
  person; ``start`` refuses while a timer already exists (one timer accrues
  globally, so no two courses can double-count the same wall-clock minute).
* Paused time never counts, and neither do breaks. Counted focus seconds are
  the sum of the recorded focus spans and nothing else.
* Every span is a persisted wall-clock anchor (UTC instants). A crash, reload
  or gateway restart re-derives the live elapsed time from those anchors -- it
  never invents or loses time because nothing lives in memory.
* The ledger is append-only (JSONL, fsync on append). ``stop`` appends a
  completed entry; ``cancel`` appends a cancelled entry with
  ``counted_seconds: 0`` so cancellations are visible as a pattern while never
  fabricating study time. There is no update or delete path.
* Legacy sessions (open ``started_at`` recorded before the timer existed) are
  classified ``unverified/abandoned`` ONCE by :func:`migrate_legacy` and
  contribute zero duration forever after. The protocol records themselves are
  never rewritten -- the classification lives in this app's own storage.
* Writes are atomic (tmp + ``os.replace``), keep a recoverable timestamped
  backup, and every mutating request can carry an ``op_id`` so a retried or
  duplicated request is idempotent instead of double-counted.
* The op-replay cache and the reflection log are read as a bounded *newest
  window*. Both grow with use, and a reader that refused them the moment they
  passed a fixed size used to disable idempotency (or break every summary)
  permanently. The ledger itself stays exact: it refuses an oversized file
  rather than silently summing a partial total. A torn final line -- the only
  corruption an fsynced append can legitimately leave -- is dropped on read.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from pathlib import Path

SCHEMA_VERSION = 1
LEDGER_ENTRY_SCHEMA = "learning-hub.study-ledger/v1"
METHOD = "explicit_timer"
try:
    APP_VERSION = json.loads((Path(__file__).resolve().parents[1] / "app.json").read_text(encoding="utf-8"))["version"]
except (OSError, ValueError, KeyError, TypeError):
    APP_VERSION = "unknown"

#: Fixed Pomodoro presets. `custom` takes explicit focus/break minutes.
PRESETS = {
    "focus25": {"id": "focus25", "label": "25 / 5", "focus_minutes": 25, "break_minutes": 5},
    "focus50": {"id": "focus50", "label": "50 / 10", "focus_minutes": 50, "break_minutes": 10},
}
MIN_FOCUS_MINUTES = 1
MAX_FOCUS_MINUTES = 240
MIN_BREAK_MINUTES = 1
MAX_BREAK_MINUTES = 120
#: A completed session shorter than this is a "very short session" signal.
SHORT_SESSION_MINUTES = 5
#: Cancelled/short sessions within this window form the repeated-cancellation signal.
CANCELLATION_WINDOW_DAYS = 7
CANCELLATION_SIGNAL_THRESHOLD = 3
#: A course/topic untouched for this long shows a "gap" pattern.
GAP_WINDOW_DAYS = 7
#: Planned session slots within this window are checked for misses.
MISSED_WINDOW_DAYS = 14

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_OP_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_GOAL_MAX = 200
_NOTE_MAX = 1000
_REASON_MAX = 200
_REASONS = ("ran out of time", "interrupted", "lost focus", "wrong material",
            "felt unwell", "other")
#: Public alias so the read routes can hand the UI its exact vocabulary instead
#: of the UI keeping a copy that can drift from what the validators accept.
REASONS = _REASONS

#: Upper bound on the ledger file we are willing to read in one call.
MAX_LEDGER_BYTES = 8 * 1024 * 1024
MAX_TIMER_BYTES = 64 * 1024
MAX_PREFS_BYTES = 64 * 1024
MAX_OPS = 500
#: Byte window read from the op-replay cache. It must be comfortably larger than
#: ``MAX_OPS`` entries (each entry stores the result it replayed) or a full log
#: would be refused and replay silently lost; see ``_load_ops``.
MAX_OPS_BYTES = 4 * 1024 * 1024
#: Byte window read from the reflection log when aggregating recorded reasons.
MAX_REFLECTION_READ_BYTES = 256 * 1024
#: One process-wide transaction lock for every timer, ledger, preference and
#: reflection mutation. ThreadingHTTPServer can deliver overlapping requests;
#: the resources are whole-file read-modify-write operations, so serializing
#: them avoids duplicate sequences, lost preference fields and double stops.
_MUTATION_LOCK = threading.RLock()


def _app_data() -> Path:
    """The app's own data directory (``storage: true`` in app.json)."""
    return Path(__file__).resolve().parents[1] / "data"


def study_root() -> Path:
    return _app_data() / "study"


def timer_path() -> Path:
    return study_root() / "timer.json"


def ledger_path() -> Path:
    return study_root() / "ledger.jsonl"


def prefs_path() -> Path:
    return study_root() / "prefs.json"


def reflections_path() -> Path:
    return study_root() / "reflections.jsonl"


def migration_path() -> Path:
    return study_root() / "migration.json"


def ops_path() -> Path:
    return study_root() / "ops.jsonl"


# ---------------------------------------------------------------- time helpers

def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def local_date(value=None) -> str:
    """The learner-host local calendar date for an ISO instant (or now)."""
    epoch = parse_iso(value) if value is not None else time.time()
    if epoch is None:
        epoch = time.time()
    return time.strftime("%Y-%m-%d", time.localtime(epoch))


def parse_iso(value):
    """Parse a stored UTC instant to epoch seconds, or None when unusable."""
    if not isinstance(value, str) or not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        import datetime as _dt
        parsed = _dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=_dt.timezone.utc)
    return parsed.timestamp()


def _seconds_between(start, end) -> float | None:
    a, b = parse_iso(start), parse_iso(end)
    if a is None or b is None or b < a:
        return None
    return b - a


# ------------------------------------------------------------------- storage

def _atomic_write(path: Path, data: dict, *, backup: bool = True) -> None:
    """Atomic JSON write with a timestamped, recoverable backup of the prior file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if backup and path.is_file():
        bak = path.with_name(f"{path.name}.bak-{int(time.time())}")
        try:
            bak.write_bytes(path.read_bytes())
        except OSError:
            pass
    # A unique temp name: two concurrent writers to the same file used to share
    # "*.tmp", so one could replace the other's half-written temp.
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def _read_json(path: Path, cap: int):
    if not path.is_file():
        return None
    raw = path.read_bytes()
    if len(raw) > cap:
        raise ValueError(f"{path.name} is larger than expected; refusing to read it")
    try: return json.loads(raw or b"null")
    except ValueError:
        # The jsonl readers already label a malformed file; this one let
        # json.loads' own message ("Expecting property name enclosed in double
        # quotes...") reach the caller as the 400 text instead.
        raise ValueError(f"{path.name} contains malformed JSON") from None


def _append_jsonl(path: Path, record: dict) -> None:
    """Append one record with fsync. The only write path into the ledger."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _parse_jsonl(text: str, name: str) -> list:
    """Parse JSONL text, tolerating only a torn *final* line.

    Every append is fsynced, so a hard crash can leave the last line
    half-written. That single trailing line is dropped -- the contract these
    append-only files have always documented. Any earlier malformed line means
    the file was tampered with, and the caller is told rather than served part
    of the file.
    """
    lines = [line.strip() for line in text.splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    rows = []
    for index, line in enumerate(lines):
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            if index == len(lines) - 1:
                break
            raise ValueError(f"{name} contains a malformed record")
    return rows


def _read_jsonl(path: Path, cap: int = MAX_LEDGER_BYTES) -> list:
    if not path.is_file():
        return []
    if path.stat().st_size > cap:
        raise ValueError(f"{path.name} is larger than expected; refusing to read it")
    return _parse_jsonl(path.read_text(encoding="utf-8"), path.name)


def _read_jsonl_tail(path: Path, cap: int) -> list:
    """Read the newest ``cap`` bytes of an append-only file.

    For caches where only a recent window is meaningful (the op-replay cache and
    the recorded reflection reasons), reading the tail keeps the reader working
    no matter how large the file grew. The window may begin mid-record, so that
    partial first line is dropped. Exact aggregates -- the ledger totals -- use
    :func:`_read_jsonl`, which refuses an oversized file rather than silently
    summing a partial ledger.
    """
    if not path.is_file():
        return []
    size = path.stat().st_size
    if size <= cap:
        return _parse_jsonl(path.read_text(encoding="utf-8"), path.name)
    with open(path, "rb") as handle:
        handle.seek(size - cap)
        text = handle.read().decode("utf-8", "replace")
    first = text.find("\n")
    return _parse_jsonl(text[first + 1:] if first >= 0 else "", path.name)


# --------------------------------------------------------------- idempotency

def _load_ops() -> list:
    """Newest window of the op-replay cache.

    A live defect: the cache used to be read under a fixed 256 KiB cap, but each
    entry stores the whole result it replayed, so the cap was exceeded long
    before ``MAX_OPS`` entries. The reader then refused the file, ``_load_ops``
    returned an empty list, and *every* ``op_id`` replay was silently re-applied
    (a duplicated start/stop wrote twice) while the trim below never ran. The
    newest window is what replay needs, so read that and let the trim keep the
    file bounded. Malformed interior data is still reported, not half-parsed.
    """
    return _read_jsonl_tail(ops_path(), cap=MAX_OPS_BYTES)


def _replay_op(op_id: str):
    """Return the recorded row for a previously applied op, or None."""
    if not op_id:
        return None
    for row in reversed(_load_ops()):
        if isinstance(row, dict) and row.get("op_id") == op_id:
            return row
    return None


def _record_op(op_id: str, action_name: str, result) -> None:
    if not op_id:
        return
    _append_jsonl(ops_path(), {"op_id": op_id, "action": action_name, "at": now_utc(), "result": result})
    # Keep the ops log bounded: rewind to the newest MAX_OPS records atomically.
    try:
        rows = _load_ops()
        if len(rows) > MAX_OPS:
            rows = rows[-MAX_OPS:]
            tmp = ops_path().with_name(f"ops.jsonl.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp")
            tmp.write_text("".join(
                json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                for r in rows
            ))
            os.replace(tmp, ops_path())
    except (OSError, ValueError):
        pass


def _run_op(op_id: str, action, action_name: str = ""):
    """Apply a mutating action at most once per ``op_id``.

    The key identifies ONE operation, so a replay is only correct for the same
    action. Reusing a key for a different action used to replay the other
    action's result and skip the new write: a client sent ``timer/cancel`` with
    the key it had already used for ``timer/start`` and was told
    ``{"status": "started"}`` while the timer kept running (observed live).
    Refuse that reuse instead of answering with somebody else's success.
    """
    if op_id is not None and not (isinstance(op_id, str) and _OP_ID_RE.match(op_id)):
        raise ValueError("Invalid op_id")
    with _MUTATION_LOCK:
        row = _replay_op(op_id) if op_id else None
        if row is not None:
            recorded = row.get("action")
            # A row written before actions were recorded has no name; keeping the
            # idempotent replay for it is the only claim that row can support.
            if isinstance(recorded, str) and action_name and recorded != action_name:
                raise ValueError("This op_id was already used for a different action; use a new op_id")
            result = row.get("result")
            if not isinstance(result, dict):
                raise ValueError("The recorded op result cannot be replayed")
            return {**result, "replayed": True}
        result = action()
        _record_op(op_id, action_name, result) if op_id else None
        return result


# ------------------------------------------------------------------ validation

def _course_id(value: str) -> str:
    if not isinstance(value, str) or not _ID_RE.match(value):
        raise ValueError("Invalid course id")
    return value


def _topic_id(value):
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not _ID_RE.match(value):
        raise ValueError("Invalid topic id")
    return value


def _bounded_text(value, *, cap: int, name: str):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Invalid {name}")
    text = value.strip()
    if len(text) > cap:
        raise ValueError(f"{name} is too long")
    return text or None


def _minutes(value, *, lo: int, hi: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Invalid {name}")
    whole = int(value)
    if whole != value or whole < lo or whole > hi:
        raise ValueError(f"{name} must be a whole number of minutes between {lo} and {hi}")
    return whole


def resolve_preset(payload: dict) -> dict:
    """The pomodoro settings a start request selects, validated.

    ``preset_id`` selects a fixed preset; ``custom`` requires explicit
    focus/break minutes. Either way the resolved numbers are what get persisted
    with the timer and written into the ledger entry, so a later preset change
    cannot retroactively alter a recorded session.
    """
    preset_id = payload.get("preset_id") or "focus25"
    if not isinstance(preset_id, str):
        raise ValueError("Invalid preset_id")
    if preset_id in PRESETS:
        chosen = dict(PRESETS[preset_id])
    elif preset_id == "custom":
        chosen = {
            "id": "custom",
            "label": "custom",
            "focus_minutes": _minutes(payload.get("focus_minutes"), lo=MIN_FOCUS_MINUTES,
                                     hi=MAX_FOCUS_MINUTES, name="focus_minutes"),
            "break_minutes": _minutes(payload.get("break_minutes"), lo=MIN_BREAK_MINUTES,
                                      hi=MAX_BREAK_MINUTES, name="break_minutes"),
        }
    else:
        raise ValueError("Unknown preset")
    return chosen


# ------------------------------------------------------------------ the timer

def _validate_timer_state(state) -> dict:
    if not isinstance(state, dict):
        raise ValueError("Timer state is malformed")
    if state.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Timer state has an unsupported schema version")
    spans = state.get("spans")
    if not isinstance(spans, list):
        raise ValueError("Timer state is malformed")
    for span in spans:
        if (not isinstance(span, dict)
                or span.get("phase") not in ("focus", "break")
                or parse_iso(span.get("start")) is None
                or (span.get("end") is not None and parse_iso(span.get("end")) is None)):
            raise ValueError("Timer state contains an invalid span")
    if state.get("status") not in ("running", "paused"):
        raise ValueError("Timer state has an invalid status")
    if state.get("phase") not in ("focus", "break"):
        raise ValueError("Timer state has an invalid phase")
    return state


def read_timer() -> dict | None:
    return _read_json(timer_path(), MAX_TIMER_BYTES)


def _write_timer(state: dict) -> None:
    _atomic_write(timer_path(), state)


def _clear_timer() -> None:
    path = timer_path()
    if path.is_file():
        bak = path.with_name(f"{path.name}.bak-{int(time.time())}")
        try:
            bak.write_bytes(path.read_bytes())
        except OSError:
            pass
        path.unlink()


def _open_span(state: dict):
    for span in reversed(state.get("spans", [])):
        if span.get("end") is None:
            return span
    return None


def _close_open_span(state: dict, at: str) -> None:
    span = _open_span(state)
    if span is not None:
        span["end"] = at


#: Longest single phase a person is allowed to configure. A span longer than this
#: cannot be any supported sitting; it is the fingerprint of a timer left running
#: across a machine sleep or a closed window, so it is never counted as study time.
MAX_SPAN_SECONDS = {"focus": MAX_FOCUS_MINUTES * 60, "break": MAX_BREAK_MINUTES * 60}


def _span_limit(phase) -> float:
    return MAX_SPAN_SECONDS.get(phase, MAX_SPAN_SECONDS["focus"])


def _is_credible_span(measured, phase) -> bool:
    """A single span within the supported maximum is credible; anything longer is not."""
    return measured is not None and 0 <= measured <= _span_limit(phase)


def _spans_seconds(spans, phase=None) -> float:
    total = 0.0
    for span in spans:
        if phase is not None and span.get("phase") != phase:
            continue
        if span.get("end") is None:
            continue
        measured = _seconds_between(span.get("start"), span.get("end"))
        if _is_credible_span(measured, span.get("phase")):
            total += measured
    return total


def unverified_seconds(state, *, now=None) -> float:
    """Seconds left out of the counted totals because a span outran the supported maximum.

    A focus/break span longer than the largest phase a person may configure is not a
    sitting -- it is a timer that kept running through a sleep or a closed window. It
    contributes zero counted time and is reported here, so the timer view and the ledger
    stay honest about what was excluded instead of silently inflating counted study.
    """
    spans = state.get("spans", []) if isinstance(state, dict) else list(state)
    running = isinstance(state, dict) and state.get("status") == "running"
    total = 0.0
    for span in spans:
        if span.get("end") is None:
            if not running:
                continue
            measured = _seconds_between(span.get("start"), now or now_utc())
        else:
            measured = _seconds_between(span.get("start"), span.get("end"))
        if measured is not None and measured > _span_limit(span.get("phase")):
            total += measured
    return round(total, 1)


def counted_focus_seconds(state: dict, *, now=None) -> float:
    """Counted focus seconds: closed focus spans plus the live open focus span."""
    spans = state.get("spans", [])
    total = _spans_seconds(spans, phase="focus")
    open_span = _open_span(state)
    if (open_span is not None and state.get("status") == "running"
            and open_span.get("phase") == "focus"):
        live = _seconds_between(open_span.get("start"), now or now_utc())
        if _is_credible_span(live, open_span.get("phase")):
            total += live
    return round(total, 1)


def counted_break_seconds(state: dict, *, now=None) -> float:
    spans = state.get("spans", [])
    total = _spans_seconds(spans, phase="break")
    open_span = _open_span(state)
    if (open_span is not None and state.get("status") == "running"
            and open_span.get("phase") == "break"):
        live = _seconds_between(open_span.get("start"), now or now_utc())
        if _is_credible_span(live, open_span.get("phase")):
            total += live
    return round(total, 1)


def timer_view(state: dict, *, now=None) -> dict:
    """The honest read of the persisted timer, recomputed from its anchors.

    Everything is derived from stored instants, so a reload or a restarted
    gateway reads the same timer rather than losing it; nothing is kept in
    memory between calls.
    """
    _validate_timer_state(state)
    reference = now or now_utc()
    open_span = _open_span(state)
    phase_elapsed = None
    if open_span is not None:
        phase_elapsed = _seconds_between(open_span.get("start"), reference)
    preset = state.get("preset") or {}
    phase_target = None
    if isinstance(preset.get("focus_minutes"), (int, float)) and state.get("phase") == "focus":
        phase_target = preset["focus_minutes"] * 60
    if isinstance(preset.get("break_minutes"), (int, float)) and state.get("phase") == "break":
        phase_target = preset["break_minutes"] * 60
    return {
        "timer_id": state.get("timer_id"),
        "course_id": state.get("course_id"),
        "topic_id": state.get("topic_id"),
        "goal": state.get("goal"),
        "preset": preset,
        "phase": state.get("phase"),
        "status": state.get("status"),
        "phase_started_at": open_span.get("start") if open_span else None,
        "phase_elapsed_seconds": None if phase_elapsed is None else round(phase_elapsed, 1),
        "phase_target_seconds": phase_target,
        "phase_complete": bool(phase_target is not None and phase_elapsed is not None
                               and phase_elapsed >= phase_target),
        "counted_focus_seconds": counted_focus_seconds(state, now=reference),
        "counted_break_seconds": counted_break_seconds(state, now=reference),
        "unverified_seconds": unverified_seconds(state, now=reference),
        "started_at": state.get("started_at"),
        "paused_at": state.get("paused_at"),
        "spans": state.get("spans", []),
        "pause_count": int(state.get("pause_count") or 0),
        "server_now": reference,
    }


def start_timer(*, course_id: str, topic_id=None, goal=None, payload: dict,
                op_id=None, topic_exists=None) -> dict:
    """Start the one global study timer. Refuses while another one exists."""
    course_id = _course_id(course_id)
    topic = _topic_id(topic_id)
    goal = _bounded_text(goal, cap=_GOAL_MAX, name="goal")
    preset = resolve_preset(payload)
    if topic is not None and topic_exists is not None and not topic_exists(topic):
        raise ValueError("Unknown topic for this course")

    def action():
        existing = read_timer()
        if existing is not None:
            view = timer_view(existing)
            raise ActiveTimerError(view)
        started = now_utc()
        state = {
            "schema_version": SCHEMA_VERSION,
            "timer_id": "tmr_" + uuid.uuid4().hex[:16],
            "course_id": course_id,
            "topic_id": topic,
            "goal": goal,
            "preset": preset,
            "phase": "focus",
            "status": "running",
            "started_at": started,
            "paused_at": None,
            "pause_count": 0,
            "spans": [{"phase": "focus", "start": started, "end": None}],
        }
        _write_timer(state)
        return {"status": "started", "timer": timer_view(state)}

    return _run_op(op_id, action, 'start')


class ActiveTimerError(RuntimeError):
    """A start was refused because a timer is already accruing."""

    def __init__(self, view: dict):
        super().__init__("A study timer is already active")
        self.view = view


def _require_timer():
    state = read_timer()
    if state is None:
        raise NoActiveTimerError()
    _validate_timer_state(state)
    return state


class NoActiveTimerError(RuntimeError):
    def __init__(self):
        super().__init__("No study timer is active")


def _mutate(op_id, fn, name: str = '') -> dict:
    return _run_op(op_id, fn, name)


def pause_timer(*, op_id=None) -> dict:
    def action():
        state = _require_timer()
        if state["status"] == "paused":
            return {"status": "paused", "timer": timer_view(state), "unchanged": True}
        state["status"] = "paused"
        state["paused_at"] = now_utc()
        state["pause_count"] = int(state.get("pause_count") or 0) + 1
        _close_open_span(state, state["paused_at"])
        _write_timer(state)
        return {"status": "paused", "timer": timer_view(state)}
    return _mutate(op_id, action, 'pause')


def resume_timer(*, op_id=None) -> dict:
    def action():
        state = _require_timer()
        if state["status"] == "running":
            return {"status": "running", "timer": timer_view(state), "unchanged": True}
        state["status"] = "running"
        state["paused_at"] = None
        state["spans"].append({"phase": state["phase"], "start": now_utc(), "end": None})
        _write_timer(state)
        return {"status": "resumed", "timer": timer_view(state)}
    return _mutate(op_id, action, 'resume')


def switch_phase(*, target: str, op_id=None) -> dict:
    if target not in ("focus", "break"):
        raise ValueError("Unknown phase")

    def action():
        state = _require_timer()
        at = now_utc()
        if state["phase"] == target and state["status"] == "running":
            return {"status": "unchanged", "timer": timer_view(state), "unchanged": True}
        _close_open_span(state, at)
        state["phase"] = target
        state["status"] = "running"
        state["paused_at"] = None
        state["spans"].append({"phase": target, "start": at, "end": None})
        _write_timer(state)
        return {"status": "phase", "timer": timer_view(state)}
    return _mutate(op_id, action, 'phase')


def _ledger_entry(state: dict, *, kind: str, ended_at: str, note=None) -> dict:
    # The open span is closed before this is called, so the closed-span sums are
    # the whole truth. A completed session counts its focus seconds; a cancelled
    # one counts nothing and records what was discarded instead.
    focused = _spans_seconds(state.get("spans", []), phase="focus")
    breaked = _spans_seconds(state.get("spans", []), phase="break")
    counted = round(float(focused), 1) if kind == "session" else 0.0
    return {
        "schema": LEDGER_ENTRY_SCHEMA,
        "kind": kind,
        "timer_id": state.get("timer_id"),
        "course_id": state.get("course_id"),
        "topic_id": state.get("topic_id"),
        "goal": state.get("goal"),
        "started_at": state.get("started_at"),
        "ended_at": ended_at,
        "spans": state.get("spans", []),
        "counted_seconds": counted,
        "discarded_seconds": round(float(focused), 1) if kind != "session" else 0.0,
        "break_seconds": round(float(breaked), 1),
        "unverified_seconds": unverified_seconds(state),
        "pomodoro": {
            "preset_id": (state.get("preset") or {}).get("id"),
            "focus_minutes": (state.get("preset") or {}).get("focus_minutes"),
            "break_minutes": (state.get("preset") or {}).get("break_minutes"),
        },
        "note": note,
        "provenance": {
            "app": "learning-hub",
            "app_version": APP_VERSION,
            "method": METHOD,
            "recorded_at": now_utc(),
            "ledger_schema": LEDGER_ENTRY_SCHEMA,
        },
    }


def _append_entry(entry: dict) -> dict:
    entry = {**entry, "seq": _next_seq(), "recorded_at": now_utc()}
    _append_jsonl(ledger_path(), entry)
    return entry


def _next_seq() -> int:
    if not ledger_path().is_file():
        return 1
    # Read the tail without loading the whole file: scan back from the end.
    try:
        with open(ledger_path(), "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            block = min(size, 65536)
            handle.seek(size - block)
            tail = handle.read().decode("utf-8", "replace")
        last = ""
        for line in tail.splitlines():
            if line.strip():
                last = line
        if last:
            parsed = json.loads(last)
            if isinstance(parsed, dict) and isinstance(parsed.get("seq"), int):
                return parsed["seq"] + 1
    except (OSError, ValueError):
        pass
    rows = _read_jsonl(ledger_path())
    highest = 0
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("seq"), int):
            highest = max(highest, row["seq"])
    return highest + 1


def stop_timer(*, op_id=None, note=None) -> dict:
    note = _bounded_text(note, cap=_NOTE_MAX, name="note")

    def action():
        state = _require_timer()
        ended_at = now_utc()
        _close_open_span(state, ended_at)
        entry = _append_entry(_ledger_entry(state, kind="session", ended_at=ended_at, note=note))
        _clear_timer()
        return {"status": "stopped", "entry": public_entry(entry),
                "counted_focus_seconds": entry["counted_seconds"]}
    return _mutate(op_id, action, 'stop')


def cancel_timer(*, op_id=None, reason=None) -> dict:
    reason = _bounded_text(reason, cap=_REASON_MAX, name="reason")

    def action():
        state = _require_timer()
        ended_at = now_utc()
        _close_open_span(state, ended_at)
        entry = _append_entry(_ledger_entry(state, kind="cancelled", ended_at=ended_at, note=reason))
        _clear_timer()
        return {"status": "cancelled", "entry": public_entry(entry)}
    return _mutate(op_id, action, 'cancel')


#: Provenance method of a ledger entry written for a handed-in mock exam (R17 K12 G4).
EXAM_METHOD = "mock_exam"


def record_exam(*, course_id: str, exam_id: str, started_at: str, ended_at: str, topic_id=None) -> dict:
    """A handed-in mock exam (R17 K12 G4) counts as study: one completed entry, ``reason: "exam"``.

    The time is the exam's own wall-clock span on the server (start to hand-in, never past its deadline),
    capped like one focus span. While the explicit timer is running it already counts this wall-clock time,
    so nothing is added then (no minute is counted twice)."""
    course = _course_id(course_id)
    if not isinstance(exam_id, str) or not _ID_RE.match(exam_id):
        raise ValueError("Invalid exam id")
    seconds = _seconds_between(started_at, ended_at)
    if seconds is None:
        raise ValueError("An exam needs a start before its end")
    with _MUTATION_LOCK:
        if read_timer() is not None:
            return {"counted": False, "seconds": 0.0,
                    "why": "The study timer was running, so it already counts this time."}
        counted = round(min(float(seconds), MAX_SPAN_SECONDS["focus"]), 1)
        entry = _append_entry({
            "schema": LEDGER_ENTRY_SCHEMA, "kind": "session", "reason": "exam", "timer_id": exam_id,
            "course_id": course, "topic_id": _topic_id(topic_id), "goal": "Mock exam",
            "started_at": started_at, "ended_at": ended_at,
            "spans": [{"phase": "focus", "start": started_at, "end": ended_at}],
            "counted_seconds": counted, "discarded_seconds": 0.0, "break_seconds": 0.0, "unverified_seconds": 0.0,
            "pomodoro": {"preset_id": None, "focus_minutes": None, "break_minutes": None},
            "note": "Mock exam",
            "provenance": {"app": "learning-hub", "app_version": APP_VERSION, "method": EXAM_METHOD,
                           "recorded_at": now_utc(), "ledger_schema": LEDGER_ENTRY_SCHEMA},
        })
        return {"counted": True, "seconds": counted, "entry": public_entry(entry)}


# ---------------------------------------------------------- ledger reads

def public_entry(entry: dict) -> dict:
    """The compact, UI-facing shape of a ledger entry."""
    counted = entry.get("counted_seconds")
    return {
        "seq": entry.get("seq"),
        "kind": entry.get("kind"),
        "course_id": entry.get("course_id"),
        "topic_id": entry.get("topic_id"),
        "goal": entry.get("goal"),
        "started_at": entry.get("started_at"),
        "ended_at": entry.get("ended_at"),
        "counted_seconds": counted,
        "counted_minutes": None if counted is None else round(counted / 60.0, 1),
        "break_seconds": entry.get("break_seconds"),
        "discarded_seconds": entry.get("discarded_seconds"),
        "unverified_seconds": entry.get("unverified_seconds", 0.0),
        "pomodoro": entry.get("pomodoro"),
        "note": entry.get("note"),
        "recorded_at": entry.get("recorded_at"),
    }


def read_entries(*, course_id=None) -> list:
    rows = _read_jsonl(ledger_path())
    out = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Ledger contains a malformed record")
        if row.get("schema") != LEDGER_ENTRY_SCHEMA:
            raise ValueError("Ledger contains an unsupported record schema")
        if course_id is not None and row.get("course_id") != course_id:
            continue
        out.append(row)
    return out


# ------------------------------------------------------- aggregates & metrics

def _local_midnight(epoch: float) -> float:
    """Epoch of local midnight for the day containing ``epoch``."""
    lt = time.localtime(epoch)
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))


def _local_week_start(epoch: float) -> float:
    midnight = _local_midnight(epoch)
    weekday = time.localtime(midnight).tm_wday  # Monday = 0
    return midnight - weekday * 86400


def _entry_epoch(entry: dict):
    return parse_iso(entry.get("ended_at")) or parse_iso(entry.get("started_at"))


def _local_date(epoch: float) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(epoch))


def _study_day_facts(completed, reference: float) -> dict:
    """Unique local study days and an honest current streak.

    The streak continues through yesterday when today has no completed session,
    so a person who studied last night has not "lost" the streak before the day
    is over. Two missed calendar days end it. No chat, page view or open timer
    contributes a study day.
    """
    dates = sorted({_local_date(at) for at in (_entry_epoch(e) for e in completed)
                    if at is not None and at <= reference})
    days = set(dates)
    today = time.localtime(reference)
    cursor = time.mktime((today.tm_year, today.tm_mon, today.tm_mday, 12, 0, 0, 0, 0, -1))
    if _local_date(cursor) not in days:
        cursor -= 86400
    streak = 0
    while _local_date(cursor) in days:
        streak += 1
        cursor -= 86400
    return {
        "days": days,
        "current_streak_days": streak,
        "study_today": _local_date(reference) in days,
        "last_study_date": dates[-1] if dates else None,
    }


def totals(entries, *, now=None) -> dict:
    """today / week / 30d / 365d / all-time counted minutes over completed sessions.

    Boundaries are LOCAL midnight/day-of-week for the machine's timezone, so a
    session that ends after local midnight lands in the new day -- the testable
    boundary rule the UI claims. ``month`` is a rolling 30-day window and
    ``year`` is a rolling 365-day window, matching the labels shown to the user.
    """
    reference = time.time() if now is None else parse_iso(now) or time.time()
    day0 = _local_midnight(reference)
    week0 = _local_week_start(reference)
    month0 = day0 - 29 * 86400
    year0 = day0 - 364 * 86400
    acc = {"today": 0.0, "week": 0.0, "month": 0.0, "year": 0.0, "all_time": 0.0}
    sessions = 0
    focus_sessions = []
    for entry in entries:
        if entry.get("kind") != "session":
            continue
        at = _entry_epoch(entry)
        seconds = entry.get("counted_seconds") or 0
        if at is None:
            continue
        sessions += 1
        focus_sessions.append(entry)
        acc["all_time"] += seconds
        if at >= year0:
            acc["year"] += seconds
        if at >= month0:
            acc["month"] += seconds
        if at >= week0:
            acc["week"] += seconds
        if at >= day0:
            acc["today"] += seconds
    counted = [e.get("counted_seconds") or 0 for e in focus_sessions]
    day_facts = _study_day_facts(focus_sessions, reference)
    def study_days_since(start):
        return len({_local_date(at) for at in (_entry_epoch(e) for e in focus_sessions)
                    if at is not None and start <= at <= reference})
    periods = {
        "day": {"minutes": round(acc["today"] / 60.0, 1), "study_days": study_days_since(day0),
                "start_local": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(day0))},
        "week": {"minutes": round(acc["week"] / 60.0, 1), "study_days": study_days_since(week0),
                 "start_local": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(week0))},
        "month": {"minutes": round(acc["month"] / 60.0, 1), "study_days": study_days_since(month0),
                  "start_local": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(month0))},
        "year": {"minutes": round(acc["year"] / 60.0, 1), "study_days": study_days_since(year0),
                 "start_local": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(year0))},
    }
    return {
        "today_minutes": round(acc["today"] / 60.0, 1),
        "week_minutes": round(acc["week"] / 60.0, 1),
        "month_minutes": round(acc["month"] / 60.0, 1),
        "year_minutes": round(acc["year"] / 60.0, 1),
        "all_time_minutes": round(acc["all_time"] / 60.0, 1),
        "completed_sessions": sessions,
        "average_focus_minutes": round(sum(counted) / len(counted) / 60.0, 1) if counted else None,
        "study_days": {k: v["study_days"] for k, v in periods.items()},
        "current_streak_days": day_facts["current_streak_days"],
        "study_today": day_facts["study_today"],
        "last_study_date": day_facts["last_study_date"],
        "periods": periods,
        "week_start_local": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(week0)),
        "day_start_local": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(day0)),
        "timezone": time.strftime("%Z"),
    }


def course_metrics(entries, course_id: str, *, now=None) -> dict:
    reference = time.time() if now is None else parse_iso(now) or time.time()
    week0 = _local_week_start(reference)
    mine = [e for e in entries if e.get("course_id") == course_id]
    completed = [e for e in mine if e.get("kind") == "session"]
    this_week = 0.0
    all_time = 0.0
    for entry in completed:
        at = _entry_epoch(entry)
        seconds = entry.get("counted_seconds") or 0
        all_time += seconds
        if at is not None and at >= week0:
            this_week += seconds
    last = None
    for entry in completed:
        at = _entry_epoch(entry)
        if at is not None and (last is None or at > last):
            last = at
    topics = {}
    for topic_id in {e.get("topic_id") for e in completed if e.get("topic_id")}:
        rows = [e for e in completed if e.get("topic_id") == topic_id]
        seconds = sum(e.get("counted_seconds") or 0 for e in rows)
        ats = [t for t in (_entry_epoch(e) for e in rows) if t is not None]
        topics[topic_id] = {
            "all_time_minutes": round(seconds / 60.0, 1),
            "completed_sessions": len(rows),
            "last_studied_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(max(ats))) if ats else None,
        }
    cancelled = [e for e in mine if e.get("kind") == "cancelled"]
    return {
        "course_id": course_id,
        "all_time_minutes": round(all_time / 60.0, 1),
        "this_week_minutes": round(this_week / 60.0, 1),
        "completed_focus_sessions": len(completed),
        "average_focus_minutes": (
            round(sum(e.get("counted_seconds") or 0 for e in completed) / len(completed) / 60.0, 1)
            if completed else None),
        "last_studied_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(last)) if last else None,
        "cancelled_sessions": len(cancelled),
        "topics": topics,
    }


def recent_sessions(entries, *, limit=8) -> list:
    completed = [e for e in entries if e.get("kind") in ("session", "cancelled")]
    completed.sort(key=lambda e: _entry_epoch(e) or 0, reverse=True)
    return [public_entry(e) for e in completed[:limit]]


def per_course_breakdown(entries, courses) -> list:
    rows = []
    for cid in courses:
        mine = [e for e in entries if e.get("course_id") == cid and e.get("kind") == "session"]
        seconds = sum(e.get("counted_seconds") or 0 for e in mine)
        ats = [t for t in (_entry_epoch(e) for e in mine) if t is not None]
        rows.append({
            "course_id": cid,
            "all_time_minutes": round(seconds / 60.0, 1),
            "completed_focus_sessions": len(mine),
            "last_studied_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(max(ats))) if ats else None,
        })
    rows.sort(key=lambda r: r["all_time_minutes"], reverse=True)
    return rows


# ------------------------------------------------------------- prefs & goals

DEFAULT_PREFS = {
    "schema_version": SCHEMA_VERSION,
    "daily_goal_minutes": None,
    "weekly_goal_minutes": None,
    "monthly_goal_minutes": None,
    "plan_minutes_per_topic": None,
    "preset_id": "focus25",
    "custom_focus_minutes": None,
    "custom_break_minutes": None,
    "reminder": {
        "enabled": False,
        "time_of_day": None,
        "days": [],
        "note": "Preference data only. Nothing is scheduled until the person "
                "explicitly hands this off to KiroCrew themselves.",
    },
    "updated_at": None,
}


def read_prefs() -> dict:
    stored = _read_json(prefs_path(), MAX_PREFS_BYTES)
    prefs = dict(DEFAULT_PREFS)
    if isinstance(stored, dict):
        prefs.update(stored)
        reminder = dict(DEFAULT_PREFS["reminder"])
        if isinstance(stored.get("reminder"), dict):
            reminder.update(stored["reminder"])
        prefs["reminder"] = reminder
    return prefs


def write_prefs(*, payload: dict, op_id=None) -> dict:
    def action():
        prefs = read_prefs()
        if "daily_goal_minutes" in payload:
            value = payload["daily_goal_minutes"]
            if value is None:
                prefs["daily_goal_minutes"] = None
            else:
                prefs["daily_goal_minutes"] = _minutes(value, lo=5, hi=1440,
                                                       name="daily_goal_minutes")
        if "weekly_goal_minutes" in payload:
            value = payload["weekly_goal_minutes"]
            if value is None:
                prefs["weekly_goal_minutes"] = None
            else:
                prefs["weekly_goal_minutes"] = _minutes(value, lo=30, hi=10080,
                                                        name="weekly_goal_minutes")
        if "monthly_goal_minutes" in payload:
            # The 30-day window is the one the "Last 30 days" figure already
            # reports, so a 30-day target and its progress are one measurement.
            value = payload["monthly_goal_minutes"]
            if value is None:
                prefs["monthly_goal_minutes"] = None
            else:
                prefs["monthly_goal_minutes"] = _minutes(value, lo=30, hi=44640,
                                                         name="monthly_goal_minutes")
        if "plan_minutes_per_topic" in payload:
            # The person's own planning number, used ONLY where the catalogue
            # authors no estimate for a topic. Never presented as the course's
            # own figure.
            value = payload["plan_minutes_per_topic"]
            if value is None:
                prefs["plan_minutes_per_topic"] = None
            else:
                prefs["plan_minutes_per_topic"] = _minutes(value, lo=5, hi=600,
                                                           name="plan_minutes_per_topic")
        for key in ("preset_id", "custom_focus_minutes", "custom_break_minutes"):
            if key in payload:
                prefs[key] = payload[key]
        if "preset_id" in payload and payload["preset_id"] not in (*PRESETS.keys(), "custom", None):
            raise ValueError("Unknown preset")
        if "custom_focus_minutes" in payload and payload["custom_focus_minutes"] is not None:
            prefs["custom_focus_minutes"] = _minutes(payload["custom_focus_minutes"],
                                                     lo=MIN_FOCUS_MINUTES, hi=MAX_FOCUS_MINUTES,
                                                     name="custom_focus_minutes")
        if "custom_break_minutes" in payload and payload["custom_break_minutes"] is not None:
            prefs["custom_break_minutes"] = _minutes(payload["custom_break_minutes"],
                                                     lo=MIN_BREAK_MINUTES, hi=MAX_BREAK_MINUTES,
                                                     name="custom_break_minutes")
        if "reminder" in payload:
            reminder = payload["reminder"]
            if not isinstance(reminder, dict):
                raise ValueError("Invalid reminder preference")
            current = dict(prefs["reminder"])
            if "enabled" in reminder:
                if not isinstance(reminder["enabled"], bool):
                    raise ValueError("Invalid reminder.enabled")
                current["enabled"] = reminder["enabled"]
            if "time_of_day" in reminder:
                value = reminder["time_of_day"]
                if value is None:
                    current["time_of_day"] = None
                elif isinstance(value, str) and re.match(r"^([01]\d|2[0-3]):[0-5]\d$", value):
                    current["time_of_day"] = value
                else:
                    raise ValueError("time_of_day must be HH:MM")
            if "days" in reminder:
                days = reminder["days"]
                if not isinstance(days, list) or any(
                        not isinstance(d, str) or d not in
                        ("mon", "tue", "wed", "thu", "fri", "sat", "sun") for d in days):
                    raise ValueError("days must be a list of mon..sun")
                current["days"] = sorted(set(days))
            prefs["reminder"] = current
        prefs["updated_at"] = now_utc()
        _atomic_write(prefs_path(), prefs)
        return {"status": "saved", "prefs": prefs}
    return _run_op(op_id, action, 'prefs')


def reminder_handoff(*, courses) -> dict:
    """A cron DEFINITION for the person to hand to KiroCrew themselves.

    The app never creates or activates a cron. This returns the payload an
    explicit opt-in would run, plus the honest statement of what it would and
    would not do, so the handoff is a copyable fact rather than an action.
    """
    prefs = read_prefs()
    reminder = prefs.get("reminder") or {}
    days = reminder.get("days") or []
    at = reminder.get("time_of_day") or "19:00"
    prompt = (
        "Learning reminder check. Read the study ledger summary for my Learning app "
        "(GET /apps/learning-hub/api/study/summary) and tell me: today's counted study time, "
        "today against my daily goal, this week against my weekly goal, the last session per "
        "course, and any due/overdue "
        "review. If I have studied nothing today and my plan says today is a study day, ask me "
        "once whether I want to start a timer. Do not create or change anything else."
    )
    return {
        "created": False,
        "statement": "Nothing has been scheduled. This is the exact definition you can hand "
                     "to KiroCrew if you want the reminder; the app will not create it.",
        "cron_definition": {
            "name": "Learning study reminder",
            "schedule": {"kind": "weekly", "days": days or ["mon", "wed", "fri"], "at": at},
            "agent": "learning-hub-conductor",
            "prompt": prompt,
        },
        "prefs": {"reminder": reminder, "daily_goal_minutes": prefs.get("daily_goal_minutes"),
                  "weekly_goal_minutes": prefs.get("weekly_goal_minutes")},
        "context": {
            "courses": list(courses),
            "ledger_entries": len(_read_jsonl(ledger_path(), cap=MAX_LEDGER_BYTES)),
            "ledger_path": str(ledger_path()),
        },
    }


# ------------------------------------------------------------------ migration

MIGRATION_POLICY = "unverified_legacy_sessions/abandoned-v1"


def migrate_legacy(sessions_by_course: dict, *, force: bool = False) -> dict:
    """Classify pre-timer open sessions once; they contribute zero duration.

    The protocol records are local reading material here, never edited. What is
    written is the app's own classification: every session with a ``started_at``
    and no ``ended_at`` that existed before this app had an explicit timer is
    ``unverified/abandoned`` -- it can no longer be read as live study by any
    surface, because the app now only asks the timer store.
    """
    with _MUTATION_LOCK:
        existing = _read_json(migration_path(), 262144)
        if isinstance(existing, dict) and not force:
            if existing.get("policy") == MIGRATION_POLICY:
                return existing
        classified = []
        for course_id, sessions in sorted(sessions_by_course.items()):
            for session in sessions if isinstance(sessions, list) else []:
                if not isinstance(session, dict):
                    continue
                if not session.get("started_at") or session.get("ended_at"):
                    continue
                classified.append({
                    "course_id": course_id,
                    "session_id": session.get("id"),
                    "started_at": session.get("started_at"),
                    "classification": "unverified/abandoned",
                    "counted_seconds": 0,
                    "reason": "started before the explicit study timer existed and was never "
                              "ended; an open chat is not study and no duration can be verified",
                })
        record = {
            "schema_version": SCHEMA_VERSION,
            "policy": MIGRATION_POLICY,
            "applied_at": now_utc(),
            "sessions": classified,
            "count": len(classified),
        }
        _atomic_write(migration_path(), record)
        return record


def read_migration():
    """The recorded migration record, or None when none has been applied."""
    record = _read_json(migration_path(), 262144)
    return record if isinstance(record, dict) else None


def legacy_classification() -> dict:
    """The recorded classification, by course, for the read surfaces."""
    record = _read_json(migration_path(), 262144)
    if not isinstance(record, dict) or record.get("policy") != MIGRATION_POLICY:
        return {}
    by_course: dict = {}
    for row in record.get("sessions", []) or []:
        if isinstance(row, dict) and row.get("course_id"):
            by_course.setdefault(row["course_id"], []).append(row)
    return by_course


# ------------------------------------------------------------------- signals

def _recorded_reasons() -> dict:
    counts: dict = {}
    # Read the newest window: this log has no rotation, and a fixed read cap
    # that eventually trips would turn every study summary into a 400 forever.
    for row in _read_jsonl_tail(reflections_path(), cap=MAX_REFLECTION_READ_BYTES):
        if isinstance(row, dict) and row.get("reason"):
            key = f"{row.get('signal_id') or 'general'}:{row['reason']}"
            counts[key] = counts.get(key, 0) + 1
    return counts


def write_reflection(*, payload: dict, op_id=None) -> dict:
    def action():
        course_id = _course_id(payload.get("course_id"))
        signal_id = payload.get("signal_id")
        if signal_id is not None and (not isinstance(signal_id, str) or len(signal_id) > 80):
            raise ValueError("Invalid signal id")
        reason = payload.get("reason")
        if reason is not None and reason not in _REASONS:
            raise ValueError("Unknown reason")
        note = _bounded_text(payload.get("note"), cap=_NOTE_MAX, name="note")
        record = {
            "at": now_utc(),
            "course_id": course_id,
            "topic_id": _topic_id(payload.get("topic_id")),
            "signal_id": signal_id,
            "reason": reason,
            "note": note,
        }
        _append_jsonl(reflections_path(), record)
        return {"status": "recorded", "reflection": record}
    return _run_op(op_id, action, 'reflection')


def signals(entries, *, courses, catalog_by_course, prefs, reviews_by_course, now=None) -> list:
    """Observable patterns, phrased as counts/gaps -- never a diagnosis.

    Each signal carries the evidence that produced it and is explicitly
    open-ended: the person can record a reason, and only those recorded reasons
    are ever aggregated.
    """
    reference = time.time() if now is None else parse_iso(now) or time.time()
    out = []
    completed = [e for e in entries if e.get("kind") == "session"]
    cancelled = [e for e in entries if e.get("kind") == "cancelled"]
    week0 = _local_week_start(reference)
    reasons = _recorded_reasons()
    last_at = None
    for entry in completed:
        at = _entry_epoch(entry)
        if at is not None and (last_at is None or at > last_at):
            last_at = at
    days_since = None if last_at is None else int((reference - last_at) // 86400)
    if last_at is not None and days_since is not None and days_since >= GAP_WINDOW_DAYS:
        out.append({
            "id": "gap-since-last",
            "kind": "gap",
            "observation": f"No completed study session recorded for {days_since} days "
                           f"(last {time.strftime('%a %d %b %H:%M', time.localtime(last_at))}).",
            "evidence": {"days_since_last": days_since, "last_studied_at":
                         time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(last_at))},
            "reflection_prompt": "Anything that got in the way? (optional, only for you)",
        })
    recent_cancelled = [e for e in cancelled if (_entry_epoch(e) or 0) >= reference - CANCELLATION_WINDOW_DAYS * 86400]
    # A mock exam is as long as its time limit, not a session cut short (R17 K12 G4).
    short = [e for e in completed if (e.get("counted_seconds") or 0) < SHORT_SESSION_MINUTES * 60
             and e.get("reason") != "exam"
             and (_entry_epoch(e) or 0) >= reference - CANCELLATION_WINDOW_DAYS * 86400]
    if len(recent_cancelled) + len(short) >= CANCELLATION_SIGNAL_THRESHOLD:
        out.append({
            "id": "repeated-short-cancelled",
            "kind": "friction",
            "observation": f"{len(recent_cancelled)} cancelled and {len(short)} very short "
                           f"(<{SHORT_SESSION_MINUTES} min) timer session(s) in the last "
                           f"{CANCELLATION_WINDOW_DAYS} days.",
            "evidence": {"cancelled": len(recent_cancelled), "short": len(short)},
            "reflection_prompt": "What tends to interrupt a session? Recorded answers are yours to keep.",
        })
    goal = prefs.get("weekly_goal_minutes")
    if goal:
        week_seconds = sum(e.get("counted_seconds") or 0 for e in completed
                           if (_entry_epoch(e) or 0) >= week0)
        if week_seconds < goal * 60 * 0.5:
            out.append({
                "id": "weekly-goal-behind",
                "kind": "plan",
                "observation": f"This week records {round(week_seconds / 60)} of {goal} planned "
                               f"minutes so far.",
                "evidence": {"week_minutes": round(week_seconds / 60.0, 1), "goal_minutes": goal},
                "reflection_prompt": None,
            })
    reminder = prefs.get("reminder") or {}
    days = reminder.get("days") or []
    if reminder.get("enabled") and days and reminder.get("time_of_day"):
        # Planned slots in the window that have no session on that day.
        missed = 0
        planned = 0
        by_day = {}
        for entry in completed:
            at = _entry_epoch(entry)
            if at is not None:
                lt = time.localtime(at)
                by_day[time.strftime("%Y-%m-%d", lt)] = by_day.get(time.strftime("%Y-%m-%d", lt), 0) + 1
        for offset in range(MISSED_WINDOW_DAYS):
            day_epoch = _local_midnight(reference) - offset * 86400
            lt = time.localtime(day_epoch)
            name = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[lt.tm_wday]
            if name in days:
                planned += 1
                if not by_day.get(time.strftime("%Y-%m-%d", lt)):
                    missed += 1
        if planned and missed:
            out.append({
                "id": "missed-planned-slots",
                "kind": "plan",
                "observation": f"{missed} of {planned} planned study day(s) in the last "
                               f"{MISSED_WINDOW_DAYS} days have no recorded session.",
                "evidence": {"missed": missed, "planned": planned, "days": days,
                             "time_of_day": reminder.get("time_of_day")},
                "reflection_prompt": "A reason you can name helps the plan, not a judgement.",
            })
    for course_id in courses:
        pending = reviews_by_course.get(course_id) or []
        overdue = [r for r in pending if isinstance(r, dict) and isinstance(r.get("due_at"), str)
                   and (parse_iso(r["due_at"]) or 0) <= reference]
        if overdue:
            out.append({
                "id": f"overdue-review-{course_id}",
                "kind": "review",
                "observation": f"{len(overdue)} review(s) due or overdue in {course_id}.",
                "evidence": {"course_id": course_id, "overdue": len(overdue)},
                "reflection_prompt": None,
            })
    # Topic avoidance: a topic with recorded study is compared with in-progress
    # topics that have none -- stated as counts, never as a motive.
    per_course_topics = {}
    for entry in completed:
        cid, tid = entry.get("course_id"), entry.get("topic_id")
        if cid and tid:
            per_course_topics.setdefault(cid, set()).add(tid)
    for course_id in courses:
        catalog = catalog_by_course.get(course_id) or []
        untouched = []
        for topic in catalog:
            if not isinstance(topic, dict) or not topic.get("id"):
                continue
            studied = course_id in per_course_topics and topic["id"] in per_course_topics[course_id]
            if not studied:
                untouched.append(topic["id"])
        studied_count = len(per_course_topics.get(course_id) or ())
        if studied_count and untouched:
            out.append({
                "id": f"topic-avoidance-{course_id}",
                "kind": "pattern",
                "observation": f"{course_id}: {studied_count} topic(s) have recorded study; "
                               f"{len(untouched)} do not.",
                "evidence": {"course_id": course_id, "studied_topics": studied_count,
                             "untouched_count": len(untouched),
                             "untouched_sample": untouched[:5]},
                "reflection_prompt": "Is there a topic you are deliberately deferring?",
            })
    for signal in out:
        recorded = reasons.get(f"{signal['id']}:") or {}
        signal["recorded_reasons"] = {k.split(":", 1)[1]: v
                                      for k, v in reasons.items()
                                      if k.split(":", 1)[0] == signal["id"] and k.split(":", 1)[1]}
    return out


def summary(*, courses, catalog_by_course, reviews_by_course, now=None) -> dict:
    """The whole analytics read: totals, goal, recent sessions, breakdown."""
    entries = read_entries()
    prefs = read_prefs()
    goal_day = prefs.get("daily_goal_minutes")
    goal = prefs.get("weekly_goal_minutes")
    goal_month = prefs.get("monthly_goal_minutes")
    aggregate = totals(entries, now=now)
    today = aggregate["today_minutes"]
    week = aggregate["week_minutes"]
    month = aggregate["month_minutes"]
    return {
        "server_now": now_utc(),
        "totals": aggregate,
        "daily_goal": {
            "target_minutes": goal_day,
            "progress_minutes": today,
            "progress_ratio": round(today / goal_day, 3) if goal_day else None,
            "remaining_minutes": round(max(goal_day - today, 0), 1) if goal_day else None,
            "needs_checkin": (today < goal_day) if goal_day else None,
            "window": "today",
        },
        "weekly_goal": {
            "target_minutes": goal,
            "progress_minutes": week,
            "progress_ratio": round(week / goal, 3) if goal else None,
            "remaining_minutes": round(max(goal - week, 0), 1) if goal else None,
        },
        # Same 30-day window the "Last 30 days" figure reports, so a target here
        # and its progress are the same measurement -- never a different span.
        "monthly_goal": {
            "target_minutes": goal_month,
            "progress_minutes": month,
            "progress_ratio": round(month / goal_month, 3) if goal_month else None,
            "remaining_minutes": round(max(goal_month - month, 0), 1) if goal_month else None,
            "window": "last-30-days",
        },
        "recent_sessions": recent_sessions(entries),
        "per_course": per_course_breakdown(entries, courses),
        "prefs": prefs,
        "signals": signals(entries, courses=courses, catalog_by_course=catalog_by_course,
                           prefs=prefs, reviews_by_course=reviews_by_course, now=now),
        "legacy": legacy_classification(),
        "ledger": {"entries": len(entries), "append_only": True, "path_name": "study/ledger.jsonl"},
    }
