"""Booking readiness from persisted section, quiz, and timed mock evidence."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import exam
import practice
import pz_readiness
import study_done
import study_timer

COURSE = "statistics"
SECTIONS = ["s-1-1", "s-2-1"]
NOW = datetime(2026, 11, 20, 9, tzinfo=timezone.utc)
FULL_RESPONSE = "A convergent sequence has a finite limit, which its terms approach."
PARTIAL_RESPONSE = "A convergent sequence has a finite limit."


@pytest.fixture
def quizzes(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    package = {"units": [
        {"number": str(unit), "title": f"Unit {unit}", "sections": [
            {"number": f"{unit}.1", "title": f"Topic {unit}", "practice_problems": [
                {"question": f"Explain example {unit}.{item}.", "answer": f"Model explanation {unit}.{item}."}
                for item in range(count)
            ]},
        ]}
        for unit, count in ((1, 5), (2, 6))
    ]}
    read_guide = practice.guide
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: read_guide(course, package=package))
    guide_sets = [practice.save_set(COURSE, f"section:{sid}", "quiz", now=NOW)["set"] for sid in SECTIONS]
    rubric_set = practice.save_set(COURSE, "unit:u1", "quiz", source="tutor", now=NOW, items=[{
        "prompt": "Explain what convergence means for a sequence.", "answer": FULL_RESPONSE,
        "topic_id": guide_sets[0]["items"][0]["topic_id"],
        "assessment": {"type": "open_response", "rubric": [
            {"id": "limit", "label": "Names a finite limit", "weight": 1, "evidence": ["finite limit"]},
            {"id": "approach", "label": "States what the terms approach", "weight": 1, "evidence": ["terms approach"]},
        ]},
    }])["set"]
    return [*guide_sets, rubric_set]


def _record_practice(quizzes, *, misses_in_unit_two=0):
    for pset in quizzes:
        for index, item in enumerate(pset["items"]):
            missed = pset["scope"] == "section:s-2-1" and index < misses_in_unit_two
            practice.review(item["card_id"], 1 if missed else 4, set_id=pset["set_id"], now=NOW)


def _submit_mock(quizzes, *, at=NOW, seconds=45, rubric_response=FULL_RESPONSE):
    items = {item["card_id"]: item for pset in quizzes for item in pset["items"]}
    paper = exam.start(COURSE, len(items), minutes=1, now=at)["exam"]
    assert {row["card_id"] for row in paper["items"]} == set(items)
    answers = {}
    for card, item in items.items():
        response = rubric_response if "assessment" in item else item["answer"]
        if response is not None:
            answers[card] = {"text": response}
    result = exam.submit(paper["exam_id"], answers, now=at + timedelta(seconds=seconds))
    assert result["status"] == "submitted"
    return paper["exam_id"]


def test_sections_and_per_unit_practice_are_independent_requirements(quizzes):
    study_done.set_sections(COURSE, [SECTIONS[0], "unknown-section"], True)
    gate = pz_readiness.evaluate_exam_booking_gate(COURSE)
    assert gate["ready_to_book"] is False
    assert gate["readiness_tier"] == "section_coverage"
    assert gate["criteria"]["sections_completed"] == {"passed": False, "completed": 1, "total": 2}
    assert gate["criteria"]["syntea_pz_avg"]["percent"] is None
    assert len(gate["blocking_reasons"]) == 4

    study_done.set_sections(COURSE, [SECTIONS[1]], True)
    _record_practice(quizzes, misses_in_unit_two=2)
    gate = pz_readiness.evaluate_exam_booking_gate(COURSE)
    assert gate["readiness_tier"] == "pz_practice"
    pz = gate["criteria"]["syntea_pz_avg"]
    assert pz["percent"] > pz["threshold_pct"] == 80
    assert pz["ready_units"] == 1 and pz["total_units"] == 2
    assert pz["passed"] is False


def test_on_time_mock_with_passing_written_rubric_unlocks_booking(quizzes):
    study_done.set_sections(COURSE, SECTIONS, True)
    _record_practice(quizzes)
    gate = pz_readiness.evaluate_exam_booking_gate(COURSE)
    assert gate["readiness_tier"] == "mock_exam"

    exam_id = _submit_mock(quizzes)
    gate = pz_readiness.evaluate_exam_booking_gate(COURSE)
    assert gate["ready_to_book"] is True
    assert gate["readiness_tier"] == "ready_to_book"
    assert gate["blocking_reasons"] == []
    assert all(criterion["passed"] for criterion in gate["criteria"].values())
    assert gate["criteria"]["timed_mock_exam"]["exam_id"] == exam_id
    assert gate["criteria"]["open_ended_rubric_pass"]["exam_id"] == exam_id


def test_latest_on_time_mock_requires_full_rubric_credit(quizzes):
    study_done.set_sections(COURSE, SECTIONS, True)
    _record_practice(quizzes)
    _submit_mock(quizzes)
    latest = _submit_mock(quizzes, at=NOW + timedelta(minutes=5), rubric_response=PARTIAL_RESPONSE)

    gate = pz_readiness.evaluate_exam_booking_gate(COURSE)
    assert gate["ready_to_book"] is False
    assert gate["readiness_tier"] == "open_ended_rubric"
    assert gate["criteria"]["timed_mock_exam"] == {"passed": True, "exam_id": latest}
    assert gate["criteria"]["open_ended_rubric_pass"] == {"passed": False, "exam_id": latest}


def test_mock_submitted_during_grace_does_not_satisfy_timed_gate(quizzes):
    study_done.set_sections(COURSE, SECTIONS, True)
    _record_practice(quizzes)
    _submit_mock(quizzes, seconds=61)

    gate = pz_readiness.evaluate_exam_booking_gate(COURSE)
    assert gate["readiness_tier"] == "mock_exam"
    assert gate["criteria"]["timed_mock_exam"] == {"passed": False, "exam_id": None}
    assert gate["criteria"]["open_ended_rubric_pass"] == {"passed": False, "exam_id": None}
