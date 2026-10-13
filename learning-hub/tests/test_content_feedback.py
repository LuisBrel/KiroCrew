"""Content feedback: one row per (course, artifact), and a cleared judgement deletes it.

Offline. The one store is written to a temp app data folder, and the route is driven
through ``content_routes.dispatch_content`` and ``server.dispatch``, exactly as the GUI
reaches it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
import server  # noqa: E402
from content import config, feedback  # noqa: E402
from content.base import ContentError  # noqa: E402

COURSE = "math-analysis"
JOB = "cg-" + "1" * 24
CREATION = "cc-" + "2" * 24
ROW_KEYS = {"course_id", "kind", "target_id", "title", "verdict", "comment", "created_at", "updated_at"}


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    yield tmp_path / "data"


def patch(**overrides):
    """A full, valid judgement patch: the six fields the panel holds."""
    return {"course_id": COURSE, "kind": "narration", "target_id": JOB, "title": "Limits, scene 2",
            "verdict": "like", "comment": "The analogy landed.", **overrides}


def route(method, parts, payload=None, query=""):
    return content_routes.dispatch_content(None, method, parts, payload, query)


def stored(data):
    return json.loads((data / "content" / "feedback.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------- the store

def test_a_judgement_is_stored_once_under_data_content(data):
    row = feedback.record(patch())
    assert feedback.path() == data / "content" / "feedback.json"
    assert set(row) == ROW_KEYS and row["course_id"] == COURSE and row["verdict"] == "like"
    assert row["created_at"] == row["updated_at"] and row["created_at"].endswith("Z")
    written = stored(data)
    assert written["schema_version"] == 1 and written["entries"] == [row]


def test_a_second_judgement_updates_that_row_and_keeps_created_at(data):
    first = feedback.record(patch())
    second = feedback.record(patch(verdict="dislike", comment="Too fast to follow.", title="Limits, scene 2 (v2)"))
    assert second["created_at"] == first["created_at"] and second["verdict"] == "dislike"
    assert second["comment"] == "Too fast to follow." and second["title"].endswith("(v2)")
    assert len(stored(data)["entries"]) == 1 and feedback.list_all()["entries"] == [second]


def test_the_same_artifact_id_in_another_course_is_its_own_row(data):
    feedback.record(patch())
    feedback.record(patch(course_id="german"))
    assert len(feedback.list_all()["entries"]) == 2


def test_a_missing_store_is_an_empty_list_and_writes_nothing(data):
    assert feedback.list_all() == {"entries": []}
    assert not (data / "content" / "feedback.json").exists()


def test_list_all_is_newest_first(data, monkeypatch):
    ticks = iter(["2026-10-13T10:00:00Z", "2026-10-13T10:00:01Z", "2026-10-13T10:00:02Z"])
    monkeypatch.setattr(feedback, "now_iso", lambda: next(ticks))
    feedback.record(patch())
    feedback.record(patch(target_id=CREATION))
    feedback.record(patch(verdict="dislike"))       # the update is now the freshest judgement
    assert [row["target_id"] for row in feedback.list_all()["entries"]] == [JOB, CREATION]


def test_a_title_and_comment_at_their_limits_are_kept(data):
    row = feedback.record(patch(title="t" * feedback.MAX_TITLE, comment="c" * feedback.MAX_COMMENT))
    assert len(row["title"]) == 300 and len(row["comment"]) == 1000


# --------------------------------------------------------------- clearing a judgement

def test_clearing_the_judgement_deletes_the_row(data):
    feedback.record(patch())
    assert feedback.record(patch(verdict="", comment="")) == {"removed": True, "target_id": JOB}
    assert stored(data)["entries"] == [] and feedback.list_all() == {"entries": []}


def test_a_comment_with_no_verdict_is_still_a_held_judgement(data):
    row = feedback.record(patch(verdict="", comment="Not sure yet; the second half is better."))
    assert row["verdict"] == "" and len(feedback.list_all()["entries"]) == 1


def test_clearing_an_artifact_that_was_never_judged_removes_nothing(data):
    assert feedback.record(patch(verdict="", comment="")) == {"removed": False, "target_id": JOB}
    assert not (data / "content" / "feedback.json").exists()


# --------------------------------------------------------------- validation

@pytest.mark.parametrize("bad", [
    patch(extra="x"),                                                           # an unknown key
    {"kind": "image", "target_id": JOB, "title": "t", "verdict": "like"},        # no course_id
    {"course_id": COURSE, "target_id": JOB, "title": "t", "verdict": "like"},    # no kind
    {"course_id": COURSE, "kind": "image", "title": "t", "verdict": "like"},     # no target_id
    {"course_id": COURSE, "kind": "image", "target_id": JOB, "title": "t"},      # no verdict
    patch(course_id="not-a-course"),
    patch(course_id=7),
    patch(kind="gif"),
    patch(kind=None),
    patch(target_id="../../../etc/passwd"),
    patch(target_id="cg-1 "),
    patch(target_id=7),
    patch(verdict="love"),
    patch(verdict=True),
    patch(title="t" * 301),
    patch(title=7),
    patch(comment="c" * 1001),
    patch(comment=["not", "text"]),
    ["not", "an", "object"],
])
def test_a_bad_patch_is_refused_and_nothing_is_written(data, bad):
    with pytest.raises(ValueError):
        feedback.record(bad)
    assert not (data / "content" / "feedback.json").exists()


def test_the_refusal_names_the_field_it_did_not_accept(data):
    with pytest.raises(ContentError, match="Unsupported feedback field: verdicts"):
        feedback.record(patch(verdicts="like"))
    with pytest.raises(ContentError, match="Missing field: kind"):
        feedback.record({"course_id": COURSE, "target_id": JOB, "verdict": "like"})


def test_an_unreadable_store_is_refused(data):
    (data / "content").mkdir(parents=True)
    (data / "content" / "feedback.json").write_text("not json", encoding="utf-8")
    with pytest.raises(ContentError):
        feedback.list_all()
    (data / "content" / "feedback.json").write_text('{"entries": {"a": 1}}', encoding="utf-8")
    with pytest.raises(ContentError):
        feedback.record(patch())


def test_the_file_refuses_to_grow_past_its_ceiling(data, monkeypatch):
    monkeypatch.setattr(feedback, "MAX_ENTRIES", 1)
    feedback.record(patch())
    with pytest.raises(ContentError, match="full"):
        feedback.record(patch(target_id=CREATION))
    assert feedback.record(patch(verdict="dislike"))["verdict"] == "dislike"   # an update still fits


# --------------------------------------------------------------- the route

def test_the_route_records_lists_and_clears(data):
    assert route("GET", ["content", "feedback"]) == {"entries": []}
    row = route("POST", ["content", "feedback"], patch())
    assert row["target_id"] == JOB and row["verdict"] == "like"
    assert route("GET", ["content", "feedback"])["entries"] == [row]
    assert route("POST", ["content", "feedback"], patch(verdict="", comment="")) == \
        {"removed": True, "target_id": JOB}
    assert route("GET", ["content", "feedback"]) == {"entries": []}


@pytest.mark.parametrize("payload", [
    patch(path="/etc"),                                                        # a field no route accepts
    patch(course_id="german", comment="x" * 1001),                             # refused by the store
    {"course_id": COURSE, "kind": "image", "target_id": JOB, "title": "t"},     # a partial body
    ["not", "an", "object"]])
def test_the_route_refuses_a_bad_body(data, payload):
    with pytest.raises(ValueError):
        route("POST", ["content", "feedback"], payload)
    assert not (data / "content" / "feedback.json").exists()


def test_the_route_refuses_a_query_string(data):
    with pytest.raises(ValueError):
        route("GET", ["content", "feedback"], query="course=math-analysis")
    with pytest.raises(ValueError):
        route("POST", ["content", "feedback"], patch(), query="all=1")


@pytest.mark.parametrize("method,parts", [("PUT", ["content", "feedback"]), ("DELETE", ["content", "feedback"]),
                                          ("POST", ["content", "feedback", "extra"])])
def test_other_methods_and_deeper_paths_are_404(data, method, parts):
    with pytest.raises(KeyError):
        route(method, parts, {})


def test_server_dispatch_reaches_the_feedback_route_without_a_hub(data):
    assert server.needs_hub(["content", "feedback"]) is False
    row = server.dispatch(None, "POST", "/api/content/feedback", patch())
    assert row["verdict"] == "like"
    assert server.dispatch(None, "GET", "/api/content/feedback", {})["entries"] == [row]
