"""Build and persist exam preparation schedules from local study evidence."""
from __future__ import annotations

import math
import threading
from datetime import date, datetime, timedelta
from pathlib import Path

import metrics_store
import practice
import pz_readiness

_PLAN_KIND = "catchup"
_WEEK_DAYS = 7
_LOCK = threading.RLock()


def _parse_exam_date(value: date | str, today: date) -> date:
    if isinstance(value, str):
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError("target_exam_date must use YYYY-MM-DD")
        value = parsed
    if not isinstance(value, date) or isinstance(value, datetime):
        raise ValueError("target_exam_date must be a calendar date")
    if not 1 <= (value - today).days <= metrics_store.MAX_STUDY_PLAN_DAYS:
        raise ValueError(f"target_exam_date must be 1 to {metrics_store.MAX_STUDY_PLAN_DAYS} days away")
    return value


def build_catchup_plan(
    course_id: str, module_code: str, target_exam_date: date | str, weekly_hours_budget: float = 6.0,
) -> dict:
    """Return an unsaved plan. Week dates are inclusive and exclude exam day."""
    course = practice.check_course(course_id)
    if not isinstance(module_code, str) or not module_code.strip():
        raise ValueError("module_code is required")
    if type(weekly_hours_budget) not in (int, float) or not 0 < weekly_hours_budget < math.inf:
        raise ValueError("weekly_hours_budget must be a positive finite number")
    today = date.today()
    exam_date = _parse_exam_date(target_exam_date, today)
    horizon = (exam_date - today).days
    week_count = math.ceil(horizon / _WEEK_DAYS)
    study_days = horizon - _WEEK_DAYS if week_count >= 2 else horizon

    sections_by_unit, done = pz_readiness.guide_section_progress(course)
    readiness = pz_readiness.unit_readiness(course)
    pending = []
    for unit in readiness["units"]:
        unit_id = unit["unit_id"]
        section_ids = sorted(sections_by_unit.get(unit_id, set()) - done)
        needs_pz = unit["status"] != "READY_FOR_PZ"
        if section_ids or needs_pz:
            pending.append((unit, section_ids, needs_pz))

    weeks = []
    start = today
    assigned = 0
    for week in range(1, week_count + 1):
        end = exam_date - timedelta(days=(week_count - week) * _WEEK_DAYS)
        elapsed_study_days = min((end - today).days, study_days)
        next_assigned = math.ceil(len(pending) * elapsed_study_days / study_days)
        units, pz_quotas = [], []
        for unit, section_ids, needs_pz in pending[assigned:next_assigned]:
            unit_info = {"unit_id": unit["unit_id"], "title": unit["title"]}
            if section_ids:
                units.append({**unit_info, "section_ids": section_ids})
            if needs_pz:
                pz_quotas.append({
                    **unit_info,
                    "current_pct": unit["unit_avg_pct"] if unit["answered_count"] else None,
                    "target_pct": readiness["pass_threshold_pct"],
                    "min_questions": unit["min_questions"],
                    "additional_questions": max(0, unit["min_questions"] - unit["answered_count"]),
                })
        assigned = next_assigned
        final_week = week == week_count
        title = "Unit Study and PZ Practice" if units or pz_quotas else "Review and Practice"
        if final_week and week_count >= 2:
            title = "Mock Exam Consolidation"
        weeks.append({
            "week": week,
            "title": title,
            "start_date": start.isoformat(),
            "end_date": (end - timedelta(days=1)).isoformat(),
            "hours_budget": round(weekly_hours_budget * ((end - start).days / _WEEK_DAYS), 2),
            "unit_quota": len(units),
            "units": units,
            "syntea_pz_quotas": pz_quotas,
            "mock_exam_quota": int(final_week),
        })
        start = end

    return {
        "kind": _PLAN_KIND,
        "course_id": course,
        "module_code": module_code.strip().upper(),
        "target_exam_date": exam_date.isoformat(),
        "horizon_days": horizon,
        "weekly_hours_budget": weekly_hours_budget,
        "weeks": weeks,
    }


def bootstrap_bottlenecks(
    dlbdsmfc_date: date | str | None = None,
    dlbdsspds_date: date | str | None = None,
    db_path: Path | None = None,
) -> list[dict]:
    """Create or return one saved plan per supplied course and exam date.

    Omitted dates are skipped. Pass a saved plan ID to rebalance its quotas.
    """
    today = date.today()
    targets = [
        (course, code, _parse_exam_date(target, today).isoformat())
        for course, code, target in (
            ("math-analysis", "DLBDSMFC", dlbdsmfc_date),
            ("statistics", "DLBDSSPDS-01", dlbdsspds_date),
        )
        if target is not None
    ]
    saved = []
    with _LOCK:
        for course, code, target in targets:
            plan_id = f"catchup-{course}-{target}"
            rows = metrics_store.list_study_plans(course, limit=metrics_store.MAX_PLANS_PER_COURSE, db_path=db_path)
            existing = next((row for row in rows if row["id"] == plan_id), None)
            if existing is None:
                plan = build_catchup_plan(course, code, target)
                existing = metrics_store.save_study_plan(
                    course, plan, plan_id=plan_id, horizon_days=plan["horizon_days"], source="auto", db_path=db_path,
                )
            saved.append(existing)
    return saved


def rebalance_plan(plan_id: str, db_path: Path | None = None) -> dict:
    """Refresh the remaining schedule in place from current section and PZ evidence."""
    with _LOCK:
        saved = metrics_store.get_study_plan(plan_id, db_path=db_path)
        if saved is None:
            raise KeyError("Unknown study plan")
        previous = saved["plan"]
        if not isinstance(previous, dict) or previous.get("kind") != _PLAN_KIND:
            raise ValueError("Study plan is not a catch-up plan")
        plan = build_catchup_plan(
            saved["course_id"], previous["module_code"], previous["target_exam_date"], previous["weekly_hours_budget"],
        )
        return metrics_store.save_study_plan(
            saved["course_id"], plan, plan_id=plan_id, horizon_days=plan["horizon_days"],
            source=saved["source"], status=saved["status"], db_path=db_path,
        )
