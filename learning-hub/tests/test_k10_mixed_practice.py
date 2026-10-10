"""R17 K10 G3: interleaved mixed practice (practice.mixed_set, POST /practice/mixed).

One round draws quiz items across the topics the learner has already practised on their own
(learning-protocol/skills/spaced-repetition-planner/references/interleaving-policy.md), leans on the
weak ones (tutor_engine weak scores plus due reviews) and never puts two items of one topic next to
each other. The round is saved as a ``mix`` set, so every answer is filed under it (the K5 B8 rule).
"""
import pathlib
import sys
from datetime import datetime, timedelta, timezone

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import practice  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402

COURSE = "statistics"   # an inline package below: the real course guide is not read for the pool
NOW = datetime(2026, 10, 4, 9, 0, tzinfo=timezone.utc)
SECTIONS = (("1.1", "Limits"), ("1.2", "Derivatives"), ("1.3", "Integrals"))


def _questions(title, n=6):
    return [{"question": f"{title} question {i}: which rule applies here?", "answer": f"{title} answer {i}."}
            for i in range(1, n + 1)]


PKG = {"units": [{"number": "1", "title": "Calculus", "sections": [
    {"number": num, "title": title, "recall_questions": _questions(title)} for num, title in SECTIONS]}]}


@pytest.fixture
def data(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    return tmp_path / "data"


def _blocked_practice(sections):
    """Save each section's quiz and answer some of it (blocked practice); Limits is missed 3 times."""
    sets = {}
    for num, _ in SECTIONS:
        sid = "s-" + num.replace(".", "-")
        sets[num] = practice.save_set(COURSE, f"section:{sid}", "quiz", package=PKG, now=NOW - timedelta(days=3))["set"]
    for num in sections:
        quiz = sets[num]
        grades = (1, 1, 1) if num == "1.1" else (4, 4)
        for item, grade in zip(quiz["items"], grades):
            practice.review(item["card_id"], grade, set_id=quiz["set_id"], now=NOW - timedelta(days=2))
    return sets


def test_g3_mixed_set_interleaves_topics_and_leans_on_weak_ones(data):
    _blocked_practice(("1.1", "1.2", "1.3"))
    out = practice.mixed_set(COURSE, 12, NOW, package=PKG)
    assert out["status"] == "saved", out
    mix = out["set"]
    assert (mix["scope"], mix["kind"], mix["title"]) == ("mix", "quiz", "Mixed practice")
    topics = [item["topic_id"] for item in mix["items"]]
    assert len(topics) == 12
    assert len(set(topics)) >= 3, topics
    assert [pair for pair in zip(topics, topics[1:]) if pair[0] == pair[1]] == [], topics
    assert topics.count("section-1.1") / len(topics) >= 0.4, topics          # the weak topic leads
    assert len({item["card_id"] for item in mix["items"]}) == 12                # one item per card
    assert all(item.get("topic_title") for item in mix["items"])               # the tag the quiz shows
    # Deterministic: the same evidence draws the same round (no random variety).
    again = practice.mixed_set(COURSE, 12, NOW, package=PKG)
    assert (again["status"], again["set"]["set_id"]) == ("already-saved", mix["set_id"])
    # Each answer is filed under the mixed set and counts as a quiz answer of the item's own topic (B8).
    before = len(practice.card_events(COURSE))
    for item in mix["items"]:
        practice.review(item["card_id"], 4, set_id=mix["set_id"], now=NOW)
    events = practice.card_events(COURSE)[before:]
    assert {e["set_id"] for e in events} == {mix["set_id"]}
    assert {(e["kind"], e["scope"]) for e in events} == {("quiz", "mix")}
    assert [e["topic_id"] for e in events] == topics


def test_g3_mixed_practice_waits_until_two_topics_were_practised_on_their_own(data):
    _blocked_practice(("1.1",))
    out = practice.mixed_set(COURSE, 12, NOW, package=PKG)
    assert (out["status"], out["set"], out["practised_topics"]) == ("not-enough-practice", None, 1)
    assert [s for s in practice.list_sets(COURSE)["sets"] if s["scope"] == "mix"] == []


def test_g3_the_mixed_route_takes_a_course_and_validates_its_body(data):
    out = server.dispatch(None, "POST", "/api/practice/mixed", {"course_id": "math-analysis"})
    assert out["status"] == "not-enough-practice" and out["set"] is None
    for bad in ({}, {"course_id": "nope"}, {"course_id": "math-analysis", "n": 2},
                {"course_id": "math-analysis", "n": True}, {"course_id": "math-analysis", "size": 12}):
        with pytest.raises(ValueError):
            server.dispatch(None, "POST", "/api/practice/mixed", bad)
    with pytest.raises(KeyError):
        server.dispatch(None, "GET", "/api/practice/mixed", None)
