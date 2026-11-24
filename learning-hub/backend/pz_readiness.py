"""Read-only 80% Exam Admission (PZ) per-unit readiness calculator.

Aggregates verified practice quiz card reviews from ``practice.py`` against
the course's units (from Syntea exam-prep metadata or ``practice.guide``).
Never modifies learner state and never claims mastery; reports only the
observed cycle-quiz pass ratio and the ``min_questions_per_unit`` guard.
"""
from __future__ import annotations

import re
import threading

import practice

PASS_THRESHOLD_PCT = 80.0
MIN_QUESTIONS_PER_UNIT = 6
_LOCK = threading.RLock()
_UNIT_RE = re.compile(r"^(?:u|unit[-_\s]*)?0*(\d+)(?:\s*[:·]\s*.*)?$", re.I)


def _norm_unit_id(uid: str | None) -> str | None:
    if not isinstance(uid, str):
        return None
    s = uid.strip()
    if not s:
        return None
    m = _UNIT_RE.fullmatch(s)
    return f"u{int(m.group(1))}" if m else s


def _card_score(grade: int | None) -> float | None:
    if not isinstance(grade, int):
        return None
    if grade >= 3:
        return 1.0
    if grade == 2:
        return 0.5
    return 0.0


def _unit_catalog(course: str) -> list[dict]:
    """Return ordered [{unit_id, title}] normalized cleanly across guide and exam-prep."""
    units = []
    seen = set()
    guide_data = practice.guide(course)
    for u in guide_data.get("units") or []:
        uid = _norm_unit_id(u.get("id"))
        if uid and uid not in seen:
            seen.add(uid)
            units.append({"unit_id": uid, "title": str(u.get("title") or uid)})
    try:
        ov = practice.get_exam_prep_overview(course)
        for u in ov.get("units") or []:
            uid = _norm_unit_id(u.get("unit_id"))
            if uid and uid not in seen:
                seen.add(uid)
                units.append({"unit_id": uid, "title": str(u.get("title") or uid)})
    except Exception:
        pass
    return units


def _scope_unit(scope: str | None) -> str | None:
    if isinstance(scope, str) and scope.startswith("unit:"):
        return _norm_unit_id(scope.split(":", 1)[1])
    return None


def unit_readiness(course_id: str, *, min_questions: int = MIN_QUESTIONS_PER_UNIT,
                   threshold_pct: float = PASS_THRESHOLD_PCT) -> dict:
    """Compute per-unit PZ admission readiness for *course_id*."""
    course = practice.check_course(course_id)
    with _LOCK:
        units_meta = _unit_catalog(course)
        states = practice.card_states(course)
        sets_data = practice.list_sets(course)
        guide_data = practice.guide(course)

        # Map each unit_id -> distinct quiz card_ids
        by_unit: dict[str, set[str]] = {u["unit_id"]: set() for u in units_meta}

        def add_card(uid: str | None, cid: str | None) -> None:
            nuid = _norm_unit_id(uid)
            if nuid and isinstance(cid, str) and cid:
                by_unit.setdefault(nuid, set()).add(cid)
                if not any(u["unit_id"] == nuid for u in units_meta):
                    units_meta.append({"unit_id": nuid, "title": nuid})

        for u in guide_data.get("units") or []:
            uid = _norm_unit_id(u.get("id"))
            for item in u.get("quiz") or []:
                add_card(uid, item.get("card_id") or practice.card_id_for(course, item.get("item_id", "")))
            for sec in u.get("sections") or []:
                for item in sec.get("quiz") or []:
                    add_card(uid, item.get("card_id") or practice.card_id_for(course, item.get("item_id", "")))

        for pset in sets_data.get("sets") or []:
            if pset.get("kind") != "quiz":
                continue
            set_uid = _scope_unit(pset.get("scope"))
            for item in pset.get("items") or []:
                uid = item.get("unit_id") or set_uid
                add_card(uid, item.get("card_id"))

        # Also catch any reviewed card event with explicit unit_id metadata
        for cid, ev in states.items():
            uid = ev.get("unit_id")
            if isinstance(uid, str) and uid:
                add_card(uid, cid)

        unit_rows = []
        for u in units_meta:
            uid = u["unit_id"]
            card_ids = sorted(by_unit.get(uid, ()))
            scores = []
            for cid in card_ids:
                ev = states.get(cid)
                if not ev:
                    continue
                sc = _card_score(ev.get("last_grade"))
                if sc is not None:
                    scores.append(sc)
            answered = len(scores)
            avg_pct = round((sum(scores) / answered) * 100.0, 1) if answered else 0.0
            if answered == 0:
                status = "NOT_STARTED"
            elif answered < min_questions:
                status = "IN_PROGRESS"
            elif avg_pct < threshold_pct:
                status = "BELOW_THRESHOLD"
            else:
                status = "READY_FOR_PZ"
            unit_rows.append({
                "unit_id": uid,
                "title": u["title"],
                "pool_count": len(card_ids),
                "answered_count": answered,
                "min_questions": min_questions,
                "unit_avg_pct": avg_pct,
                "threshold_pct": threshold_pct,
                "status": status,
            })

        ready_units = sum(1 for row in unit_rows if row["status"] == "READY_FOR_PZ")
        eligible = bool(unit_rows) and ready_units == len(unit_rows)
        return {
            "course_id": course,
            "pass_threshold_pct": threshold_pct,
            "min_questions_per_unit": min_questions,
            "ready_units": ready_units,
            "total_units": len(unit_rows),
            "eligible_for_exam": eligible,
            "units": unit_rows,
        }
