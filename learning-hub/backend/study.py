"""Honest study-time and progress signals, derived ONLY from real records.

Two kinds of records exist, and this module keeps them strictly apart:

* **Protocol records** (sessions, checkpoints, attempts, reviews) are the
  course's own log of tutoring activity. They are real instants -- and an open
  session is NOT study time. Earlier versions of this module inferred a live
  "active session" from a session whose ``started_at`` had no ``ended_at``;
  that read every never-closed tutor chat as ongoing study (the installed data
  once claimed a 45-hour session). That inference is gone for good: an open
  session is reported as ``unverified`` and contributes zero duration.
* **The study ledger** (``study_timer.py``) is the only source of counted
  study time. It records explicit, timer-measured focus seconds and nothing
  else.

Rules this module keeps, so every surface stays truthful:

* Counted study time is passed IN (from the ledger); this module never derives
  study time from protocol timestamps.
* ``estimated_total_minutes`` is populated only when the course catalog itself
  supplies per-topic ``estimated_minutes``; otherwise it is ``None`` and the
  field is explicitly ``estimate_source: "none"``. Remaining time is only
  returned when that estimate exists AND some ledger time exists to subtract.
* Every duration is a real elapsed measurement between two recorded instants,
  or ``None`` -- never zero-as-if-known.
"""
from __future__ import annotations
from datetime import datetime, timezone


def _parse(value):
    """Parse an ISO-8601 instant to an aware datetime, or None if unusable."""
    if not isinstance(value, str) or not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _elapsed_minutes(start, end):
    """Whole-minute elapsed time between two recorded instants, or None."""
    a, b = _parse(start), _parse(end)
    if a is None or b is None:
        return None
    delta = (b - a).total_seconds()
    if delta < 0:
        return None
    return round(delta / 60.0, 1)


def _latest(values):
    parsed = [(_parse(v), v) for v in values]
    parsed = [(p, v) for p, v in parsed if p is not None]
    if not parsed:
        return None
    return max(parsed, key=lambda pair: pair[0])[1]


def session_signals(session, *, legacy=None):
    """Time facts for one session, derived only from its recorded instants.

    A closed session reports its measured ``duration_minutes``. An OPEN session
    reports NO duration and NO live elapsed -- it is ``unverified`` (an open
    chat is not study), with the migration's classification when one was
    recorded for it.
    """
    started = session.get("started_at")
    ended = session.get("ended_at")
    open_session = bool(started) and not ended
    duration = _elapsed_minutes(started, ended) if ended else None
    return {
        "id": session.get("id"),
        "started_at": started,
        "ended_at": ended,
        "open": open_session,
        "classification": (legacy or {}).get("classification") if open_session else None,
        "duration_minutes": duration,
    }


def course_study(progress, info, reviews, *, ledger=None, timer=None, legacy=None, now=None):
    """A labelled study summary for one course.

    ``ledger`` is the course's measured study roll-up from the append-only
    study ledger (``study_timer.course_metrics``): counted minutes, completed
    focus sessions, last studied. ``timer`` is the live timer view when the
    active timer belongs to THIS course. ``legacy`` is the recorded migration
    classification for pre-timer open sessions. ``progress``/``info``/
    ``reviews`` supply protocol facts (practice, catalog estimate, reviews).
    """
    if not isinstance(progress, dict):
        progress = {}
    # The protocol store is owner-editable, so every collection below is guarded:
    # ``X or []`` keeps a truthy non-list (an int, for instance) and iterating it
    # raised TypeError, which the route reported as a misleading client 400/503.
    sessions = progress.get("sessions") if isinstance(progress.get("sessions"), list) else []
    legacy_by_id = {}
    for row in (legacy or []):
        if isinstance(row, dict) and row.get("session_id"):
            legacy_by_id[row["session_id"]] = row
    per_session = [
        session_signals(s, legacy=legacy_by_id.get(s.get("id")))
        for s in sessions if isinstance(s, dict)
    ]

    closed = [s for s in per_session if s["duration_minutes"] is not None]
    unverified = [s for s in per_session if s["open"]]

    # Secondary, protocol-only number: sessions that recorded BOTH a start and
    # an end. Kept clearly separate from counted study time.
    recorded_minutes = round(sum(s["duration_minutes"] for s in closed), 1) if closed else None

    first_starts = [s["started_at"] for s in per_session if s["started_at"]]
    first_started_at = None
    if first_starts:
        parsed = [(_parse(v), v) for v in first_starts]
        parsed = [(p, v) for p, v in parsed if p is not None]
        if parsed:
            first_started_at = min(parsed, key=lambda pair: pair[0])[1]

    # Last protocol-recorded ACTIVITY (session start/end, checkpoint, attempt).
    # This is chat activity, labelled as such -- not study time.
    activity = []
    for s in sessions:
        if not isinstance(s, dict):
            continue
        activity += [s.get("started_at"), s.get("ended_at")]
        marks = s.get("checkpoints")
        for c in (marks if isinstance(marks, list) else []):
            if isinstance(c, dict):
                activity.append(c.get("created_at"))
    attempts = progress.get("attempts")
    for a in (attempts if isinstance(attempts, list) else []):
        if isinstance(a, dict):
            activity += [a.get("created_at"), a.get("confirmed_at")]
    last_activity_at = _latest([v for v in activity if v])

    # The protocol store is owner-editable, so a record whose ``topics`` is not a
    # map must degrade like the other malformed fields above instead of reaching
    # ``.values()`` and surfacing as a misleading "record unavailable" (a stray
    # AttributeError the route maps to 503).
    topics = progress.get("topics") if isinstance(progress.get("topics"), dict) else {}
    practised = [v for v in topics.values() if isinstance(v, dict) and v.get("last_practiced_at")]
    last_practiced_at = _latest([v.get("last_practiced_at") for v in practised])

    # Estimated total only from catalog-supplied per-topic minutes; otherwise none.
    catalog_topics = info.get("topics", []) if isinstance(info, dict) else []
    estimates = [t.get("estimated_minutes") for t in catalog_topics
                 if isinstance(t, dict) and isinstance(t.get("estimated_minutes"), (int, float)) and t.get("estimated_minutes") > 0]
    estimated_total = round(sum(estimates), 1) if estimates else None
    estimate_source = "catalog" if estimated_total is not None else "none"

    ledger = ledger if isinstance(ledger, dict) else {}
    all_time = ledger.get("all_time_minutes")
    remaining = None
    if estimated_total is not None and isinstance(all_time, (int, float)):
        remaining = round(max(0.0, estimated_total - all_time), 1)

    # Next scheduled review: soonest pending due_at (real), labelled.
    pending = [r for r in reviews if isinstance(r, dict) and r.get("status") == "pending" and r.get("due_at")]
    next_due_at = None
    overdue = 0
    if pending:
        parsed = [(_parse(r.get("due_at")), r.get("due_at")) for r in pending]
        parsed = [(p, v) for p, v in parsed if p is not None]
        if parsed:
            next_due_at = min(parsed, key=lambda pair: pair[0])[1]
            reference = _parse(now) if now else datetime.now(timezone.utc)
            overdue = sum(1 for p, _ in parsed if p < reference)

    return {
        # Measured study -- explicit timer ledger only.
        "study_source": "explicit_timer",
        "all_time_minutes": all_time,
        "this_week_minutes": ledger.get("this_week_minutes"),
        "completed_focus_sessions": ledger.get("completed_focus_sessions", 0),
        "average_focus_minutes": ledger.get("average_focus_minutes"),
        "last_studied_at": ledger.get("last_studied_at"),
        "cancelled_sessions": ledger.get("cancelled_sessions", 0),
        "timer": timer,
        # Protocol facts (labelled; never study time).
        "recorded_session_minutes": recorded_minutes,
        "session_count": len(per_session),
        "closed_session_count": len(closed),
        "unverified_open_sessions": [
            {"id": s["id"], "started_at": s["started_at"],
             "classification": s.get("classification") or "unverified"}
            for s in unverified
        ],
        "first_started_at": first_started_at,
        "last_activity_at": last_activity_at,
        "last_practiced_at": last_practiced_at,
        # Estimate -- only when the catalog supplies one.
        "estimated_total_minutes": estimated_total,
        "estimated_remaining_minutes": remaining,
        "estimate_source": estimate_source,
        # Reviews.
        "next_review_due_at": next_due_at,
        "reviews_overdue": overdue,
        "reviews_pending": len(pending),
        "sessions": per_session,
    }


def topic_study(topic_id, topic_state, reviews, *, ledger=None):
    """Per-topic honest study signals: status, recorded practice, and its due date.

    ``ledger`` is the per-topic roll-up from the study ledger for this topic
    (or None). Practice timestamps come from the recorded topic state; a topic
    with no recorded practice reports None rather than a fabricated zero.
    """
    state = topic_state if isinstance(topic_state, dict) else {}
    due = [r for r in reviews if isinstance(r, dict) and r.get("topic_id") == topic_id and r.get("due_at")]
    next_due = None
    if due:
        parsed = [(_parse(r.get("due_at")), r.get("due_at")) for r in due]
        parsed = [(p, v) for p, v in parsed if p is not None]
        if parsed:
            next_due = min(parsed, key=lambda pair: pair[0])[1]
    ledger = ledger if isinstance(ledger, dict) else {}
    return {
        "status": state.get("status", "not-started"),
        "confidence": state.get("confidence"),
        "last_practiced_at": state.get("last_practiced_at"),
        "next_review_due_at": next_due,
        "all_time_minutes": ledger.get("all_time_minutes"),
        "completed_focus_sessions": ledger.get("completed_sessions"),
        "last_studied_at": ledger.get("last_studied_at"),
    }
