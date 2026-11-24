"""Read-only 80% Exam Admission (PZ) per-unit readiness calculator.

Aggregates verified practice quiz card reviews from ``practice.py`` against
the course's units (from Syntea exam-prep metadata or ``practice.guide``).
Never modifies learner state and never claims mastery; reports only the
observed cycle-quiz pass ratio and the ``min_questions_per_unit`` guard.
"""
from __future__ import annotations

import re
import threading

import assessment
import exam
import practice
import study_done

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
    guide_data = practice.guide(course) or {}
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
        guide_data = practice.guide(course) or {}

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


def guide_section_progress(course_id: str) -> tuple[dict[str, set[str]], set[str]]:
    """Return the guide's section IDs by unit and the learner's recorded completion ticks."""
    units: dict[str, set[str]] = {}
    for unit in (practice.guide(course_id) or {}).get("units") or []:
        uid = _norm_unit_id(unit.get("id"))
        if uid:
            units.setdefault(uid, set()).update(s["id"] for s in unit.get("sections") or [] if s.get("id"))
    return units, set(study_done.read_course(course_id) or ())


def _mock_evidence(course: str) -> tuple[str | None, bool]:
    """Read the most recent on-time mock and score its saved written responses against explicit rubrics."""
    with practice.STORE_LOCK:
        rows = exam._read(course)["exams"].values()
        paper = max(
            (row for row in rows if isinstance(row, dict) and row.get("status") == "submitted"
             and row.get("late") is False and row.get("submitted_at") and (row.get("time_limit_minutes") or 0) > 0
             and isinstance(row.get("responses"), dict) and row["responses"]),
            key=lambda row: row.get("submitted_at"),
            default=None,
        )
        exam_id = paper.get("exam_id") if paper else None
        if not exam_id:
            return None, False
        practice_set = practice._read_sets(course)["sets"].get(paper.get("set_id"), {})

    responses = paper.get("responses", {})
    for item in practice_set.get("items") or []:
        entry = responses.get(item.get("card_id"))
        response = entry.get("text") if isinstance(entry, dict) else None
        definition = item.get("assessment")
        if not isinstance(response, str) or not response or not isinstance(definition, dict) or definition.get("type") != "open_response":
            continue
        if definition.get("rubric") and assessment.grade(definition, response).get("score", {}).get("verdict") == "right":
            return exam_id, True
    return exam_id, False


def evaluate_exam_booking_gate(course_id: str) -> dict:
    """Assess local booking readiness from the guide, PZ practice and a timed mock."""
    course = practice.check_course(course_id)
    units, done = guide_section_progress(course)
    section_ids = set().union(*units.values())
    completed = len(section_ids & done)
    sections_pass = bool(section_ids) and completed == len(section_ids)
    pz = unit_readiness(course)
    answered = [row["unit_avg_pct"] for row in pz["units"] if row["answered_count"] > 0]
    average = round(sum(answered) / len(answered), 1) if answered else None
    pz_pass = pz["eligible_for_exam"] and average is not None and average >= PASS_THRESHOLD_PCT
    exam_id, rubric_pass = _mock_evidence(course)
    timed_pass = exam_id is not None
    criteria = {
        "sections_completed": {"passed": sections_pass, "completed": completed, "total": len(section_ids)},
        "syntea_pz_avg": {"passed": pz_pass, "percent": average, "threshold_pct": PASS_THRESHOLD_PCT,
                          "ready_units": pz["ready_units"], "total_units": pz["total_units"],
                          "source": "learning_hub_practice"},
        "timed_mock_exam": {"passed": timed_pass, "exam_id": exam_id},
        "open_ended_rubric_pass": {"passed": rubric_pass, "exam_id": exam_id},
    }
    requirements = [
        (sections_pass, "section_coverage", "Section completion is unconfirmed.",
         "Complete and mark the remaining study-guide sections." if section_ids else "Load the course study guide."),
        (pz_pass, "pz_practice", "Some units lack sufficient practice at the 80% PZ threshold.",
         "Reach 80% on each unit with enough recorded quiz answers."),
        (timed_pass, "mock_exam", "No answered timed mock was submitted within its time limit.",
         "Submit a timed mock exam within its time limit."),
        (rubric_pass, "open_ended_rubric", "No written response in the latest on-time mock passed an explicit rubric.",
         "Submit a timed mock with an open-ended rubric question and meet its criteria."),
    ]
    blocked = [(tier, reason, action) for passed, tier, reason, action in requirements if not passed]
    return {
        "course_id": course,
        "ready_to_book": not blocked,
        "readiness_tier": blocked[0][0] if blocked else "ready_to_book",
        "criteria": criteria,
        "blocking_reasons": [reason for _, reason, _ in blocked],
        "next_recommended_action": blocked[0][2] if blocked else "Check official exam admission and booking in myCampus.",
    }
