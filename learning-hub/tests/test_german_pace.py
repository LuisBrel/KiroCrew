from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import german_pace  # noqa: E402

NOW = "2026-10-25T12:00:00Z"


def learner_view():
    counts = {
        1: 3, 2: 3, 3: 2, 4: 2, 5: 2, 6: 2, 7: 1,
        8: 2, 9: 2, 10: 2, 11: 2, 12: 2, 13: 1,
        14: 2, 15: 2, 16: 2, 17: 2, 18: 2, 19: 1,
        20: 2, 21: 2, 22: 2, 23: 2, 24: 2, 25: 1,
    }
    return {"units": [
        {"number": str(number), "title": f"Unit {number}",
         "sections": [{"id": f"s-{number}-{index}"} for index in range(1, count + 1)]}
        for number, count in counts.items()
    ]}


def german_entry(minutes, ended_at=NOW, kind="session"):
    return {"kind": kind, "course_id": "german", "counted_seconds": minutes * 60,
            "ended_at": ended_at}


def test_plan_and_published_guide_level_counts():
    plan = german_pace._plan()
    assert plan["cumulative_teaching_units"] == {"min": 600, "max": 800}
    assert plan["total_planning_minutes"] == {"min": 27000, "max": 36000}
    guide = german_pace.guide_summary(learner_view())
    assert guide["state"] == "ready"
    assert (guide["units"], guide["sections"], guide["system_units"]) == (25, 48, 1)
    assert [(row["level"], row["units"], row["sections"]) for row in guide["levels"]] == [
        ("A1", 6, 12), ("A2", 6, 11), ("B1", 6, 11), ("B2", 6, 11),
    ]


def test_published_guide_summary_is_cached_until_its_source_changes(tmp_path, monkeypatch):
    path = tmp_path / "learner_view.json"
    path.write_text(json.dumps(learner_view()), encoding="utf-8")
    monkeypatch.setattr(german_pace, "view_path", lambda: path)
    german_pace._read_guide_summary.cache_clear()
    real_loads = json.loads
    with patch.object(german_pace.json, "loads", wraps=real_loads) as loads:
        first = german_pace.guide_summary()
        second = german_pace.guide_summary()
        assert first == second
        assert loads.call_count == 2  # plan + guide, parsed once
        second["units"] = 0
        assert german_pace.guide_summary()["units"] == 25
        assert loads.call_count == 2


def test_no_recorded_german_time_has_no_current_rate_eta():
    result = german_pace.view(entries=[], prefs={"daily_goal_minutes": 60},
                              now=NOW, learner_view=learner_view())
    assert result["planning"]["total_minutes"] == {"min": 27000, "max": 36000}
    assert result["planning"]["recorded_residual_minutes"] == {"min": 27000, "max": 36000}
    assert result["recorded"]["all_time_minutes"] == 0
    assert result["current_rate"] == {
        "window_days": 30, "minutes_per_day": 0.0, "state": "no-recent-study"}
    assert result["eta_at_current_rate"]["state"] == "no-recent-study"
    assert result["eta_at_current_rate"]["min_date"] is None
    assert result["daily_goal"]["eta"]["min_days"] == 450
    assert result["daily_goal"]["eta"]["max_days"] == 600
    assert result["daily_goal"]["eta"]["min_date"] == "2028-01-18"
    assert result["daily_goal"]["eta"]["max_date"] == "2028-06-16"
    assert result["cefr_evidence"]["verified_level"] is None


def test_recorded_german_rate_changes_residual_and_both_eta_ranges():
    result = german_pace.view(entries=[german_entry(600)], prefs={"daily_goal_minutes": 60},
                              now=NOW, learner_view=learner_view())
    assert result["planning"]["recorded_residual_minutes"] == {"min": 26400, "max": 35400}
    assert result["recorded"]["all_time_minutes"] == 600
    assert result["recorded"]["last_7_days_minutes"] == 600
    assert result["recorded"]["last_30_days_minutes"] == 600
    assert result["current_rate"] == {
        "window_days": 30, "minutes_per_day": 20.0, "state": "observed"}
    current = result["eta_at_current_rate"]
    assert (current["min_days"], current["max_days"]) == (1320, 1770)
    base = date.fromisoformat(german_pace.study_timer.local_date(NOW))
    assert current["min_date"] == (base + timedelta(days=1320)).isoformat()
    assert current["max_date"] == (base + timedelta(days=1770)).isoformat()
    goal = result["daily_goal"]["eta"]
    assert (goal["min_days"], goal["max_days"]) == (440, 590)
    assert goal["min_date"] == (base + timedelta(days=440)).isoformat()
    assert goal["max_date"] == (base + timedelta(days=590)).isoformat()


def test_sub_minute_recent_study_has_an_explicit_insufficient_rate_state():
    result = german_pace.view(entries=[german_entry(0.1)], prefs={"daily_goal_minutes": 60},
                              now=NOW, learner_view=learner_view())
    assert result["recorded"]["all_time_minutes"] == 0.1
    assert result["recorded"]["last_30_days_minutes"] == 0.1
    assert result["current_rate"] == {
        "window_days": 30, "minutes_per_day": 0.0, "state": "insufficient-data"}
    assert result["eta_at_current_rate"] == {
        "state": "insufficient-data", "minutes_per_day": 0.0,
        "min_days": None, "max_days": None, "min_date": None, "max_date": None}
    assert result["daily_goal"]["eta"]["state"] == "estimated"


def test_cancelled_and_other_course_time_never_enter_german_rate():
    entries = [
        german_entry(30, kind="cancelled"),
        {**german_entry(300), "course_id": "math-analysis"},
    ]
    result = german_pace.view(entries=entries, prefs={"daily_goal_minutes": None},
                              now=NOW, learner_view=learner_view())
    assert result["recorded"]["all_time_minutes"] == 0
    assert result["recorded"]["last_7_days_minutes"] == 0
    assert result["recorded"]["completed_sessions"] == 0
    assert result["current_rate"]["state"] == "no-recent-study"
    assert result["daily_goal"]["minutes"] is None
    assert result["daily_goal"]["eta"]["state"] == "no-daily-goal"
