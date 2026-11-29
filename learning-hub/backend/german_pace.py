"""German guide coverage and planning-only B2 workload metrics.

The curriculum roadmap gives a cumulative 600-800 teaching-unit range to B2 at
45 minutes per teaching unit. That is a planning estimate, not evidence that a
learner has reached a CEFR level. Recorded focus time comes only from the app's
explicit study ledger.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import json
import math
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import study_timer

COURSE_ID = "german"
SCHEMA = "learning-hub.german-b2-plan/v1"
MAX_PLAN_BYTES = 64 * 1024
MAX_VIEW_BYTES = 64 * 1024 * 1024


def plan_path() -> Path:
    return Path(__file__).resolve().parents[1] / "setup" / "german-b2-plan.json"


def view_path() -> Path:
    return study_timer._app_data() / "guides" / COURSE_ID / "learner_view.json"


def _plan() -> dict:
    raw = plan_path().read_bytes()
    if len(raw) > MAX_PLAN_BYTES:
        raise ValueError("German B2 plan is larger than expected")
    data = json.loads(raw)
    if (not isinstance(data, dict) or data.get("schema_version") != SCHEMA
            or data.get("course_id") != COURSE_ID or data.get("target_level") != "B2"):
        raise ValueError("German B2 plan has an unsupported schema")
    unit_minutes = data.get("teaching_unit_minutes")
    minutes = data.get("total_planning_minutes")
    units = data.get("cumulative_teaching_units")
    if (type(unit_minutes) is not int or unit_minutes <= 0
            or not isinstance(minutes, dict) or not isinstance(units, dict)
            or type(minutes.get("min")) is not int or type(minutes.get("max")) is not int
            or type(units.get("min")) is not int or type(units.get("max")) is not int
            or not 0 < units["min"] <= units["max"]
            or minutes != {"min": units["min"] * unit_minutes,
                           "max": units["max"] * unit_minutes}):
        raise ValueError("German B2 planning range is invalid")
    return data


def _number(value):
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _summarize_guide(view) -> dict:
    if not isinstance(view, dict) or not isinstance(view.get("units"), list):
        return {"state": "unavailable", "detail": "The published German guide has no unit list.",
                "units": 0, "sections": 0, "levels": []}
    plan = _plan()
    level_rows = {
        row["level"]: {"level": row["level"], "units": 0, "sections": 0}
        for row in plan.get("levels", []) if isinstance(row, dict) and isinstance(row.get("level"), str)
    }
    total_units = total_sections = system_units = 0
    c1 = {"level": "C1", "units": 0, "sections": 0, "unit_from": None, "unit_to": None,
          "cumulative_teaching_units": None}
    for unit in view["units"]:
        if not isinstance(unit, dict):
            continue
        total_units += 1
        sections = [s for s in unit.get("sections") or [] if isinstance(s, dict)]
        total_sections += len(sections)
        number = _number(unit.get("number"))
        if unit.get("level") == "C1":
            c1["units"] += 1
            c1["sections"] += len(sections)
            if number is not None:
                c1["unit_from"] = min(c1["unit_from"], number) if c1["unit_from"] is not None else number
                c1["unit_to"] = max(c1["unit_to"], number) if c1["unit_to"] is not None else number
            continue
        match = next((row for row in plan.get("levels", [])
                      if isinstance(row, dict) and number is not None
                      and type(row.get("unit_from")) is int and type(row.get("unit_to")) is int
                      and row["unit_from"] <= number <= row["unit_to"]), None)
        if match is None:
            system_units += 1
            continue
        level_rows[match["level"]]["units"] += 1
        level_rows[match["level"]]["sections"] += len(sections)
    levels = []
    for row in plan.get("levels", []):
        if isinstance(row, dict) and row.get("level") in level_rows:
            levels.append({**level_rows[row["level"]],
                           "unit_from": row["unit_from"], "unit_to": row["unit_to"],
                           "cumulative_teaching_units": row.get("cumulative_teaching_units")})
    if c1["units"]:
        levels.append(c1)
    return {"state": "ready", "title": f"German A1 to {'C1' if c1['units'] else 'B2'}", "units": total_units,
            "sections": total_sections, "system_units": system_units, "levels": levels}


@lru_cache(maxsize=4)
def _read_guide_summary(path: str, view_mtime_ns: int, view_size: int,
                        plan_mtime_ns: int, plan_size: int) -> dict:
    if view_size > MAX_VIEW_BYTES:
        raise ValueError("Published German guide is larger than expected")
    raw = Path(path).read_bytes()
    if len(raw) != view_size:
        raise ValueError("Published German guide changed while it was being read")
    return _summarize_guide(json.loads(raw))


def guide_summary(view=None) -> dict:
    """Counts from the published guide, grouped into the recorded CEFR unit ranges."""
    if view is not None:
        return _summarize_guide(view)
    path = view_path()
    try:
        stat = path.stat()
        plan_stat = plan_path().stat()
        result = _read_guide_summary(str(path), stat.st_mtime_ns, stat.st_size,
                                     plan_stat.st_mtime_ns, plan_stat.st_size)
        return deepcopy(result)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return {"state": "unavailable", "detail": f"The published German guide could not be read ({type(exc).__name__}).",
                "units": 0, "sections": 0, "levels": []}


def _last_seven_minutes(entries, reference: float) -> float:
    today_local = date.fromisoformat(study_timer.local_date(datetime.fromtimestamp(reference, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
    start_day = today_local - timedelta(days=6)
    start_ts = datetime(start_day.year, start_day.month, start_day.day).astimezone().timestamp()
    start = start_ts
    seconds = 0.0
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("kind") != "session":
            continue
        at = study_timer._entry_epoch(entry)
        if at is not None and start <= at <= reference:
            seconds += entry.get("counted_seconds") or 0
    return round(seconds / 60.0, 1)


def _eta(remaining: dict, minutes_per_day, today: str) -> dict:
    rate = minutes_per_day if isinstance(minutes_per_day, (int, float)) and minutes_per_day > 0 else None
    if rate is None:
        return {"state": "unavailable", "minutes_per_day": 0.0 if minutes_per_day == 0 else None,
                "min_days": None, "max_days": None, "min_date": None, "max_date": None}
    base = date.fromisoformat(today)
    min_days = math.ceil(remaining["min"] / rate)
    max_days = math.ceil(remaining["max"] / rate)
    return {
        "state": "estimated",
        "minutes_per_day": round(rate, 1),
        "min_days": min_days,
        "max_days": max_days,
        "min_date": (base + timedelta(days=min_days)).isoformat(),
        "max_date": (base + timedelta(days=max_days)).isoformat(),
    }


def view(*, entries, prefs, now=None, learner_view=None) -> dict:
    plan = _plan()
    reference = study_timer.parse_iso(now) or time.time()
    today = study_timer.local_date(now)
    german_entries = [entry for entry in entries
                      if isinstance(entry, dict) and entry.get("course_id") == COURSE_ID]
    recorded = study_timer.totals(german_entries, now=now)
    total_min = plan["total_planning_minutes"]["min"]
    total_max = plan["total_planning_minutes"]["max"]
    all_minutes = recorded["all_time_minutes"]
    remaining = {
        "min": round(max(0.0, total_min - all_minutes), 1),
        "max": round(max(0.0, total_max - all_minutes), 1),
    }
    recent_30 = recorded["month_minutes"]
    current_minutes_per_day = round(recent_30 / 30.0, 1)
    if recent_30 > 0 and current_minutes_per_day > 0:
        current_state = "observed"
        current_eta = _eta(remaining, current_minutes_per_day, today)
    elif recent_30 > 0:
        # A few seconds over 30 days rounds below the contract's one-decimal
        # precision. Keep the measured time visible, but do not claim an
        # observed daily rate or project a date from an effectively zero rate.
        current_state = "insufficient-data"
        current_eta = {"state": "insufficient-data", "minutes_per_day": 0.0,
                       "min_days": None, "max_days": None,
                       "min_date": None, "max_date": None}
    else:
        current_state = "no-recent-study"
        current_eta = _eta(remaining, 0, today)
        current_eta["state"] = "no-recent-study"
    goal_minutes = prefs.get("daily_goal_minutes") if isinstance(prefs, dict) else None
    goal_eta = _eta(remaining, goal_minutes, today)
    if goal_eta["state"] == "unavailable":
        goal_eta["state"] = "no-daily-goal" if goal_minutes is None else "unavailable"
    guide = guide_summary(learner_view)
    return {
        "schema_version": "learning-hub.german-b2-pace/v1",
        "course_id": COURSE_ID,
        "course_title": guide.get("title", "German"),
        "target_level": "B2",
        "state": "ready",
        "as_of": today,
        "planning": {
            "teaching_unit_minutes": plan["teaching_unit_minutes"],
            "cumulative_teaching_units": plan["cumulative_teaching_units"],
            "total_minutes": {"min": total_min, "max": total_max},
            "recorded_residual_minutes": remaining,
            "basis": plan["source"]["statement"],
            "source": plan["source"],
        },
        "recorded": {
            "all_time_minutes": all_minutes,
            "last_7_days_minutes": _last_seven_minutes(german_entries, reference),
            "last_30_days_minutes": recent_30,
            "completed_sessions": recorded["completed_sessions"],
            "method": "explicit focus timer only",
        },
        "current_rate": {
            "window_days": 30,
            "minutes_per_day": current_minutes_per_day,
            "state": current_state,
        },
        "eta_at_current_rate": current_eta,
        "daily_goal": {
            "minutes": goal_minutes if isinstance(goal_minutes, (int, float)) else None,
            "eta": goal_eta,
        },
        "cefr_evidence": {
            "verified_level": None,
            "state": "not-recorded",
            "detail": "No evidence-backed CEFR level is recorded. Official four-skill calibration and human review remain separate.",
        },
        "guide": guide,
        "caveat": plan["certification_boundary"],
    }
