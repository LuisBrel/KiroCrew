"""The six F8 course-bound MCP tools on mcp/course.py: strict arguments, no course or path override."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import study_timer  # noqa: E402
from content import config, fakes, registry, runner  # noqa: E402

spec = importlib.util.spec_from_file_location("course_mcp_c1", ROOT / "mcp/course.py")
mcp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mcp)

COURSE = "math-analysis"
NEW = ("get_weak_areas", "save_practice_set", "save_content_script", "request_content",
       "content_job_status", "link_variant")
TURNS = [{"speaker": "A", "text": "Why does 1/n not sum?"}, {"speaker": "B", "text": "Its partial sums grow like log n."}]
ITEMS = [{"prompt": "Does a_n -> 0 imply convergence?", "answer": "No; the harmonic series diverges.",
          "topic_id": "section-1.2"}]
OVERRIDES = ("course_id", "course", "path", "root", "workspace")


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    monkeypatch.setattr(config, "app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    previous = registry.use(launcher=runner.execute)
    yield root
    registry.restore(previous)


def ready(data):
    (data / "content").mkdir(parents=True, exist_ok=True)
    (data / "content" / "config.json").write_text(
        json.dumps({"podcast": {"voice_a": "Samantha", "voice_b": "Daniel"}}), encoding="utf-8")
    registry.use(fakes.fake_backends("ready"))


def tool(name):
    return next(t for t in mcp.TOOLS if t["name"] == name)


def invoke(name, arguments, course=COURSE, hub=None):
    return mcp.invoke(hub if hub is not None else Mock(), course, name, arguments)


def test_the_six_tools_are_listed_strict_and_carry_no_course_or_path_field():
    names = [t["name"] for t in mcp.TOOLS]
    assert set(NEW) <= set(names) and len(names) == len(set(names))
    assert set(names) == set(mcp.OPERATIONS)
    for name in NEW:
        schema = tool(name)["inputSchema"]
        assert schema["additionalProperties"] is False
        assert not set(schema["properties"]) & set(OVERRIDES), name


@pytest.mark.parametrize("name", NEW)
@pytest.mark.parametrize("field", OVERRIDES)
def test_no_tool_accepts_a_course_or_path_argument(data, name, field):
    hub = Mock()
    with pytest.raises(ValueError):
        invoke(name, {field: "german"}, hub=hub)
    assert hub.mock_calls == []


def test_get_weak_areas_is_bound_to_this_course(monkeypatch):
    seen = []
    monkeypatch.setattr(mcp.tutor_engine, "weak_areas", lambda hub, course_id=None: seen.append(course_id) or {})
    hub = Mock()
    invoke("get_weak_areas", {}, hub=hub)
    invoke("get_weak_areas", {}, course="german", hub=hub)
    assert seen == [COURSE, "german"]
    with pytest.raises(ValueError):
        invoke("get_weak_areas", {"course_id": "german"})


def test_save_practice_set_saves_tutor_items_for_this_course_only(data):
    saved = invoke("save_practice_set", {"scope": "section:s-1-2", "kind": "flashcards", "items": ITEMS,
                                         "title": "Series traps"})
    record = saved["set"]
    assert saved["status"] == "saved" and record["course_id"] == COURSE and record["source"] == "tutor"
    assert record["title"] == "Series traps" and record["items"][0]["card_id"].startswith("c-")
    assert invoke("save_practice_set", {"scope": "section:s-1-2", "kind": "flashcards", "items": ITEMS,
                                        "title": "Series traps"})["status"] == "already-saved"
    for items in ([{**ITEMS[0], "course_id": "german"}], [{**ITEMS[0], "path": "/etc/passwd"}],
                  "not a list", [ITEMS[0]] * (mcp.practice.MAX_ITEMS + 1), ["not an object"]):
        with pytest.raises(ValueError):
            invoke("save_practice_set", {"scope": "course", "kind": "quiz", "items": items})
    with pytest.raises(ValueError):
        invoke("save_practice_set", {"scope": "course", "kind": "essay", "items": ITEMS})


def test_scripts_jobs_and_status_stay_inside_this_course(data):
    ready(data)
    payload = {"title": "Divergence", "language": "en", "turns": TURNS}
    script = invoke("save_content_script", {"kind": "podcast", "payload": payload})
    assert script["course_id"] == COURSE and script["script_id"].startswith("cs-")
    with pytest.raises(ValueError):
        invoke("save_content_script", {"kind": "podcast", "payload": {**payload, "course_id": "german"}})
    with pytest.raises(ValueError):
        invoke("save_content_script", {"kind": "video", "payload": payload})
    job = invoke("request_content", {"script_id": script["script_id"], "backend": "podcast"})
    assert job["started"] is True and job["course_id"] == COURSE and job["review"] == "candidate"
    assert invoke("content_job_status", {"job_id": job["job_id"]})["status"] == "completed"
    with pytest.raises(ValueError):  # another course's tutor cannot read this course's job
        invoke("content_job_status", {"job_id": job["job_id"]}, course="german")
    with pytest.raises(ValueError):  # nor render this course's script
        invoke("request_content", {"script_id": script["script_id"], "backend": "podcast"}, course="german")
    with pytest.raises(ValueError):  # variants are linked, never rendered
        invoke("request_content", {"script_id": script["script_id"], "backend": "variant"})


def test_a_not_ready_backend_answers_without_starting(data):
    registry.use(fakes.fake_backends("not-configured"))
    script = invoke("save_content_script", {"kind": "image-brief",
                                            "payload": {"prompt": "A ladder of partial sums", "alt": "Partial sums"}})
    answer = invoke("request_content", {"script_id": script["script_id"], "backend": "image"})
    assert answer["started"] is False and answer["state"] == "not-configured" and answer["fix"]


def test_link_variant_links_inside_this_course(data):
    linked = invoke("link_variant", {"original_id": "artifact-1", "variant_id": "artifact-2", "style": "analogy"})
    assert linked["course_id"] == COURSE and linked["style"] == "analogy" and linked["created"] is True
    with pytest.raises(ValueError):
        invoke("link_variant", {"original_id": "artifact-1", "variant_id": "artifact-3", "style": "poem"})
    with pytest.raises(ValueError):
        invoke("link_variant", {"original_id": "artifact-1", "variant_id": "artifact-3"})


def test_existing_tools_keep_their_rules():
    hub = Mock()
    with pytest.raises(ValueError):
        invoke("record_attempt", {"session_id": "s", "topic_id": "t", "learner_output": "x", "result": "correct",
                                  "support_used": []}, hub=hub)
    with pytest.raises(ValueError):
        invoke("record_attempt", {"session_id": "s", "topic_id": "t", "learner_output": "x", "result": "pass",
                                  "support_used": ["x"] * 31}, hub=hub)
    assert hub.mock_calls == []
    invoke("save_teaching_artifact", {"template": "retrieval", "title": "T", "spec": {"path": "kept as data"}}, hub=hub)
    hub.save_artifact.assert_called_once_with(COURSE, template="retrieval", title="T", spec={"path": "kept as data"})


def test_study_section_and_search_guide_are_course_bound():
    sec = invoke("get_study_section", {"section_id": "s-1-3"})
    assert sec["course_id"] == COURSE and sec["section_id"] == "s-1-3"
    assert sec["section"]["formulas"] and sec["method_cards"]
    u0 = invoke("get_study_section", {"section_id": "P0.12"})
    assert u0["course_id"] == COURSE and u0["source"] == "unit0" and u0["section"]["formulas"]
    found = invoke("search_study_guide", {"query": "geometric", "limit": 5})
    assert found["course_id"] == COURSE and found["matches"]
    with pytest.raises(ValueError):
        invoke("get_study_section", {"section_id": "P0.12"}, course="german")
    with pytest.raises(ValueError):
        invoke("get_study_section", {"section_id": "s-1-3", "course_id": "german"})
    with pytest.raises(ValueError):
        invoke("search_study_guide", {"query": "arithmetic", "path": "/etc/passwd"})


def test_native_history_tools_offer_one_authoritative_scope(data, monkeypatch):
    from datetime import datetime, timedelta, timezone

    import service

    section = "s-1-1"
    topic = "section-1.1"
    other_topic = "s-1-2"
    slot = "learning-math-analysis-current"
    now = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    current = {"id": "current", "slot_key": slot, "topic_id": topic, "guide_location": {"section": section},
               "checkpoints": [{"exact_next_action": "Try one new limit"}]}
    earlier = {"id": "earlier", "topic_id": topic, "guide_location": {"section": section}}
    other = {"id": "other", "topic_id": topic, "guide_location": {"section": other_topic}}
    rows = [{
        "id": identifier, "topic_id": topic, "session_id": session, "created_at": now,
        "confirmed": True, "result": "pass", "stage": stage, "support_used": help_used
    } for identifier, session, stage, help_used in (
        ("copied", "current", "guided-execution", ["worked solution"]),
        ("alone", "earlier", "independent-execution", []),
        ("other-guide-section", "other", "independent-execution", []),
    )]
    hub = Mock()
    hub.resume.return_value = {"course_id": COURSE, "course": {"title": "Math Analysis"},
                               "progress": {"course_id": COURSE, "sessions": [earlier, current, other],
                                            "attempts": rows}}
    monkeypatch.setattr(service, "course_outline", lambda *args, **kw: {"units": [
        {"id": "u1", "title": "Sequences", "sections": [{"id": section, "title": "Limits"}]}]})
    monkeypatch.setattr(mcp.tutor_engine, "weak_areas", lambda *args, **kw: pytest.fail("Unscoped diagnostic read"))

    grant = mcp.tutor_history_grants.issue(COURSE, current["id"])
    args = {"session_id": current["id"], "history_grant": grant}
    for tool_name in ("get_weak_areas", "get_learning_coach_brief"):
        result = invoke(tool_name, args, hub=hub)
        evidence = result["learner_evidence"]
        assert evidence["scope"] == {"course_id": COURSE, "section_id": section, "topic_id": topic, "slot_key": None}
        confirmed = evidence["confirmed_protocol"]
        assert confirmed["graded_attempts"] == {"correct": 2, "attempts": 2}
        assert confirmed["independent_attempts"] == confirmed["assisted_attempts"] == {"correct": 1, "attempts": 1}
        assert "metrics" not in result and "other-guide-section" not in json.dumps(result)
    assert invoke("get_weak_areas", args, hub=hub)["review_topics"] == []
    resumed = invoke("resume_learning", args, hub=hub)
    assert resumed["proposed_next_action"] == "Try one new limit"
    assert "progress" not in resumed and "attempts" not in resumed


def test_attempt_tool_rejects_unknown_or_negative_help_as_assistance(data):
    hub = Mock()
    arguments = {"session_id": "current", "topic_id": "section-1.1", "learner_output": "The sequence diverges.",
                 "result": "pass", "support_used": ["none"], "stage": "explanation"}
    with pytest.raises(ValueError, match="List actual assistance"):
        invoke("record_attempt", arguments, hub=hub)
    hub.record_attempt.assert_not_called()
    arguments["support_used"] = []
    invoke("record_attempt", arguments, hub=hub)
    hub.record_attempt.assert_called_once_with(COURSE, **arguments)
