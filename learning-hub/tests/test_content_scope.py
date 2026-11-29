"""The scope of a creation: the guide's part-picker, on the script, and in the listing.

One vocabulary end to end, ``practice.check_scope``'s -- ``course``, ``unit:u<n>``,
``section:s-<n>``. The route publishes the guide's own unit/section tree for the Create
picker; the script a creation ends up using carries the same scope, so a job can be
grouped long after its creation is gone; and every row of the content listing carries
the scope of the script it was rendered from.

Offline: content makers are fakes, the app data root is a temp dir, and the study guide
is read only (the bundled math-analysis package, or no guide at all).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
import practice  # noqa: E402
import study_timer  # noqa: E402
from content import api, config, fakes, registry, runner, scripts  # noqa: E402
from content.base import ContentError  # noqa: E402

COURSE = "math-analysis"
TURNS = [{"speaker": "A", "text": "What is a limit?"}, {"speaker": "B", "text": "Where a sequence settles."}]
SCENES = [{"id": "intro", "narration": "A sequence settles near one number."}]
SLIDES = [{"id": "one", "narration": "Terms come closer.", "image": {"color": "#1f2937"}}]


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    previous = registry.use(launcher=runner.execute)
    yield root
    registry.restore(previous)


def ready(data):
    folder = data / "content"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "config.json").write_text(json.dumps({"podcast": {"voice_a": "Samantha", "voice_b": "Daniel"}}),
                                        encoding="utf-8")
    registry.use(fakes.fake_backends("ready"))


def route(method, parts, payload=None, query=""):
    return content_routes.dispatch_content(None, method, parts, payload, query)


def body_for(kind, scope="__absent__"):
    """One valid script of *kind*; ``scope`` of ``None`` means "send no scope field at all"."""
    body = {"narration": {"title": "Limits", "language": "en", "scenes": SCENES},
            "podcast": {"title": "Limits", "language": "en", "turns": TURNS},
            "slides": {"title": "Limits", "language": "en", "slides": SLIDES}}[kind]
    if scope != "__absent__":
        body["scope"] = scope
    return body


def scoped(kind, scope):
    return api.save_script(COURSE, kind, body_for(kind, scope))


# ------------------------------------------------------------------ the route: the guide's own tree

def test_the_scope_route_publishes_the_guides_own_unit_section_tree(data):
    answer = route("GET", ["courses", COURSE, "content", "scope"])
    outline = practice.list_sets(COURSE)["guide"]["outline"]          # the guide the picker reads
    assert answer["course_id"] == COURSE and answer["state"] == "ready" and answer["units"]
    assert answer == {"course_id": COURSE, "state": "ready", "detail": "", "fix": None,
                      "units": [{"id": unit["id"], "label": unit["title"],
                                 "sections": [{"id": s["id"], "label": s["title"]} for s in unit["sections"]]}
                                for unit in outline]}
    # The vocabulary the scripts use, not a second one: u1 and s-1-1 are real ids here.
    assert answer["units"][0]["id"] == "unit-0-foundations"
    u1 = next(u for u in answer["units"] if u["id"] == "u1")
    assert u1["sections"][0]["id"] == "s-1-1"
    assert all(isinstance(unit["label"], str) and unit["label"] for unit in answer["units"])


def test_a_course_without_a_guide_answers_unavailable_and_never_raises(data, monkeypatch):
    """A guide that is simply not built is a state, not an error: the picker can then offer
    only the whole course and say why."""
    orig_pkg = practice.package_path
    monkeypatch.setattr(practice, "package_path", lambda cid, root=None: None if cid == "german" else orig_pkg(cid, root))
    monkeypatch.setattr(practice, "_foundation_practice", lambda *a, **k: None)
    answer = route("GET", ["courses", "german", "content", "scope"])
    assert answer["state"] == "unavailable" and answer["units"] == [] and answer["detail"]
    assert answer["fix"] is None and answer["course_id"] == "german"
    assert practice.list_sets("german")["guide"]["state"] != "ready"   # the reason is the guide's own


def test_the_scope_route_takes_no_query_fields_no_body_and_only_a_real_course(data):
    with pytest.raises(ValueError):
        route("GET", ["courses", COURSE, "content", "scope"], query="part=u1")
    with pytest.raises(ValueError):
        route("GET", ["courses", COURSE, "content", "scope"], {"course_id": COURSE})
    with pytest.raises(ValueError):
        route("GET", ["courses", "not-a-course", "content", "scope"])
    with pytest.raises(KeyError):                                       # POST is not this route
        route("POST", ["courses", COURSE, "content", "scope"], {})


def test_the_scope_route_is_a_content_route(data):
    assert content_routes.handles(["courses", COURSE, "content", "scope"]) is True


# ------------------------------------------------------------------ a script carries the scope

@pytest.mark.parametrize("kind", ["narration", "podcast", "slides"])
@pytest.mark.parametrize("scope", ["course", "unit:u1", "section:s-1-2"])
def test_a_script_carries_the_scope_it_was_given(data, kind, scope):
    row = scoped(kind, scope)
    assert row["scope"] == scope
    record = scripts.load(COURSE, row["script_id"])
    assert record["payload"]["scope"] == scope
    assert scripts.list_scripts(COURSE)[0]["scope"] == scope


@pytest.mark.parametrize("kind", ["narration", "podcast", "slides"])
def test_a_script_without_a_scope_reads_as_the_whole_course(data, kind):
    """An older script (or one that never names a part) is not an error: it is the whole course,
    and its payload is byte for byte the one it had before the field existed."""
    row = api.save_script(COURSE, kind, body_for(kind))
    assert row["scope"] == "course"
    record = scripts.load(COURSE, row["script_id"])
    assert "scope" not in record["payload"]
    again = api.save_script(COURSE, kind, body_for(kind))
    assert again["sha256"] == row["sha256"] and again["scope"] == "course"   # the same bytes as before


@pytest.mark.parametrize("scope", ["unit:1", "section:1", "section:sec-1", "chapter:u1", "Course", "", None, 7,
                                   ["course"], {"scope": "course"}])
def test_a_scope_outside_the_vocabulary_is_refused(data, scope):
    for kind in ("narration", "podcast", "slides"):
        with pytest.raises(ContentError) as caught:
            api.save_script(COURSE, kind, body_for(kind, scope))
        assert "scope" in str(caught.value).lower() and scripts.list_scripts(COURSE) == []


def test_an_image_brief_has_no_scope_field(data):
    """An image brief is one picture of one topic; it is not the kind that carries a part."""
    with pytest.raises(ContentError):
        api.save_script(COURSE, "image-brief",
                        {"prompt": "a limit", "alt": "bars closing on a line", "scope": "unit:u1"})


# ------------------------------------------------------------------ the listing carries it on the job row

def test_each_job_row_carries_the_scope_of_the_script_it_rendered(data):
    ready(data)
    made = scoped("podcast", "section:s-1-2")
    started = route("POST", ["courses", COURSE, "content", "jobs"],
                    {"script_id": made["script_id"], "backend": "podcast"})
    assert started["started"] is True
    row = route("GET", ["courses", COURSE, "content"])["jobs"][0]
    assert row["job_id"] == started["job_id"] and row["scope"] == "section:s-1-2"
    assert api.list_content(COURSE)["jobs"][0]["scope"] == "section:s-1-2"


def test_a_job_whose_script_is_gone_reads_as_the_whole_course_never_an_error(data):
    """A job whose script file has gone still lists, with the part it was asked for.

    This used to read as the whole course, because the scope lived only on the script and the
    script was gone. The scope now rides on the JOB as well -- the part chosen is the app's own
    request, and it has to outlive both the script and the creation, which is the whole reason the
    Library can group finished audio months later. A job with no scope of its own still reads as the
    whole course, which the test below covers, and nothing here ever fails the listing.
    """
    ready(data)
    made = scoped("podcast", "unit:u1")
    started = route("POST", ["courses", COURSE, "content", "jobs"],
                    {"script_id": made["script_id"], "backend": "podcast"})
    assert started["started"] is True
    (config.content_root() / COURSE / "scripts" / f"{made['script_id']}.json").unlink()
    rows = route("GET", ["courses", COURSE, "content"])["jobs"]
    assert [row["job_id"] for row in rows] == [started["job_id"]] and rows[0]["scope"] == "unit:u1"
    assert scripts.list_scripts(COURSE) == []


def test_a_job_of_a_scope_less_script_reads_as_the_whole_course(data):
    ready(data)
    made = api.save_script(COURSE, "narration", body_for("narration"))
    started = route("POST", ["courses", COURSE, "content", "jobs"],
                    {"script_id": made["script_id"], "backend": "narration"})
    assert started["started"] is True
    assert route("GET", ["courses", COURSE, "content"])["jobs"][0]["scope"] == "course"


def test_outline_repairs_shifted_published_ids_for_reading(data):
    import render_bridge
    import service

    contract = {"unit0": {"topics": [{"title": "Foundation"}]}, "units": [{"number": "1", "sections": [
        {"number": "1.1", "title": "Syllabus", "key_points": ["A lesson"]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    view["units"][0]["sections"][0]["id"] = "s-u1-1"
    view["units"][1]["sections"][0]["id"] = "s-u2-1"
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    outline = service.course_outline(COURSE)
    assert outline["source"] == "published"
    ids = [section["id"] for unit in outline["units"] for section in unit["sections"]]
    assert "s-1-1" in ids and "s-u2-1" not in ids
    assert render_bridge.study_section(COURSE, "s-1-1", data_root=data)["state"] == "ready"
