"""A Syntea-format mock exam (backend/exam.py ``source="syntea"``).

The paper is drawn from the course's imported Syntea exam-prep bank in the shape the import recorded
(``meta.evaluation_and_portfolio.mock_exam_shape_observed``), holds no answer before the hand-in, is
scored in exam points (single choice in full or nothing, a written answer marked "partly" earns half)
and files no practice review, because its questions are not practice-set cards.
"""
import json
import pathlib
import random
import sys
from datetime import datetime, timedelta, timezone

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))

import exam  # noqa: E402
import practice  # noqa: E402
import study_timer  # noqa: E402
import tutor_routes  # noqa: E402

COURSE = "math-analysis"
NOW = datetime(2026, 12, 9, 9, 0, tzinfo=timezone.utc)
PKG = {"units": [
    {"number": "1", "title": "Sequences and Series", "sections": [{"number": "1.1", "title": "Sequences"}]},
    {"number": "2", "title": "Functions", "sections": [{"number": "2.1", "title": "Functions"}]}]}
SHAPE = {"questions_per_exam": 5, "max_points_total": [25],
         "per_exam_type_difficulty_points": {"single_choice/easy/3": 2, "single_choice/hard/3": 1,
                                             "open_question/easy/6": 1, "open_question/hard/10": 1}}


def _mcq(i, unit, score):
    options = [f"Option {i}-{k}" for k in "ABCD"]
    return {"question_id": f"mcq{i:013d}", "question_type": "mcq", "stem": f"Single choice question {i}?",
            "options": options, "correct_answer": options[i % 4], "max_points": 3, "appearance_count": i,
            "difficulty_score": score, "unit_id": f"Unit {unit}", "cycle_id": f"{unit}.1",
            "guide_section_title": "Sequences" if unit == 1 else "Functions"}


def _open(i, unit, points):
    model = f"Model answer number {i}: differentiate, then interpret the sign."
    return {"question_id": f"oeq{i:013d}", "question_type": "open_ended", "stem": f"Open question {i}: explain.",
            "options": [], "correct_answer": model, "max_points": points, "appearance_count": 1,
            "difficulty_score": {6: 0.38, 10: 0.94}[points], "unit_id": f"Unit {unit}", "cycle_id": f"{unit}.1",
            "open_ended_rubric": {"model_answer": model, "what_to_include": ["the rule"]}}


BANK = ([_mcq(i, 1 + i % 2, 0.28) for i in range(1, 7)] + [_mcq(i, 2, 0.84) for i in range(7, 10)]
        + [_open(i, 1, 6) for i in range(10, 13)] + [_open(i, 2, 10) for i in range(13, 15)])
SECRETS = [q["correct_answer"] for q in BANK if q["question_type"] == "open_ended"]  # choices are on screen by design


@pytest.fixture
def bank(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    path = tmp_path / "study_package.json"
    path.write_text(json.dumps(PKG), encoding="utf-8")
    monkeypatch.setattr(practice, "package_path", lambda course, root: path)
    practice.upsert_syntea_course_bank(COURSE, BANK, {"evaluation_and_portfolio": {"mock_exam_shape_observed": SHAPE}})
    return tmp_path


def _start(**kw):
    return exam.start(COURSE, source="syntea", now=NOW, rng=random.Random(3), **kw)


def test_paper_follows_the_recorded_shape_and_hides_answers(bank):
    out = _start()
    assert out["status"] == "started"
    paper = out["exam"]
    assert paper["source"] == "syntea" and paper["title"] == exam.SYNTEA_TITLE
    assert paper["count"] == 5 and paper["max_points"] == 25
    assert paper["time_limit_minutes"] == exam.SYNTEA_DEFAULT_MINUTES
    assert sorted(item["points"] for item in paper["items"]) == [3, 3, 3, 6, 10]
    assert sum(1 for item in paper["items"] if item.get("choices")) == 3
    blob = json.dumps(paper)
    assert not [s for s in SECRETS if s in blob] and '"correct"' not in blob and '"answer"' not in blob


def test_points_tally_partial_marks_and_no_reviews(bank):
    paper = _start()["exam"]
    _, record = exam.find(paper["exam_id"])
    rubric = {i["id"]: i["answer_or_rubric"] for i in record["blueprint"]["items"]}
    answers = {}
    for item in paper["items"]:
        entry = rubric[item["card_id"]]
        answers[item["card_id"]] = {"choice": entry["correct"]} if item.get("choices") else {"text": "my working"}
    result = exam.submit(paper["exam_id"], answers, now=NOW + timedelta(minutes=5))["exam"]["result"]
    assert result["source"] == "syntea"
    assert result["score"]["points_max"] == 25 and result["score"]["points_earned"] == 9.0  # three right choices
    assert result["score"]["to_mark"] == 2
    open_items = [i for i in result["items"] if i["verdict"] == "to-mark"]
    assert all(i["answer"].startswith("Model answer") for i in open_items)  # the model answer shows after hand-in
    six = next(i for i in open_items if i["points"] == 6)
    ten = next(i for i in open_items if i["points"] == 10)
    exam.mark(paper["exam_id"], six["card_id"], "partly", now=NOW + timedelta(minutes=6))
    result = exam.mark(paper["exam_id"], ten["card_id"], "right", now=NOW + timedelta(minutes=7))["exam"]["result"]
    assert result["score"]["points_earned"] == 9.0 + 3.0 + 10.0
    assert sum(u["points_max"] for u in result["units"]) == 25
    assert {u["title"] for u in result["units"]} <= {"Sequences and Series", "Functions"}
    assert practice.card_events(COURSE) == []


def test_recent_questions_are_used_last(bank):
    first = {i["card_id"] for i in _start()["exam"]["items"]}
    exam.submit(next(iter(exam._read(COURSE)["exams"])), {}, now=NOW + timedelta(minutes=1))
    second = {i["card_id"] for i in exam.start(COURSE, source="syntea", now=NOW + timedelta(minutes=2),
                                               rng=random.Random(4))["exam"]["items"]}
    # Every slot has at least one question not on the first paper, so nothing repeats.
    assert not first & second


def test_without_a_bank_nothing_is_saved(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    assert exam.start(COURSE, source="syntea", now=NOW) == {"status": "no-syntea-bank", "exam": None}
    assert exam._read(COURSE)["exams"] == {}


def test_default_shape_when_none_was_recorded():
    assert exam._syntea_shape({}) == exam.SYNTEA_DEFAULT_SHAPE
    assert sum(c for _, _, c in exam.SYNTEA_DEFAULT_SHAPE) == 20


def test_route_accepts_source_and_rejects_others(bank):
    out = tutor_routes.dispatch_tutor(None, "POST", ["practice", "exam"],
                                      {"course_id": COURSE, "source": "syntea", "minutes": 45}, "")
    assert out["status"] == "started" and out["exam"]["time_limit_minutes"] == 45
    with pytest.raises(ValueError):
        tutor_routes.dispatch_tutor(None, "POST", ["practice", "exam"], {"course_id": COURSE, "source": "other"}, "")
    with pytest.raises(ValueError):
        exam.start(COURSE, source="syntea", handoff=("slot", "sg", 1))
