"""Exercise the learner's control over activities suggested in Auto mode."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from coaching_engine import choose_handoff, recommend_mode, turn_intent


@pytest.mark.parametrize("message,expected", [
    ("What should I do next?", "planning"),
    ("I am confused. What should I do next?", "planning"),
    ("No flashcards; open a worksheet.", "worksheet"),
    ("I do not want a timed mock.", "in_chat"),
    ("Please give me a worksheet without hints.", "worksheet"),
    ("I don't understand loops, give me a worksheet.", "worksheet"),
    ("Please stay in this chat and quiz me.", "in_chat"),
    ("Was ist ein Arbeitsblatt?", "lookup"),
    ("No quiero un simulacro de examen.", "in_chat"),
    ("Keine Lernkarten, bitte.", "in_chat"),
    ("What is a mock exam?", "lookup"),
])
def test_activity_intent(message, expected):
    assert turn_intent(message) == expected


@pytest.mark.parametrize("message,intent,approach", [
    ("I’m new to German word order. Teach me the first useful idea with a small example.", "beginner", "guided"),
    ("Ich bin neu im Thema Satzbau. Zeig mir bitte ein kleines Beispiel.", "beginner", "guided"),
    ("Soy principiante. Enséñame lo básico con un ejemplo breve.", "beginner", "guided"),
    ("I wrote Heute ich lerne Deutsch. Explain where my reasoning needs attention and let me try once.", "stalled", "coach"),
    ("Ich komme nicht weiter. Hilf mir, den Satz zu verstehen.", "stalled", "coach"),
    ("No entiendo el imperfecto. Ayúdame a entenderlo paso a paso.", "stalled", "coach"),
    ("Give me course-grounded practice on past narration. Hold the solution until I try.", "practice", "apply"),
    ("One attempt used help. Give me a fresh check to try unaided.", "practice", "apply"),
    ("Kannst du mir bitte eine kurze Übung zum Satzbau geben?", "practice", "apply"),
    ("¿Podrías darme un ejercicio nuevo con el imperfecto?", "practice", "apply"),
    ("I am confused about scope. What does local mean?", "lookup", "default"),
    ("Ich bin Anfänger. Wo steht das finite Verb?", "lookup", "default"),
    ("Soy principiante. ¿Qué significa imperfecto?", "lookup", "default"),
])
def test_learner_intent_shapes_auto_approach_without_an_implicit_handoff(message, intent, approach, brief):
    assert turn_intent(message) == intent
    scope = {"section_id": brief["section_id"], "intent": intent, "quick_lookup": intent == "lookup"}
    result = recommend_mode({}, section_ctx=scope, current_mode="auto")
    assert result["recommended_mode"] == approach
    assert choose_handoff(brief, intent, auto=True) is None
    pinned = recommend_mode({}, section_ctx=scope, current_mode="debate")
    assert pinned["blocked_by"] == "learner_selected" and not pinned["should_switch"]


@pytest.fixture
def brief():
    return {
        "course_id": "python", "course_title": "Python", "section_id": "s-loops",
        "section_title": "Loops", "due_flashcards": 2,
        "metrics": {"section_consecutive_misses_24h": 0},
        "available_tools": {"allowlisted_actions": ["open_worksheet", "start_quiz", "review_flashcards"],
                            "worksheet_language": "python"}
    }


def test_scoped_proactive_offer_and_manual_selection(brief):
    assert choose_handoff(brief, "planning") is None
    proposed = choose_handoff(brief, "planning", auto=True)
    assert proposed["source"] == "recommended"
    assert proposed["action"]["params"] == {"scope": "section:s-loops"}
    assert "2 previously studied cards" in proposed["reason"]
    brief["metrics"]["section_consecutive_misses_24h"] = 2
    proposed = choose_handoff(brief, "teaching", auto=True)
    assert proposed["action"]["kind"] == "open_worksheet"
    assert proposed["objective"] == "Loops"
    for intent in ("lookup", "in_chat"):
        assert choose_handoff(brief, intent, auto=True) is None
    assert choose_handoff(brief, "worksheet")["source"] == "requested"
    brief["section_id"] = None
    assert choose_handoff(brief, "teaching", auto=True) is None


def test_new_objective_needs_evidence_or_specific_goal(brief):
    brief["due_flashcards"] = 0
    assert choose_handoff(brief, "planning", auto=True) is None
    brief["metrics"]["evidence"] = {"confirmed_protocol": {"assisted_attempts": {"attempts": 2}}}
    assert choose_handoff(brief, "planning", auto=True)["action"]["kind"] == "start_quiz"
    brief["metrics"]["evidence"]["confirmed_protocol"]["independent_attempts"] = {"correct": 1}
    assert choose_handoff(brief, "planning", auto=True) is None
