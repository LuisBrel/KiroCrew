"""Bounded Course Tutor context stays within one learner's course and selected scope."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import tutor_context
import tutor_modes


def test_previews_and_context_are_course_scoped(tmp_path, monkeypatch):
    monkeypatch.setattr(tutor_context.study_timer, "_app_data", lambda: tmp_path)
    tutor_context.remember("python", "a", "How do I write a test?")
    tutor_context.remember("python", "a", "Show a failing case for a list.")
    tutor_context.remember("other", "a", "Other course's question")
    tutor_context.remember("python", "fresh", "Fresh-chat question")
    tutor_context.remember("python", "current", "Current-chat question")
    topic = "one"
    selected = {"id": "current", "topic_id": topic}
    record = {
        "course_id": "python",
        "course": {"topics": [{"id": topic, "title": "Functions"}]},
        "progress": {
            "course_id": "python",
            "sessions": [
                {"id": "a", "topic_id": topic, "checkpoints": [{"exact_next_action": "Check the empty case"}]},
                {"id": "fresh", "topic_id": topic, "carry_context": False},
                selected,
            ],
            "evidence": [
                {"session_id": "a", "confirmed": True, "result": "partial", "independent": True},
                {"session_id": "a", "confirmed": False, "result": "pass"},
            ],
        },
    }
    assert tutor_context.previews("python")["a"] == {
        "opening": "How do I write a test?", "latest": "Show a failing case for a list.",
    }
    assert tutor_context.earlier_study("python", record, selected) == [{
        "topic": "Functions", "topic_id": topic,
        "tutor_checkpoint_next_action": "Check the empty case",
        "learner_previous_message_excerpt": "Show a failing case for a list.",
        "learner_confirmed_attempt": {"result": "partial", "independent": True},
    }]
    assert tutor_context.earlier_study("other", record, selected) == []
    assert tutor_context.earlier_study("python", record, {**selected, "carry_context": False}) == []


def test_teaching_modes_have_distinct_contracts():
    assert tutor_modes.frame("default") == ""
    assert "counter" in tutor_modes.frame("debate")
    assert "smallest useful hint" in tutor_modes.frame("coach")
    assert "synthetic" in tutor_modes.frame("apply")
    assert not tutor_modes.is_mode(["coach"])
