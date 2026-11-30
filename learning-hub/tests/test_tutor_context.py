"""Bounded Course Tutor context stays within one learner's course and selected scope."""
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from types import SimpleNamespace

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
    }]
    assert tutor_context.earlier_study("other", record, selected) == []
    assert tutor_context.earlier_study("python", record, {**selected, "carry_context": False}) == []


def test_teaching_modes_have_distinct_contracts():
    assert tutor_modes.frame("default") == ""
    assert "counter" in tutor_modes.frame("debate")
    assert "smallest useful hint" in tutor_modes.frame("coach")
    assert "synthetic" in tutor_modes.frame("apply")
    assert not tutor_modes.is_mode(["coach"])



def test_native_provider_prompt_uses_only_scoped_confirmed_attempts(tmp_path, monkeypatch):
    from backend import gateway_routes as gateway

    course, topic, section = "statistics", "section-1.3", "s-1-3"
    slot = SimpleNamespace(key="learning-statistics-current", messages=[])
    outline = {"source": "study-package", "units": [{"id": "u1", "title": "Probability",
               "sections": [{"id": section, "title": "Conditional probability"},
                            {"id": "s-1-4", "title": "Another section"}]}]}
    monkeypatch.setattr(gateway, "course_outline", lambda *args, **kwargs: outline)
    monkeypatch.setattr(tutor_context.study_timer, "_app_data", lambda: tmp_path)
    now = datetime.now(timezone.utc) - timedelta(hours=3)

    def session(identifier, lesson=section, **changes):
        return {"id": identifier, "topic_id": topic, "guide_location": {"unit": "u1", "section": lesson}, **changes}

    def attempt(identifier, session_id, support, stage, *, time=now, result="pass", confirmed=True):
        return {"id": identifier, "session_id": session_id, "topic_id": topic, "course_id": course,
                "support_used": support, "stage": stage, "confirmed": confirmed, "result": result,
                "created_at": time.isoformat()}

    earlier = session("earlier", checkpoints=[{"exact_next_action": "Use the conditioning population"}])
    other = session("other", "s-1-4")
    current = session("current")
    fresh = session("fresh", carry_context=False)
    progress = {"course_id": course, "sessions": [earlier, other, current, fresh], "attempts": [
        attempt("copied", "current", ["worked solution"], "guided-execution"),
        {**attempt("unaided", "earlier", [], "independent-execution"), "review_days": 3},
        attempt("outside", "other", [], "independent-execution", result="fail"),
        attempt("outside2", "other", [], "independent-execution", result="fail"),
        attempt("pending", "current", [], "independent-execution", result="fail", confirmed=False),
    ], "evidence": [{"session_id": "other", "confirmed": True, "result": "pass", "independent": True}]}
    record = {"course_id": course, "course": {"title": "Statistics",
              "topics": [{"id": topic, "title": "Conditional probability"}]}, "progress": progress}
    hub = SimpleNamespace(resume=lambda _course: record)

    def render(selected, message, session_slot=slot):
        prompt, *_ = asyncio.run(gateway._turn_prompt(
            hub, course, record, selected, session_slot, "auto", message))
        data = json.loads(prompt.split("<course_record>\n", 1)[1].split("\n</course_record>", 1)[0])
        return prompt, data

    prompt, data = render(current, "What do my assisted and independent records show?")
    confirmed = data["learner_evidence"]["confirmed_protocol"]
    assert confirmed["graded_attempts"] == {"correct": 2, "attempts": 2}
    assert confirmed["assisted_attempts"] == {"correct": 1, "attempts": 1}
    assert confirmed["independent_attempts"] == {"correct": 1, "attempts": 1}
    assert confirmed["delayed_retention"] == {"correct": 0, "attempts": 0}
    assert data["learner_evidence"]["scope"]["section_id"] == section
    assert data["earlier_course_study"][0]["tutor_checkpoint_next_action"] == "Use the conditioning population"
    assert "learner_confirmed_attempt" not in prompt
    assert "check_attempts_total" not in prompt
    assert '"weak_topics"' not in prompt
    assert "only when asked or needed to check a claim" in prompt
    assert "later session after the elapsed review interval" in prompt
    assert "Record assessment only after the learner submits work for feedback" in prompt
    assert data["learner_evidence"]["confirmed_protocol"]["latest_independent_practice"]["interval_days"] == 3
    assert "Never use the configured wait or the eligibility date as the attempt's age" in prompt
    assert "default of 7 days" not in prompt

    timing, _ = render(current, "When should I retest this lesson?")
    assert "latest_independent_practice interval when available" in timing
    assert "course default of 7 days" in timing
    chosen, _ = render(current, "I will retest on Friday. What can that show about my learning?")
    assert "Keep the review timing the learner specifies" in chosen
    assert "after that actual delay" in chosen
    assert "default of 7 days" not in chosen

    progress["attempts"].append(attempt("legacy-placeholder", "current", ["none"], "independent-execution"))
    _, data = render(current, "Was my earlier work assisted?")
    declared = data["learner_evidence"]["confirmed_protocol"]
    assert declared["graded_attempts"] == {"correct": 3, "attempts": 3}
    assert declared["assisted_attempts"] == declared["independent_attempts"] == {"correct": 1, "attempts": 1}
    assert declared["unknown_assistance"] == 1

    progress["attempts"] += [attempt("immediate", "fresh", [], "delayed-retention", time=now + timedelta(minutes=2))]
    prompt, data = render(fresh, "Is my immediate retry delayed retention?",
                          SimpleNamespace(key="learning-statistics-fresh", messages=[]))
    assert "Use the conditioning population" not in prompt
    assert "earlier_course_study" not in data
    confirmed = data["learner_evidence"]["confirmed_protocol"]
    assert confirmed["graded_attempts"] == confirmed["independent_attempts"] == {"correct": 1, "attempts": 1}
    assert confirmed["assisted_attempts"] == confirmed["delayed_retention"] == {"correct": 0, "attempts": 0}
    assert data["learner_evidence"]["scope"]["slot_key"] == "learning-statistics-fresh"

    del progress["attempts"]
    _, data = render(current, "How many confirmed results do I have?")
    assert "confirmed_protocol" not in data["learner_evidence"]
