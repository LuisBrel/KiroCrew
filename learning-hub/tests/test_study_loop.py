"""The five-phase Study Loop is persisted and its transitions are server-guarded."""
import pathlib
import sys
from datetime import datetime, timedelta, timezone

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import practice  # noqa: E402
import study_loop  # noqa: E402
import study_timer  # noqa: E402

COURSE = "statistics"
NOW = datetime(2026, 10, 31, 12, 0, tzinfo=timezone.utc)
PKG = {"units": [{"number": "1", "title": "One", "sections": [{
    "number": "1.1", "title": "Core",
    "definitions": [{"term": "Recall", "definition": "Retrieving without clues"},
                    {"term": "Transfer", "definition": "Using an idea in a new context"}],
    "practice_problems": [
        {"question": "What is recall?", "answer": "Retrieving without clues."},
        {"question": "What is transfer?", "answer": "Using an idea in a new context."},
    ],
}]}]}


@pytest.fixture
def data(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    original = practice.guide
    monkeypatch.setattr(practice, "guide", lambda course, **kwargs: original(
        course, package=PKG, root=None))
    return tmp_path / "data"


def test_the_full_loop_requires_and_records_each_phase(data):
    started = study_loop.start(COURSE, "section:s-1-1", "Core", now=NOW)
    loop = started["loop"]
    assert loop["phase"] == "warm_up"
    assert "correct" not in loop["warmup"]["exercise"]
    stored = study_loop._read(COURSE)["loops"][loop["loop_id"]]
    exercise = stored["warmup"]["exercise"]
    wrong = dict(exercise["correct"])
    first = exercise["left"][0]["id"]
    wrong[first] = next(row["id"] for row in exercise["right"] if row["id"] != exercise["correct"][first])
    checked = study_loop.apply_event(COURSE, loop["loop_id"], "warmup.checked",
                                     {"answers": wrong}, now=NOW + timedelta(seconds=30))
    assert checked["loop"]["phase"] == "warm_up"
    assert checked["loop"]["warmup"]["checked"] is True
    assert checked["loop"]["warmup"]["correct"] == checked["loop"]["warmup"]["total"] - 1
    assert checked["loop"]["warmup"]["feedback"][first]["correct"] is False
    assert checked["loop"]["warmup"]["feedback"][first]["correct_text"]
    assert checked["loop"]["warmup"]["answers"] == wrong
    with pytest.raises(ValueError):
        study_loop.apply_event(COURSE, loop["loop_id"], "warmup.completed",
                               {"answers": exercise["correct"]}, now=NOW + timedelta(seconds=45))
    study_loop.apply_event(COURSE, loop["loop_id"], "warmup.checked",
                           {"answers": exercise["correct"]}, now=NOW + timedelta(seconds=50))
    reading = study_loop.apply_event(COURSE, loop["loop_id"], "warmup.completed",
                                     {"answers": exercise["correct"]}, now=NOW + timedelta(minutes=1))
    assert reading["loop"]["phase"] == "reading"
    assert reading["loop"]["warmup"]["correct"] == reading["loop"]["warmup"]["total"]
    with pytest.raises(ValueError):
        study_loop.apply_event(COURSE, loop["loop_id"], "discussion.completed", {},
                               now=NOW + timedelta(minutes=2))
    deep = study_loop.apply_event(COURSE, loop["loop_id"], "reading.completed", {},
                                  now=NOW + timedelta(minutes=3))
    assert deep["loop"]["phase"] == "deep_dive"
    with pytest.raises(ValueError):
        study_loop.apply_event(COURSE, loop["loop_id"], "discussion.completed", {},
                               now=NOW + timedelta(minutes=4))
    turn = study_loop.apply_event(COURSE, loop["loop_id"], "discussion.turn", {
        "question": "Explain recall.", "answer": "Getting an idea back without a clue.",
        "feedback": "Good. How would transfer differ?",
    }, now=NOW + timedelta(minutes=5))
    assert len(turn["loop"]["deep_dive"]["turns"]) == 1
    quiz = study_loop.apply_event(COURSE, loop["loop_id"], "discussion.completed", {},
                                  now=NOW + timedelta(minutes=6))
    assert quiz["loop"]["phase"] == "quiz"
    saved = practice.save_set(COURSE, "section:s-1-1", "quiz", package=PKG)["set"]
    cards = [row["card_id"] for row in saved["items"]]
    attempts = [
        practice.review(cards[0], 4, set_id=saved["set_id"], now=NOW + timedelta(minutes=7))["event_id"],
        practice.review(cards[1], 2, set_id=saved["set_id"], now=NOW + timedelta(minutes=8))["event_id"],
    ]
    done = study_loop.apply_event(COURSE, loop["loop_id"], "quiz.completed", {
        "set_id": saved["set_id"], "correct": 1, "total": 2,
        "card_ids": cards, "attempt_ids": attempts,
    }, now=NOW + timedelta(minutes=12))
    assert done["loop"]["phase"] == "summary"
    assert done["loop"]["summary"]["elapsed_minutes"] == 12
    assert done["loop"]["summary"]["quiz"]["percent"] == 50
    assert "durable mastery" in done["loop"]["summary"]["limitations"]


def test_quiz_completion_requires_reviews_owned_by_the_linked_set(data):
    started = study_loop.start(COURSE, "section:s-1-1", "Core", now=NOW)["loop"]
    exercise = study_loop._read(COURSE)["loops"][started["loop_id"]]["warmup"]["exercise"]
    study_loop.apply_event(COURSE, started["loop_id"], "warmup.checked",
                           {"answers": exercise["correct"]}, now=NOW + timedelta(seconds=30))
    study_loop.apply_event(COURSE, started["loop_id"], "warmup.completed",
                           {"answers": exercise["correct"]}, now=NOW + timedelta(minutes=1))
    study_loop.apply_event(COURSE, started["loop_id"], "reading.completed", {},
                           now=NOW + timedelta(minutes=2))
    study_loop.apply_event(COURSE, started["loop_id"], "discussion.turn", {
        "question": "Explain recall.", "answer": "Getting it back without a clue."},
                           now=NOW + timedelta(minutes=3))
    study_loop.apply_event(COURSE, started["loop_id"], "discussion.completed", {},
                           now=NOW + timedelta(minutes=4))
    saved = practice.save_set(COURSE, "section:s-1-1", "quiz", package=PKG)["set"]
    card = saved["items"][0]["card_id"]
    other = practice.save_set(COURSE, "section:s-1-1", "flashcards", package=PKG)["set"]
    foreign = practice.review(other["items"][0]["card_id"], 4, set_id=other["set_id"])["event_id"]
    with pytest.raises(ValueError):
        study_loop.apply_event(COURSE, started["loop_id"], "quiz.completed", {
            "set_id": saved["set_id"], "card_ids": [card], "attempt_ids": [foreign],
        }, now=NOW + timedelta(minutes=5))


def test_restore_reads_the_latest_server_state(data):
    started = study_loop.start(COURSE, "section:s-1-1", "Core", now=NOW)["loop"]
    restored = study_loop.latest(COURSE)
    assert restored["status"] == "ready"
    assert restored["loop"]["loop_id"] == started["loop_id"]
