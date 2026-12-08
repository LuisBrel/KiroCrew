"""HTTP surface for the explicit study timer, the ledger and the analytics.

Thin mapping, in the same shape as the rest of the app's backend: the routes
validate what they receive, hand work to :mod:`study_timer`, and return
receipts. Every mutating route accepts an optional ``op_id`` so a retried or
duplicated request is idempotent; ``start`` refuses while a timer exists (409)
instead of silently forking a second one.
"""
from __future__ import annotations

from urllib.parse import parse_qs

import study_timer
import study_paths
import degree_progress
import german_pace
from service import COURSES, course_catalog, course_info, course_id, ensure_legacy_migration

_ACTIONS = {"pause": study_timer.pause_timer,
            "resume": study_timer.resume_timer,
            "stop": study_timer.stop_timer,
            "cancel": study_timer.cancel_timer}


def _topic_exists(hub, course):
    def check(topic_id):
        info = course_info(hub, course)
        return any(t.get("id") == topic_id for t in info.get("topics", []) if isinstance(t, dict))
    return check


def _summary_context(hub):
    catalog_by_course = {}
    reviews_by_course = {}
    for cid in COURSES:
        try:
            info = course_info(hub, cid)
            catalog_by_course[cid] = info.get("topics", []) if isinstance(info, dict) else []
        except Exception:
            catalog_by_course[cid] = []
        try:
            data = hub.resume(cid)
            reviews = data.get("reviews", {}).get("items", []) if isinstance(data, dict) else []
            reviews_by_course[cid] = reviews if isinstance(reviews, list) else []
        except Exception:
            reviews_by_course[cid] = []
    return catalog_by_course, reviews_by_course


def dispatch_study(hub, method, parts, payload, query):
    """Handle ``/api/study/...``. ``parts`` excludes the leading ``study``."""
    ensure_legacy_migration(hub)
    now = study_timer.now_utc()

    if not parts:
        raise KeyError("Unknown study route")

    head = parts[0]

    if head == "learning-paths" and method == "GET":
        if len(parts) == 1:
            return study_paths.index()
        if len(parts) == 3:
            return study_paths.detail(parts[1], parts[2])
        raise KeyError("Unknown learning path route")

    if head == "degree":
        if len(parts) != 1:
            raise KeyError("Unknown study route")
        today = study_timer.local_date(now)
        if method == "GET":
            return degree_progress.view(as_of=today)
        if method == "POST":
            return degree_progress.update(payload, as_of=today)
        raise KeyError("Unknown study route")

    if head == "timer":
        if len(parts) == 1 and method == "GET":
            state = study_timer.read_timer()
            return {"active": study_timer.timer_view(state, now=now) if state else None,
                    "server_now": now,
                    "presets": list(study_timer.PRESETS.values()),
                    "reasons": list(study_timer.REASONS)}
        if len(parts) == 2 and method == "POST":
            action = parts[1]
            if action == "start":
                if set(payload) - {"course_id", "topic_id", "goal", "preset_id",
                                   "focus_minutes", "break_minutes", "op_id"}:
                    raise ValueError("Unsupported start field")
                course = course_id(payload.get("course_id"))
                return study_timer.start_timer(
                    course_id=course,
                    topic_id=payload.get("topic_id"),
                    goal=payload.get("goal"),
                    payload=payload,
                    op_id=payload.get("op_id"),
                    topic_exists=_topic_exists(hub, course))
            if action == "phase":
                if set(payload) - {"target", "op_id"}:
                    raise ValueError("Unsupported phase field")
                return study_timer.switch_phase(target=payload.get("target"), op_id=payload.get("op_id"))
            if action in _ACTIONS:
                allowed = {"op_id"} | ({"note"} if action == "stop" else set()) | ({"reason"} if action == "cancel" else set())
                if set(payload) - allowed:
                    raise ValueError("Unsupported field")
                kwargs = {"op_id": payload.get("op_id")}
                if action == "stop":
                    kwargs["note"] = payload.get("note")
                if action == "cancel":
                    kwargs["reason"] = payload.get("reason")
                return _ACTIONS[action](**kwargs)
            raise KeyError("Unknown timer action")
        raise KeyError("Unknown study route")

    if head == "summary" and method == "GET" and len(parts) == 1:
        catalog_by_course, reviews_by_course = _summary_context(hub)
        payload = study_timer.summary(courses=COURSES, catalog_by_course=catalog_by_course,
                                      reviews_by_course=reviews_by_course, now=now)
        payload["reasons"] = list(study_timer.REASONS)
        return payload

    if head == "german-b2" and method == "GET" and len(parts) == 1:
        return german_pace.view(entries=study_timer.read_entries(course_id="german"),
                                prefs=study_timer.read_prefs(), now=now)

    if head == "ledger" and method == "GET" and len(parts) == 1:
        params = parse_qs(query)
        if set(params) - {"course_id", "limit"}:
            raise ValueError("Unknown ledger query field")
        course = params.get("course_id", [None])[0]
        if course is not None:
            course_id(course)
        try:
            limit = int(params.get("limit", ["50"])[0])
        except ValueError:
            raise ValueError("Invalid limit")
        if limit < 1 or limit > 500:
            raise ValueError("limit must be between 1 and 500")
        rows = study_timer.read_entries(course_id=course)
        rows = [study_timer.public_entry(r) for r in rows]
        rows.reverse()
        return {"entries": rows[:limit], "count": len(rows), "append_only": True}

    if head == "course" and method == "GET" and len(parts) == 2:
        course = course_id(parts[1])
        entries = study_timer.read_entries()
        metrics = study_timer.course_metrics(entries, course, now=now)
        info = course_info(hub, course)
        catalog_topics = info.get("topics", []) if isinstance(info, dict) else []
        estimates = [t.get("estimated_minutes") for t in catalog_topics
                     if isinstance(t, dict) and isinstance(t.get("estimated_minutes"), (int, float))
                     and t.get("estimated_minutes") > 0]
        estimated_total = round(sum(estimates), 1) if estimates else None
        remaining = None
        if estimated_total is not None:
            remaining = round(max(0.0, estimated_total - metrics["all_time_minutes"]), 1)
        state = study_timer.read_timer()
        active = None
        if state is not None:
            view = study_timer.timer_view(state, now=now)
            if view.get("course_id") == course:
                active = view
        return {
            "course_id": course,
            "metrics": metrics,
            "timer": active,
            "estimated_total_minutes": estimated_total,
            "estimated_remaining_minutes": remaining,
            "estimate_source": "catalog" if estimated_total is not None else "none",
            "legacy": study_timer.legacy_classification().get(course, []),
        }

    if head == "prefs":
        if method == "GET" and len(parts) == 1:
            return {"prefs": study_timer.read_prefs()}
        if method == "POST" and len(parts) == 1:
            allowed = {"daily_goal_minutes", "weekly_goal_minutes", "preset_id", "custom_focus_minutes",
                       "custom_break_minutes", "monthly_goal_minutes",
                       "plan_minutes_per_topic", "reminder", "op_id"}
            if set(payload) - allowed:
                raise ValueError("Unsupported prefs field")
            body = {k: v for k, v in payload.items() if k != "op_id"}
            return study_timer.write_prefs(payload=body, op_id=payload.get("op_id"))
        raise KeyError("Unknown study route")

    if head == "reflection" and method == "POST" and len(parts) == 1:
        if set(payload) - {"course_id", "topic_id", "signal_id", "reason", "note", "op_id"}:
            raise ValueError("Unsupported reflection field")
        return study_timer.write_reflection(payload=payload, op_id=payload.get("op_id"))

    if head == "reminder-handoff" and method == "GET" and len(parts) == 1:
        return study_timer.reminder_handoff(courses=COURSES)

    raise KeyError("Unknown study route")
