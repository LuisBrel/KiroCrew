"""Saved assessment items must contain teaching content, not internal record references."""
import pathlib
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
import practice  # noqa: E402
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


@pytest.mark.parametrize("answer", [
    "narration script, scriptid cs-eb5966e366f554a353d39716, created 2026-10-22 09:08 UTC.",
    "Find it in the Library; nothing was rendered, so it is text only.",
    "Content job cg-22d7661b30604a22ab1b1960 finished.",
    "See artifact-fd4769d69c4d9479799deeab for the explanation.",
])
@pytest.mark.parametrize("kind", ["flashcards", "quiz"])
def test_internal_record_answers_are_refused(data, kind, answer):
    with pytest.raises(ValueError, match="teach the idea"):
        practice.save_set(COURSE, "section:s-1-1", kind, [{
            "item_id": "bad-card", "prompt": "What should I remember?", "answer": answer,
        }], source="tutor", package=PKG)


def test_legitimate_course_answer_still_saves(data):
    out = practice.save_set(COURSE, "section:s-1-1", "flashcards", [{
        "item_id": "good-card",
        "prompt": "What is recall?",
        "answer": "Recall is retrieving an idea without clues.",
    }], source="tutor", package=PKG)
    assert out["status"] == "saved"
    assert out["set"]["items"][0]["answer"] == "Recall is retrieving an idea without clues."


def test_session_pack_refuses_the_same_internal_reference(data):
    with pytest.raises(ValueError, match="teach the idea"):
        practice.save_pack_set(COURSE, "section:s-1-1", "flashcards", [{
            "item_id": "session:bad", "prompt": "What should I remember?",
            "answer": "Find it in the Library; nothing was rendered.",
        }], provenance={"session_id": "session-test"})
