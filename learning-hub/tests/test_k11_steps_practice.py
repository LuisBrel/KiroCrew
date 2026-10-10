"""R17 K11 (gap G6): exam-sheet step practice, a faded worked example (backend and routes).

practice.start_steps(course, section_id) starts one pass of the section's worked example (the one
explainer.section_steps walks: the shared step extraction, K8's ordered_steps). The pass shows the
first steps and asks for the last ``fade`` of them; practice.answer_step(set_id, card_id, grade)
grades ONE step (a card review filed under the steps set) and, after the last asked step, closes the
pass: every step right asks one more next time, a miss gives one back (never below one, never above
all). The worked example is the bundled math-analysis package's own, read only.
"""
from __future__ import annotations

import pathlib
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import explainer  # noqa: E402
import practice  # noqa: E402
import study_timer  # noqa: E402
import tutor_routes  # noqa: E402

COURSE = "math-analysis"
SECTION = "s-1-2"


@pytest.fixture
def data(monkeypatch, tmp_path):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    return root


def cards(start):
    return [i["card_id"] for i in start["set"]["items"]]


def run_pass(start, grades):
    """Answer the asked steps of one started pass in order; returns the last answer."""
    out = None
    for card, grade in zip(start["asked"], grades):
        out = practice.answer_step(start["set"]["set_id"], card, grade)
    return out


def test_g6_backend_fade_rises_after_a_clean_pass_and_falls_after_a_miss(data):
    first = practice.start_steps(COURSE, SECTION)
    spec = explainer.section_steps(COURSE, SECTION)
    n = len(spec["steps"])
    assert first["status"] == "ready" and n >= 3
    assert [i["item_id"] for i in first["set"]["items"]] == [s["pointer"] for s in spec["steps"]]  # K8's extraction, reused
    assert [(i["work"], i["format"], i["reason"]) for i in first["set"]["items"]] == \
        [(s["work"], s["format"], s["reason"]) for s in spec["steps"]]
    assert all(i["answer"] == (f"${i['work']}$" if i["format"] == "math" else i["work"]) and i["prompt"].startswith(f"Write step {i['n']} ")
               for i in first["set"]["items"])                              # readable on its own (session pack)
    assert first["fade"] == {"asked": 1, "shown": n - 1, "total": n, "passes": 0, "misses": 0}
    assert first["asked"] == cards(first)[-1:]
    out = run_pass(first, ["good"])
    assert out["status"] == "reviewed" and out["pass"]["done"] is True and out["pass"]["result"] == "pass"
    assert out["pass"]["next"] == {"asked": 2, "shown": n - 2, "total": n}

    second = practice.start_steps(COURSE, SECTION)
    assert second["set"]["set_id"] == first["set"]["set_id"]                 # the same set, kept once
    assert second["asked"] == cards(second)[-2:]
    mid = practice.answer_step(second["set"]["set_id"], second["asked"][0], "again")
    assert mid["pass"] == {"done": False, "left": 1}
    end = practice.answer_step(second["set"]["set_id"], second["asked"][1], "good")
    assert end["pass"]["result"] == "miss" and end["pass"]["next"]["asked"] == 1

    third = practice.start_steps(COURSE, SECTION)
    assert third["asked"] == cards(third)[-1:]
    assert third["fade"]["passes"] == 1 and third["fade"]["misses"] == 1


def test_g6_a_fully_faded_example_stays_fully_faded_and_is_solved(data):
    start = practice.start_steps(COURSE, SECTION)
    n = start["fade"]["total"]
    for asked in range(1, n + 1):
        start = practice.start_steps(COURSE, SECTION)
        assert len(start["asked"]) == asked and start["fade"]["shown"] == n - asked
        out = run_pass(start, ["good"] * asked)
    assert out["pass"]["solved"] is True and out["pass"]["next"]["asked"] == n
    again = practice.start_steps(COURSE, SECTION)
    assert again["asked"] == cards(again) and again["fade"]["shown"] == 0
    out = run_pass(again, ["good"] * (n - 1) + ["partial"])                   # Partly is not right yet
    assert out["pass"]["result"] == "miss" and out["pass"]["next"]["asked"] == n - 1


def test_g6_steps_are_answered_in_order_and_only_in_an_open_pass(data):
    start = practice.start_steps(COURSE, SECTION)
    set_id, ids = start["set"]["set_id"], cards(start)
    with pytest.raises(ValueError, match="not the next step"):
        practice.answer_step(set_id, ids[0], "good")                         # a shown step is not asked
    run_pass(start, ["good"])
    with pytest.raises(ValueError, match="Start"):
        practice.answer_step(set_id, ids[-1], "good")                        # the pass is closed
    second = practice.start_steps(COURSE, SECTION)
    with pytest.raises(ValueError, match="not the next step"):
        practice.answer_step(set_id, second["asked"][1], "good")              # one step at a time, in order
    with pytest.raises(KeyError):
        practice.answer_step("ps-" + "0" * 20, ids[-1], "good")
    with pytest.raises(ValueError):
        practice.answer_step(set_id, ids[-1], "brilliant")
    quiz = practice.save_set(COURSE, f"section:{SECTION}", "quiz")["set"]
    with pytest.raises(ValueError, match="not a step practice"):
        practice.answer_step(quiz["set_id"], quiz["items"][0]["card_id"], "good")


def test_g6_step_reviews_are_kept_apart_from_quizzes_flashcards_and_mixed_practice(data):
    start = practice.start_steps(COURSE, SECTION)
    run_pass(start, ["again"])
    event = practice.card_events(COURSE)[-1]
    assert (event["kind"], event["scope"], event["set_id"]) == ("steps", "steps", start["set"]["set_id"])
    assert event["item_id"] == start["set"]["items"][-1]["item_id"] and event["topic_id"] == "section-1.2"
    assert practice.card_states(COURSE)[start["asked"][0]]["lapses"] == 1          # graded per step (SM-2)
    step_cards = set(cards(start))
    deck = practice.deck_index(COURSE)
    assert not step_cards & (deck["quiz"]["cards"] | deck["flashcards"]["cards"])   # never a session-pack duplicate
    assert practice.topic_summary(COURSE, kind="quiz") == {} and practice.topic_summary(COURSE, kind="flashcards") == {}
    pool = practice._mix_pool(COURSE, practice.guide(COURSE))
    assert not step_cards & {i["card_id"] for row in pool.values() for i in row["items"]}
    listed = [s for s in practice.list_sets(COURSE)["sets"] if s["scope"] == "steps"]
    assert len(listed) == 1 and listed[0]["kind"] == "steps"


def test_g6_no_worked_example_answers_no_example_and_saves_nothing(data, monkeypatch):
    monkeypatch.setattr(explainer, "section_steps", lambda *a, **k: {"source": "procedure", "steps": [{"n": 1}] * 3})
    assert practice.start_steps(COURSE, SECTION)["status"] == "no-example"
    monkeypatch.setattr(explainer, "section_steps", lambda *a, **k: None)
    assert practice.start_steps(COURSE, SECTION) == {"status": "no-example", "set": None, "section_id": SECTION}
    assert practice.list_sets(COURSE)["sets"] == []


def test_g6_routes(data):
    start = tutor_routes.dispatch_tutor(None, "POST", ["practice", "steps"], {"course_id": COURSE, "section_id": SECTION}, None)
    assert start["status"] == "ready"
    out = tutor_routes.dispatch_tutor(None, "POST", ["practice", "steps", start["set"]["set_id"], "answer"],
                                      {"card_id": start["asked"][0], "grade": "good"}, None)
    assert out["pass"]["done"] is True
    for body in ({"course_id": COURSE}, {"course_id": COURSE, "section_id": SECTION, "n": 3},
                 {"course_id": "nope", "section_id": SECTION}, {"course_id": COURSE, "section_id": "../x"}):
        with pytest.raises(ValueError):
            tutor_routes.dispatch_tutor(None, "POST", ["practice", "steps"], body, None)
    with pytest.raises(ValueError):
        tutor_routes.dispatch_tutor(None, "POST", ["practice", "steps"], {"course_id": COURSE, "section_id": "s-99-9"}, None)
    with pytest.raises(KeyError):
        tutor_routes.dispatch_tutor(None, "GET", ["practice", "steps"], None, None)
    with pytest.raises(KeyError):
        tutor_routes.dispatch_tutor(None, "POST", ["practice", "steps", start["set"]["set_id"], "skip"], {}, None)
    with pytest.raises(ValueError):
        tutor_routes.dispatch_tutor(None, "POST", ["practice", "steps", start["set"]["set_id"], "answer"],
                                    {"card_id": start["asked"][0], "grade": "good", "extra": 1}, None)
