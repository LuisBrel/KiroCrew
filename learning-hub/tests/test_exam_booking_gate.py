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


@pytest.mark.parametrize("foundation_id", ["unit-0-foundations", " unit-0-foundations ", "UNIT-0-FOUNDATIONS", "u0", "Unit 0"])
def test_foundations_are_excluded_even_from_saved_practice(monkeypatch, foundation_id):
    foundation = {"id": foundation_id, "title": "Foundations", "quiz": [],
                  "sections": [{"id": "P0.1", "quiz": []}]}
    syllabus = {"id": "u1", "title": "Unit 1", "quiz": [], "sections": [{"id": "s-1-1", "quiz": []}]}
    monkeypatch.setattr(practice, "guide", lambda course: {"units": [foundation, syllabus]})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    monkeypatch.setattr(practice, "card_states", lambda course: {"reviewed": {"unit_id": foundation_id}})
    monkeypatch.setattr(practice, "list_sets", lambda course: {"sets": [{"kind": "quiz", "scope": f"unit:{foundation_id}", "items": [{"card_id": "saved"}]}]})
    monkeypatch.setattr(study_done, "read_course", lambda course: [])
    assert [u["unit_id"] for u in pz_readiness.unit_readiness(COURSE)["units"]] == ["u1"]
    assert pz_readiness.guide_section_progress(COURSE)[0] == {"u1": {"s-1-1"}}


def test_numbered_zero_contract_is_excluded_from_booking_coverage(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    package = {"units": [{"number": "0", "title": "Foundation", "sections": [
        {"number": "0.1", "title": "Foundation section"}]}]}
    read_guide = practice.guide
    index = read_guide(COURSE, package=package)
    assert index["units"][0]["id"] == "u1"
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: index)
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    gate = pz_readiness.evaluate_exam_booking_gate(COURSE)
    assert gate["criteria"]["sections_completed"]["total"] == 0
    assert pz_readiness.unit_readiness(COURSE)["units"] == []


def test_numbered_foundation_does_not_exclude_exam_prep_unit_one(monkeypatch):
    monkeypatch.setattr(practice, "guide", lambda course: {"units": [
        {"id": "u1", "number": "0", "sections": [{"id": "foundation"}]},
        {"id": "u2", "number": "1", "sections": []},
    ]})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": [
        {"unit_id": "Unit 1", "title": "Exam Unit 1"}]})
    monkeypatch.setattr(practice, "card_states", lambda course: {"card": {"unit_id": "Unit 1", "last_grade": 4}})
    monkeypatch.setattr(practice, "list_sets", lambda course: {"sets": []})
    rows = pz_readiness.unit_readiness(COURSE, min_questions=1)["units"]
    unit = next(row for row in rows if row["unit_id"] == "u1")
    assert unit["title"] == "Exam Unit 1"
    assert unit["answered_count"] == 1 and unit["status"] == "READY_FOR_PZ"


def test_numbered_foundation_saved_quizzes_do_not_count_for_exam_unit_one(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    items = [{"item_id": f"/foundation/{i}", "prompt": f"Question {i}?", "answer": f"Answer {i}"}
             for i in range(6)]
    guide = {"state": "ready", "course_quiz": [], "course_cards": [], "units": [{"id": "u1", "number": "0", "title": "Foundations", "topic_id": "foundation",
             "quiz": [], "cards": [], "sections": [{"id": "P0.1", "number": "0.1", "title": "Foundation", "topic_id": "foundation", "quiz": items, "cards": []}]}]}
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: guide)
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": [
        {"unit_id": "Unit 1", "title": "Exam Unit 1"}]})
    saved = practice.save_set(COURSE, "unit:u1", "quiz", now=NOW)["set"]
    assert len(saved["items"]) == 6
    for item in saved["items"]:
        practice.review(item["card_id"], 4, set_id=saved["set_id"], now=NOW)
    unit = pz_readiness.unit_readiness(COURSE)["units"][0]
    assert unit["unit_id"] == "u1" and unit["status"] == "NOT_STARTED"
    assert unit["answered_count"] == 0
    assert pz_readiness.evaluate_exam_booking_gate(COURSE)["ready_to_book"] is False


def test_numbered_foundation_sets_do_not_credit_syllabus_unit(monkeypatch):
    units = [{"id": "u1", "number": "0", "sections": [{"id": "P0.1", "quiz": [{"card_id": f"f{i}"} for i in range(6)]}]},
             {"id": "u2", "number": "1", "sections": [{"id": "s-1-1"}]}]
    monkeypatch.setattr(practice, "guide", lambda course: {"units": units})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": [{"unit_id": "Unit 1"}]})
    sets = [{"kind": "quiz", "scope": "unit:u1", "items": [{"card_id": f"f{i}"} for i in range(6)]}]
    states = {f"f{i}": {"last_grade": 4, "unit_id": "u1"} for i in range(6)}
    monkeypatch.setattr(practice, "list_sets", lambda course: {"sets": sets})
    monkeypatch.setattr(practice, "card_states", lambda course: states)
    assert pz_readiness.unit_readiness(COURSE)["units"][0]["status"] == "NOT_STARTED"
    sets.append({"kind": "quiz", "scope": "unit:u2", "items": [{"card_id": f"s{i}"} for i in range(6)]})
    states.update({f"s{i}": {"last_grade": 4, "unit_id": "u2"} for i in range(6)})
    rows = pz_readiness.unit_readiness(COURSE)["units"]
    assert len(rows) == 1 and rows[0]["unit_id"] == "u1" and rows[0]["status"] == "READY_FOR_PZ"


def test_mixed_set_preserves_syllabus_readiness(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    package = {"unit0": {"topics": [{"id": "P0.1", "title": "Foundation", "exercises": [
        {"question": "Foundation question?", "answer": "Foundation answer."}]}]},
        "units": [{"number": "1", "title": "Unit 1", "sections": [{"number": "1.1", "title": "Syllabus",
        "practice_problems": [{"question": f"Question {i}?", "answer": f"Answer {i}."} for i in range(6)]}]}]}
    read_guide = practice.guide
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: read_guide(course, package=package))
    for scope in ("section:P0.1", "section:s-1-1"):
        saved = practice.save_set(COURSE, scope, "quiz", now=NOW)["set"]
        for item in saved["items"]:
            practice.review(item["card_id"], 4, set_id=saved["set_id"], now=NOW)
    before, = pz_readiness.unit_readiness(COURSE)["units"]
    assert before["answered_count"] == 6 and before["status"] == "READY_FOR_PZ"
    mixed = practice.mixed_set(COURSE, now=NOW)["set"]
    assert mixed and any(item["section_id"] == "P0.1" for item in mixed["items"])
    assert any(item["section_id"] == "s-1-1" for item in mixed["items"])
    after, = pz_readiness.unit_readiness(COURSE)["units"]
    assert after["answered_count"] == 6 and after["status"] == "READY_FOR_PZ"


def test_numbered_foundation_does_not_hide_exam_bank_unit_one(monkeypatch):
    monkeypatch.setattr(practice, "guide", lambda course: {"units": [
        {"id": "u1", "number": "0", "sections": [{"id": "P0.1", "quiz": []}]},
        {"id": "u2", "number": "1", "sections": []}]})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": [{"unit_id": "u1"}]})
    items = [{"card_id": f"exam{i}", "unit_id": "u1"} for i in range(6)]
    monkeypatch.setattr(practice, "list_sets", lambda course: {"sets": [{"kind": "quiz", "scope": "unit:u1", "items": items}]})
    monkeypatch.setattr(practice, "card_states", lambda course: {item["card_id"]: {"unit_id": "u1", "last_grade": 4} for item in items})
    row, = pz_readiness.unit_readiness(COURSE)["units"]
    assert row["unit_id"] == "u1" and row["answered_count"] == 6 and row["status"] == "READY_FOR_PZ"


def test_foundation_review_scope_and_bank_card_authority(monkeypatch):
    monkeypatch.setattr(practice, "guide", lambda course: {"units": [
        {"id": "u1", "number": "0", "sections": [{"id": "P0.1"}]},
        {"id": "u2", "number": "1", "sections": [{"id": "s-1-1", "quiz": [{"card_id": "bank"}]}]}]})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": [{"unit_id": "u2"}]})
    monkeypatch.setattr(practice, "list_sets", lambda course: {"sets": [
        {"kind": "quiz", "scope": "course", "items": [
            {"card_id": "bank", "unit_id": "u2", "section_id": "s-1-1"},
            {"card_id": "bank-one", "unit_id": "u1"}]}]})
    monkeypatch.setattr(practice, "card_states", lambda course: {
        "foundation": {"unit_id": "u1", "scope": "section:P0.1", "last_grade": 4},
        "bank": {"unit_id": "u2", "last_grade": 4},
        "bank-one": {"unit_id": "u1", "last_grade": 4}})
    rows = {r["unit_id"]: r for r in pz_readiness.unit_readiness(COURSE)["units"]}
    assert rows["u1"]["pool_count"] == rows["u1"]["answered_count"] == 1
    assert rows["u2"]["pool_count"] == rows["u2"]["answered_count"] == 1


def test_numbered_foundation_tutor_set_and_tagged_events_are_excluded(monkeypatch):
    monkeypatch.setattr(practice, "guide", lambda course: {"units": [
        {"id": "u1", "number": "0", "topic_id": "foundation-topic", "sections": []},
        {"id": "u2", "number": "1", "sections": []}]})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": []})
    monkeypatch.setattr(practice, "list_sets", lambda course: {"sets": [
        {"kind": "quiz", "scope": "unit:u1", "source": "tutor", "items": [{"card_id": "tutor", "unit_id": "u1"}]}]})
    monkeypatch.setattr(practice, "card_states", lambda course: {
        "tutor": {"unit_id": "u1", "last_grade": 4},
        "tagged": {"unit_id": "u1", "topic_id": "foundation-topic", "last_grade": 4},
        "zero": {"unit_id": "u0", "last_grade": 4}})
    row, = pz_readiness.unit_readiness(COURSE)["units"]
    assert row["pool_count"] == row["answered_count"] == 0


def test_exam_bank_unit_two_is_not_remapped_to_shifted_guide_unit(monkeypatch):
    monkeypatch.setattr(practice, "guide", lambda course: {"units": [
        {"id": "u1", "number": "0", "sections": []},
        {"id": "u2", "number": "1", "sections": [{"id": "s-1-1", "quiz": [{"card_id": "guide"}]}]}]})
    monkeypatch.setattr(practice, "get_exam_prep_overview", lambda course: {"units": [{"unit_id": "u2"}]})
    monkeypatch.setattr(practice, "list_sets", lambda course: {"sets": [
        {"kind": "quiz", "scope": "unit:u2", "items": [{"card_id": "bank-set", "unit_id": "u2"}]}]})
    monkeypatch.setattr(practice, "card_states", lambda course: {
        "guide": {"unit_id": "u2", "last_grade": 4},
        "bank-set": {"unit_id": "u2", "last_grade": 4},
        "bank-event": {"unit_id": "u2", "last_grade": 4}})
    rows = {row["unit_id"]: row for row in pz_readiness.unit_readiness(COURSE)["units"]}
    assert rows["u1"]["answered_count"] == 1
    assert rows["u2"]["answered_count"] == 2
