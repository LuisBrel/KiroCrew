"""R17 K5: a review is filed under the set it was given in.

A section's recall questions sit in both its quiz set and its flashcards set with the same card id.
practice.review() used to stamp the review with whichever set was saved first, so after opening the
flashcards a quiz miss counted as a flashcard lapse (card_lapse_rate) and never as a missed answer
(miss_rate), and the other way round. The UI now names the set; the store checks the card is in it.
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

COURSE = "math-analysis"


@pytest.fixture
def decks(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")
    now = datetime.now(timezone.utc)
    flash = practice.save_set(COURSE, "section:s-1-2", "flashcards", now=now - timedelta(days=2))["set"]
    quiz = practice.save_set(COURSE, "section:s-1-2", "quiz", now=now - timedelta(days=1))["set"]
    shared = sorted({i["card_id"] for i in flash["items"]} & {i["card_id"] for i in quiz["items"]})
    assert shared, "the section's recall questions are in both decks"
    return flash, quiz, shared


def test_k5_review_names_its_set_and_is_filed_under_it(decks):
    flash, quiz, shared = decks
    practice.review(shared[0], 1, set_id=quiz["set_id"])
    practice.review(shared[0], 4, set_id=flash["set_id"])
    events = practice.card_events(COURSE)
    assert [(e["kind"], e["set_id"]) for e in events] == [("quiz", quiz["set_id"]), ("flashcards", flash["set_id"])]
    assert practice.topic_summary(COURSE, kind="quiz")[events[0]["topic_id"]]["lapses"] == 1
    assert practice.topic_summary(COURSE, kind="flashcards")[events[0]["topic_id"]]["lapses"] == 0


def test_k5_review_refuses_a_set_that_does_not_hold_the_card(decks):
    flash, quiz, shared = decks
    other = next(i["card_id"] for i in flash["items"] if i["card_id"] not in shared)
    with pytest.raises(KeyError):
        practice.review(other, 4, set_id=quiz["set_id"])
    with pytest.raises(ValueError):
        practice.review(shared[0], 4, set_id="ps-not-an-id")
    assert practice.card_events(COURSE) == []


def test_k5_the_review_route_takes_the_set_id(decks):
    flash, quiz, shared = decks
    out = server.dispatch(None, "POST", f"/api/practice/cards/{shared[0]}/review", {"grade": 1, "set_id": quiz["set_id"]})
    assert out["status"] == "reviewed"
    assert [e["kind"] for e in practice.card_events(COURSE)] == ["quiz"]
    with pytest.raises(ValueError):
        server.dispatch(None, "POST", f"/api/practice/cards/{shared[0]}/review", {"grade": 1, "set": quiz["set_id"]})


def test_k5_a_review_without_a_set_keeps_working(decks):
    flash, quiz, shared = decks
    out = practice.review(shared[0], "good")
    assert out["status"] == "reviewed" and len(practice.card_events(COURSE)) == 1
