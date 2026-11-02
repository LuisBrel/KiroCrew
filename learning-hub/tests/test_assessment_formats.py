"""All six assessment contracts are validated and graded on the server."""
import pathlib
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import assessment  # noqa: E402
import practice  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402

COURSE = "statistics"
PKG = {"units": [{"number": "1", "title": "Learning", "sections": [{
    "number": "1.1", "title": "Core ideas",
    "recall_questions": [{"question": "What is recall?", "answer": "Retrieving an idea without clues."}],
}]}]}


@pytest.fixture
def data(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    return tmp_path / "data"


def items():
    return [
        {"item_id": "a-single", "prompt": "Which is correct?", "answer": "A",
         "assessment": {"type": "single_choice",
                        "options": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}], "correct": 0}},
        {"item_id": "a-multi", "prompt": "Select the right ideas.", "answer": "A and C",
         "assessment": {"type": "multiple_select",
                        "options": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}, {"id": "c", "text": "C"}],
                        "correct": [0, 2]}},
        {"item_id": "a-match", "prompt": "Match the terms.", "answer": "A-alpha; B-beta",
         "assessment": {"type": "matching",
                        "left": [{"id": "l1", "text": "A"}, {"id": "l2", "text": "B"}],
                        "right": [{"id": "r1", "text": "alpha"}, {"id": "r2", "text": "beta"}],
                        "correct": {"l1": "r1", "l2": "r2"}}},
        {"item_id": "a-order", "prompt": "Put the steps in order.", "answer": "1 then 2 then 3",
         "assessment": {"type": "ordering",
                        "steps": [{"id": "s1", "text": "First"}, {"id": "s2", "text": "Second"},
                                  {"id": "s3", "text": "Third"}],
                        "correct_order": ["s1", "s2", "s3"]}},
        {"item_id": "a-number", "prompt": "What is 1/3?", "answer": "0.333",
         "assessment": {"type": "numeric", "target": 1 / 3, "tolerance": 0.001, "unit": ""}},
        {"item_id": "a-open", "prompt": "Explain recall.", "answer": "Retrieve an idea without clues.",
         "assessment": {"type": "open_response",
                        "model_answer": "Retrieve an idea without clues.",
                        "rubric": [{"id": "c1", "label": "Names retrieval", "weight": 2,
                                    "evidence": ["retrieve", "recall"]},
                                   {"id": "c2", "label": "Mentions absence of clues", "weight": 1,
                                    "evidence": ["without clues", "no clue"]}]}},
    ]


def test_save_validates_all_six_contracts(data):
    out = practice.save_set(COURSE, "section:s-1-1", "quiz", items(), source="tutor",
                            package=PKG)
    assert out["status"] == "saved"
    assert [row["assessment"]["type"] for row in out["set"]["items"]] == [
        "single_choice", "multiple_select", "matching", "ordering", "numeric", "open_response"
    ]


def test_the_server_grades_each_contract_and_records_review(data):
    out = practice.save_set(COURSE, "section:s-1-1", "quiz", items(), source="tutor",
                            package=PKG)["set"]
    ids = {row["item_id"]: row["card_id"] for row in out["items"]}
    responses = {
        "a-single": {"choice": 0},
        "a-multi": {"choices": [0, 2]},
        "a-match": {"pairs": {"l1": "r1", "l2": "r2"}},
        "a-order": {"order": ["s1", "s2", "s3"]},
        "a-number": {"value": "33.333%"},
        "a-open": {"text": "Recall means retrieving an idea without clues."},
    }
    for item_id, response in responses.items():
        result = assessment.grade_and_review(COURSE, out["set_id"], ids[item_id], response)
        assert result["score"]["verdict"] == "right", (item_id, result)
        assert result["schedule"]["interval_days"] >= 1
    assert len(practice.card_events(COURSE)) == 6


def test_partial_credit_and_rubric_feedback_are_explicit(data):
    out = practice.save_set(COURSE, "section:s-1-1", "quiz", items(), source="tutor",
                            package=PKG)["set"]
    ids = {row["item_id"]: row["card_id"] for row in out["items"]}
    multi = assessment.grade_and_review(COURSE, out["set_id"], ids["a-multi"], {"choices": [0]})
    assert multi["score"]["verdict"] == "partly"
    assert multi["score"]["earned"] == 1
    over_selected = assessment.grade_and_review(
        COURSE, out["set_id"], ids["a-multi"], {"choices": [0, 1, 2]})
    assert over_selected["score"]["earned"] == 1
    assert over_selected["score"]["verdict"] == "partly"
    opened = assessment.grade_and_review(COURSE, out["set_id"], ids["a-open"],
                                         {"text": "Recall is retrieval."})
    assert opened["score"]["verdict"] == "partly"
    assert [row["met"] for row in opened["criteria"]] == [True, False]


def test_the_http_route_uses_the_bound_course_and_set(data):
    out = practice.save_set(COURSE, "section:s-1-1", "quiz", items(), source="tutor",
                            package=PKG)["set"]
    card = next(row["card_id"] for row in out["items"] if row["item_id"] == "a-single")
    result = server.dispatch(None, "POST", "/api/practice/assessments/grade", {
        "course_id": COURSE, "set_id": out["set_id"], "card_id": card, "response": {"choice": 0},
    })
    assert result["score"]["verdict"] == "right"
    with pytest.raises(ValueError):
        server.dispatch(None, "POST", "/api/practice/assessments/grade", {
            "course_id": COURSE, "set_id": out["set_id"], "card_id": card,
            "response": {"choice": 0}, "answer_key": "forged",
        })


def test_matching_refuses_a_non_bijection():
    with pytest.raises(ValueError):
        assessment.clean_definition({
            "type": "matching",
            "left": [{"id": "l1", "text": "A"}, {"id": "l2", "text": "B"}],
            "right": [{"id": "r1", "text": "one"}, {"id": "r2", "text": "two"}],
            "correct": {"l1": "r1", "l2": "r1"},
        })
