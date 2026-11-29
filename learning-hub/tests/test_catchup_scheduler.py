"""Weekly quota allocation and persistence through the existing study plan store."""
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import catchup_scheduler as scheduler
import metrics_store
import practice
import study_done
import study_timer

COURSE = "math-analysis"
MODULE = "DLBDSMFC"


@pytest.fixture
def study_data(tmp_path, monkeypatch):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    package = {"units": [
        {"number": str(unit), "title": f"Unit {unit}", "sections": [
            {"number": f"{unit}.1", "title": f"Section {unit}", "practice_problems": [
                {"question": f"Practice question {unit}.{item}", "answer": f"Practice answer {unit}.{item}"}
                for item in range(6)
            ]},
        ]}
        for unit in range(1, 6)
    ]}
    read_guide = practice.guide
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: read_guide(course, package=package))
    return tmp_path / "metrics.sqlite3"


def test_weekly_quotas_cover_units_and_reserve_full_mock_week(study_data):
    today = date.today()
    target = today + timedelta(days=22)
    plan = scheduler.build_catchup_plan(COURSE, MODULE, target, 7)
    weeks = plan["weeks"]
    assert plan["horizon_days"] == 22
    assert plan["target_exam_date"] == target.isoformat()
    assert [week["unit_quota"] for week in weeks] == [1, 2, 2, 0]
    assert [week["hours_budget"] for week in weeks] == [1, 7, 7, 7]
    unit_ids = [unit["unit_id"] for week in weeks for unit in week["units"]]
    assert unit_ids == ["u1", "u2", "u3", "u4", "u5"]
    for week in weeks[:-1]:
        assert [row["unit_id"] for row in week["syntea_pz_quotas"]] == [row["unit_id"] for row in week["units"]]
        assert all(row["target_pct"] == 80 and row["additional_questions"] == 6 for row in week["syntea_pz_quotas"])
        assert week["mock_exam_quota"] == 0
    assert weeks[0]["start_date"] == today.isoformat()
    for first, second in zip(weeks, weeks[1:]):
        assert date.fromisoformat(first["end_date"]) + timedelta(days=1) == date.fromisoformat(second["start_date"])
    assert weeks[-1]["title"] == "Mock Exam Consolidation"
    assert weeks[-1]["start_date"] == (target - timedelta(days=7)).isoformat()
    assert weeks[-1]["end_date"] == (target - timedelta(days=1)).isoformat()
    assert weeks[-1]["syntea_pz_quotas"] == []
    assert weeks[-1]["mock_exam_quota"] == 1


def test_one_week_plan_keeps_unit_and_mock_quotas_together(study_data):
    target = (date.today() + timedelta(days=3)).isoformat()
    week, = scheduler.build_catchup_plan(COURSE, MODULE, target)["weeks"]
    assert week["title"] == "Unit Study and PZ Practice"
    assert week["hours_budget"] == 2.57
    assert week["unit_quota"] == len(week["syntea_pz_quotas"]) == 5
    assert week["mock_exam_quota"] == 1


def test_bootstrap_bottlenecks_saves_supplied_dates_idempotently(study_data):
    today = date.today()
    math_target, statistics_target = today + timedelta(days=62), today + timedelta(days=365)
    assert scheduler.bootstrap_bottlenecks(db_path=study_data) == []
    math_plan, = scheduler.bootstrap_bottlenecks(math_target, db_path=study_data)
    assert metrics_store.list_study_plans("statistics", db_path=study_data) == []
    saved = scheduler.bootstrap_bottlenecks(math_target, statistics_target.isoformat(), study_data)
    assert saved[0] == math_plan
    assert [(row["course_id"], row["plan"]["module_code"], row["horizon_days"]) for row in saved] == [
        (COURSE, MODULE, 62), ("statistics", "DLBDSSPDS-01", 365),
    ]
    for row in saved:
        assert metrics_store.list_study_plans(row["course_id"], db_path=study_data) == [row]
    capped = metrics_store.save_study_plan(COURSE, {}, horizon_days=999, db_path=study_data)
    assert capped["horizon_days"] == 365


def test_rebalance_persists_latest_section_and_pz_quotas_under_same_id(study_data, monkeypatch):
    today = date.today()
    target = today + timedelta(days=43)
    original = scheduler.build_catchup_plan(COURSE, MODULE, target, 8)
    saved = metrics_store.save_study_plan(COURSE, original, source="coach", status="draft",
                                         horizon_days=original["horizon_days"], db_path=study_data)
    study_done.set_sections(COURSE, ["s-1-1", "s-2-1"], True)
    for unit, n in ((1, 6), (2, 3)):
        quiz = practice.save_set(COURSE, f"section:s-{unit}-1", "quiz")["set"]
        for item in quiz["items"][:n]:
            practice.review(item["card_id"], 4, set_id=quiz["set_id"])

    class LaterDate(date):
        @classmethod
        def today(cls):
            return today + timedelta(days=8)

    monkeypatch.setattr(scheduler, "date", LaterDate)
    updated = scheduler.rebalance_plan(saved["id"], study_data)
    assert metrics_store.list_study_plans(COURSE, db_path=study_data) == [updated]
    assert (updated["id"], updated["source"], updated["status"]) == (saved["id"], "coach", "draft")
    assert updated["horizon_days"] == 35
    plan = updated["plan"]
    assert (plan["target_exam_date"], plan["weekly_hours_budget"]) == (target.isoformat(), 8)
    assert plan["weeks"][0]["start_date"] == LaterDate.today().isoformat()
    assert [unit["unit_id"] for week in plan["weeks"] for unit in week["units"]] == ["u3", "u4", "u5"]
    quotas = {quota["unit_id"]: quota for week in plan["weeks"] for quota in week["syntea_pz_quotas"]}
    assert set(quotas) == {"u2", "u3", "u4", "u5"}
    assert quotas["u2"]["additional_questions"] == 3
    assert quotas["u2"]["target_pct"] == 80


def test_invalid_targets_and_unrelated_plans_are_rejected(study_data):
    today = date.today()
    for target in (today, today - timedelta(days=1), today + timedelta(days=366), "bad-date"):
        with pytest.raises(ValueError):
            scheduler.build_catchup_plan(COURSE, MODULE, target)
    for budget in (0, -2, True, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="weekly_hours_budget"):
            scheduler.build_catchup_plan(COURSE, MODULE, today + timedelta(days=7), budget)
    with pytest.raises(KeyError, match="Unknown study plan"):
        scheduler.rebalance_plan("missing", study_data)
    legacy = metrics_store.save_study_plan(COURSE, {"steps": []}, db_path=study_data)
    with pytest.raises(ValueError, match="not a catch-up plan"):
        scheduler.rebalance_plan(legacy["id"], study_data)
    assert metrics_store.list_study_plans(COURSE, db_path=study_data) == [legacy]


def test_numbered_foundation_preserves_syllabus_section_assignment(monkeypatch, tmp_path):
    package = {"units": [{"number": str(n), "title": f"Unit {n}", "sections": [
        {"number": f"{n}.1", "title": f"Section {n}"}]} for n in range(3)]}
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    read_guide = practice.guide
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: read_guide(course, package=package))
    plan = scheduler.build_catchup_plan(COURSE, MODULE, date.today() + timedelta(days=3))
    units = {unit["unit_id"]: unit["section_ids"] for week in plan["weeks"] for unit in week["units"]}
    assert units == {"u1": ["s-1-1"], "u2": ["s-2-1"]}
