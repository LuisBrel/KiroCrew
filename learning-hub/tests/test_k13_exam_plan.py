"""R17 K13 G8: the exam-date planner (backend/plan.py, GET/POST /practice/plan/<course_id>).

The learner sets an exam date per course and gets a daily plan from today to the exam day: the units
still to cover, spread evenly, then review-only days before the exam, plus the reviews the spaced-
repetition schedule (practice.sm2, through practice.due_forecast) puts on each day. Cards already
overdue are reviewed today and shown as the overdue load. A day whose minutes pass the daily budget
(the weekly target / 7 from study_timer prefs, else a stated default) is flagged as overloaded.

Not the session-folders planner of mcp/conductor.py: nothing here touches it.
"""
import pathlib
import sys
from datetime import date, datetime, timedelta, timezone

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import practice  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402

COURSE = "statistics"   # an inline package below: the real course guide is not read
NOW = datetime(2026, 10, 4, 12, 0, tzinfo=timezone.utc)   # noon UTC: the same local date in Europe and the US
TODAY = NOW.astimezone().date()


def _unit(n, sections=2):
    return {"number": str(n), "title": f"Unit {n} topic", "sections": [
        {"number": f"{n}.{s}", "title": f"Section {n}.{s}",
         "recall_questions": [{"question": f"Question {n}.{s}.{q}: what is it?", "answer": f"Answer {n}.{s}.{q}."}
                              for q in (1, 2)]}
        for s in range(1, sections + 1)]}


PKG = {"units": [_unit(n) for n in range(1, 8)]}      # 7 units of 2 sections


@pytest.fixture
def data(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    return tmp_path / "data"


def _plan():
    import plan  # noqa: PLC0415 -- imported here so the red run fails per test, not at collection
    return plan


def _practise_unit_one(when):
    """Unit 1 covered: one answer in each of its two sections, `when` (grade 4 -> due a day later)."""
    for sid in ("s-1-1", "s-1-2"):
        quiz = practice.save_set(COURSE, f"section:{sid}", "quiz", package=PKG, now=when)["set"]
        practice.review(quiz["items"][0]["card_id"], 4, set_id=quiz["set_id"], now=when)


def test_g8_plan_spreads_remaining_units_before_the_exam(data):
    plan = _plan()
    _practise_unit_one(NOW - timedelta(days=10))          # two cards, due nine days ago: the overdue load
    exam = TODAY + timedelta(days=12)
    saved = plan.set_exam_date(COURSE, exam.isoformat(), now=NOW)
    assert saved["exam_date"] == exam.isoformat()
    out = plan.build(COURSE, now=NOW, package=PKG)
    assert out["status"] == "ready", out
    assert (out["exam_date"], out["today"], out["days_left"]) == (exam.isoformat(), TODAY.isoformat(), 12)
    assert (out["units"]["total"], out["units"]["left"]) == (7, 6)
    days = out["days"]
    assert [d["date"] for d in days] == [(TODAY + timedelta(days=i)).isoformat() for i in range(13)]   # today .. exam day
    # One unit every 2 days, in guide order, starting today.
    learn = {d["offset"]: [u["unit_id"] for u in d["new_units"]] for d in days if d["new_units"]}
    assert learn == {0: ["u2"], 2: ["u3"], 4: ["u4"], 6: ["u5"], 8: ["u6"], 10: ["u7"]}, learn
    assert out["spacing_days"] == 2
    # The last 2 days (the eve and the exam day) are review only.
    assert [d["offset"] for d in days if d["review_only"]] == [11, 12]
    assert days[-1]["exam_day"] is True and not any(d["exam_day"] for d in days[:-1])
    # The overdue load is shown, and today's reviews include it.
    assert out["overdue"]["cards"] == 2
    assert days[0]["overdue"] == 2 and days[0]["reviews"] >= 2
    assert all(d["overdue"] == 0 for d in days[1:])
    # The units learned in the plan come back as reviews (SM-2: a day later, then three days after that).
    assert days[1]["reviews"] >= 4 and days[3]["reviews"] >= 4, [d["reviews"] for d in days]
    first = days[0]["new_units"][0]
    assert (first["title"], first["sections_left"], first["first_section"]["id"]) == ("Unit 2 topic", 2, "s-2-1")
    # A past exam date is refused (the server answers 400 for a ValueError) and changes nothing.
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    with pytest.raises(ValueError, match="past"):
        server.dispatch(None, "POST", f"/api/practice/plan/{COURSE}", {"exam_date": yesterday})
    assert plan.exam_date(COURSE) == exam.isoformat()


def test_g8_a_day_over_the_daily_budget_is_flagged(data):
    plan = _plan()
    study_timer.write_prefs(payload={"weekly_goal_minutes": 210, "plan_minutes_per_topic": 30})   # 30 min a day
    plan.set_exam_date(COURSE, (TODAY + timedelta(days=4)).isoformat(), now=NOW)
    out = plan.build(COURSE, now=NOW, package=PKG)
    assert (out["budget"]["minutes"], out["budget"]["source"]) == (30, "weekly-target")
    assert (out["section_minutes"]["minutes"], out["section_minutes"]["source"]) == (30, "plan")
    # 7 units in 3 learning days (5 days, 2 of review): more than one unit a day, every learning day overflows.
    assert out["crowded"] is True
    learning = [d for d in out["days"] if d["new_units"]]
    assert sum(len(d["new_units"]) for d in learning) == 7 and all(d["over"] for d in learning)
    assert all(d["minutes"] > 30 for d in learning)
    assert out["overload"]["count"] == len([d for d in out["days"] if d["over"]]) >= 3
    worst = out["overload"]["worst"]
    assert worst["minutes"] == max(d["minutes"] for d in out["days"]) and worst["date"] in [d["date"] for d in learning]


def test_g8_no_date_cleared_date_and_a_passed_exam_are_states_not_errors(data):
    plan = _plan()
    out = plan.build(COURSE, now=NOW, package=PKG)
    assert (out["status"], out["exam_date"], out["days"]) == ("no-exam-date", None, [])
    plan.set_exam_date(COURSE, TODAY.isoformat(), now=NOW)                       # the exam is today: allowed
    today = plan.build(COURSE, now=NOW, package=PKG)
    assert today["status"] == "ready" and len(today["days"]) == 1 and today["days"][0]["exam_day"] is True
    later = NOW + timedelta(days=3)                                              # three days after the exam
    passed = plan.build(COURSE, now=later, package=PKG)
    assert (passed["status"], passed["exam_date"], passed["days"]) == ("exam-passed", TODAY.isoformat(), [])
    cleared = plan.set_exam_date(COURSE, None, now=NOW)
    assert cleared["exam_date"] is None and plan.exam_date(COURSE) is None


def test_g8_the_plan_route_binds_the_course_and_validates_its_body(data):
    path = "/api/practice/plan/math-analysis"
    assert server.dispatch(None, "GET", path, None)["status"] == "no-exam-date"
    exam = (date.today() + timedelta(days=20)).isoformat()
    out = server.dispatch(None, "POST", path, {"exam_date": exam})
    assert (out["status"], out["exam_date"], out["saved"]) == ("ready", exam, "set")
    assert len(out["days"]) == 21 and out["units"]["total"] >= 1
    assert server.dispatch(None, "GET", path, None)["exam_date"] == exam
    assert server.dispatch(None, "POST", path, {"exam_date": None})["saved"] == "cleared"
    too_far = (date.today() + timedelta(days=400)).isoformat()
    for bad in ({}, {"exam_date": "2026-13-01"}, {"exam_date": "16/10/2026"}, {"exam_date": 20261016},
                {"exam_date": too_far}, {"exam_date": exam, "course_id": "german"}):
        with pytest.raises(ValueError):
            server.dispatch(None, "POST", path, bad)
    with pytest.raises(ValueError):
        server.dispatch(None, "GET", "/api/practice/plan/nope", None)
    with pytest.raises(ValueError):
        server.dispatch(None, "GET", path + "?days=3", None)
    with pytest.raises(KeyError):
        server.dispatch(None, "GET", "/api/practice/plan", None)


def test_g8_due_forecast_replays_sm2_and_does_not_count_new_cards(data):
    _practise_unit_one(NOW - timedelta(days=10))
    out = practice.due_forecast(COURSE, 5, now=NOW)
    assert out["overdue"] == 2 and out["days"][0] == 2          # both overdue cards today
    # Reviewed today at "good" (reps 1 -> interval 3): due again on day 3, nothing in between.
    assert out["days"] == [2, 0, 0, 2, 0], out
    learned = practice.due_forecast(COURSE, 5, now=NOW, learn={1: ["c-" + "a" * 20, "c-" + "b" * 20]})
    assert learned["days"] == [2, 0, 2, 2, 0], learned          # learned on day 1: due day 2, then day 2 + 3 = 5 (outside)


def test_foundations_do_not_count_as_covered_syllabus(data, monkeypatch):
    plan = _plan()
    original = practice.guide
    def with_foundation(course, **kwargs):
        index = original(course, package=PKG)
        return {**index, "units": [{"id": "unit-0-foundations", "sections": []}] + index["units"]}
    monkeypatch.setattr(practice, "guide", with_foundation)
    plan.set_exam_date(COURSE, (TODAY + timedelta(days=12)).isoformat(), now=NOW)
    result = plan.build(COURSE, now=NOW)
    assert result["units"] == {"total": 7, "left": 7, "covered": 0}


def test_foundations_only_guide_has_no_exam_plan(data):
    plan = _plan()
    plan.set_exam_date(COURSE, (TODAY + timedelta(days=12)).isoformat(), now=NOW)
    package = {"unit0": {"topics": [{"id": "P0.1", "title": "Foundations"}]}}
    result = plan.build(COURSE, now=NOW, package=package)
    assert result["status"] == "not-available"
    assert result["detail"] == "Syllabus units for this course are not available for exam planning yet."


def test_legacy_u0_only_guide_has_no_exam_plan(data, monkeypatch):
    plan = _plan()
    plan.set_exam_date(COURSE, (TODAY + timedelta(days=12)).isoformat(), now=NOW)
    monkeypatch.setattr(practice, "guide", lambda *args, **kwargs: {"state": "ready", "units": [{"id": "u0"}]})
    assert plan.build(COURSE, now=NOW)["status"] == "not-available"


def test_numbered_zero_contract_has_no_exam_plan(data):
    plan = _plan()
    plan.set_exam_date(COURSE, (TODAY + timedelta(days=12)).isoformat(), now=NOW)
    assert plan.build(COURSE, now=NOW, package={"units": [_unit(0)]})["status"] == "not-available"
