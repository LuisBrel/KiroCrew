"""R17 K8 (gap G1): the step-by-step explainer, backend side (explainer + create_resources).

Offline: every content maker is a fake reading "not-installed", no job may start and no
subprocess may run; the app data root is a temp dir; the study guide is the bundled
math-analysis package, read only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
import create_resources as cr  # noqa: E402
import explainer  # noqa: E402
import practice  # noqa: E402
import render_bridge  # noqa: E402
import study_timer  # noqa: E402
from content import config, fakes, jobs, registry, scripts  # noqa: E402

COURSE = "math-analysis"
SLOT = "learning-math-analysis-tutor-1"
SECTION_ID = "s-1-2"
TITLE = "Series: Definition and Convergence"


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    previous = registry.use(fakes.fake_backends("not-installed"), launcher=lambda job_id: pytest.fail("no job may start"))

    def forbidden(*args, **kwargs):
        raise AssertionError(f"subprocess called: {args[:1]}")
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    yield root
    registry.restore(previous)


def make(topic=TITLE, section_id=SECTION_ID, prompt=None, slot=SLOT):
    body = {"slot": slot, "kind": "explainer", "topic": topic}
    if section_id is not None:
        body["section_id"] = section_id
    if prompt is not None:
        body["prompt"] = prompt
    return content_routes.dispatch_content(None, "POST", ["courses", COURSE, "content", "create"], body, "")


def listed(slot=SLOT):
    return content_routes.dispatch_content(None, "GET", ["courses", COURSE, "content", "creations", slot], None, "")["items"]


def package_section():
    path = practice.package_path(COURSE, practice.protocol_root())
    contract = json.loads(Path(path).read_text(encoding="utf-8"))
    return next(s for u in contract["units"] for s in u["sections"] if str(s.get("number")) == "1.2")


def fake_section(monkeypatch, section):
    monkeypatch.setattr(explainer, "_sections", lambda course: ([("s-x-1", "Fake section", ("units", 0, "sections", 0), section)], None))


# ------------------------------------------------------------------ worked example -> ordered steps

def test_ordered_steps_keeps_the_worked_example_order_format_and_pointers():
    example = {"title": "t", "steps": [
        {"work": "\\frac{1}{n}\\to 0", "format": "math", "reason": "Terms shrink."},
        {"work": "", "reason": ""},                              # nothing: dropped
        {"reason": "State the conclusion."},                     # reason only: shown as the work
        "Box the answer.",                                       # a bare string step
    ]}
    steps = explainer.ordered_steps(example, pointer=("units", 0, "sections", 1, "worked_examples", 3))
    assert [s["n"] for s in steps] == [1, 2, 3]
    assert steps[0] == {"n": 1, "work": "\\frac{1}{n}\\to 0", "format": "math", "reason": "Terms shrink.",
                        "pointer": "/units/0/sections/1/worked_examples/3/steps/0"}
    assert steps[1]["work"] == "State the conclusion." and steps[1]["reason"] == "" and steps[1]["format"] == "text"
    assert steps[2]["work"] == "Box the answer." and steps[2]["pointer"].endswith("/steps/3")


def test_ordered_steps_reads_a_procedure_in_step_number_order():
    procedure = [{"step": "2", "action": "Simplify.", "write": "$a_{n+1}-a_n$"},
                 {"step": "1", "action": "Write the formula.", "write": "$a_n = 1/n$"},
                 {"step": "10", "action": "Conclude.", "write": "Decreasing."}]
    steps = explainer.ordered_steps(procedure, pointer=("units", 0, "sections", 0, "procedure"))
    assert [s["work"] for s in steps] == ["$a_n = 1/n$", "$a_{n+1}-a_n$", "Decreasing."]
    assert [s["reason"] for s in steps] == ["Write the formula.", "Simplify.", "Conclude."]
    assert steps[0]["pointer"] == "/units/0/sections/0/procedure/1" and all(s["format"] == "text" for s in steps)


@pytest.mark.parametrize("value", [None, {}, {"steps": None}, "text", 5, [None, 3, {}]])
def test_ordered_steps_of_nothing_is_empty(value):
    assert explainer.ordered_steps(value) == []


def test_ordered_steps_is_capped():
    assert len(explainer.ordered_steps({"steps": [f"step {i}" for i in range(50)]})) == explainer.MAX_STEPS


def test_published_key_points_make_frames_with_the_can_do_goal(data, monkeypatch):
    path = data / "guides" / COURSE / "learner_view.json"
    path.parent.mkdir(parents=True)
    ptr = "/units/0/sections/2"
    points = [{"kind": "item", "atom": ptr + "/key_points/1", "text": "Compare the two terms."},
              {"kind": "item", "atom": ptr + "/key_points/3", "text": "Give a reason for the comparison."}]
    section = {"id": SECTION_ID, "title": TITLE, "ptr": ptr, "blocks": [
        {"kind": "focus", "data": {"children": [{"kind": "list", "data": {"items": points}}]}},
        {"kind": "list", "data": {"items": [
            {"kind": "item", "atom": ptr + "/cando/0", "text": "Explain the comparison."},
        ]}},
    ]}
    path.write_text(json.dumps({"units": [{"sections": [section]}]}), encoding="utf-8")
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (None, None, None))

    spec = explainer.section_steps(COURSE, SECTION_ID)
    assert spec["pointer"] == ptr + "/key_points"
    assert [step["pointer"] for step in spec["steps"]] == [point["atom"] for point in points]
    assert [step["work"] for step in spec["steps"]] == [point["text"] for point in points]
    assert spec["steps"][0]["reason"] == "Explain the comparison."


# ------------------------------------------------------------------ the Create kind

def test_an_explainer_is_made_offline_with_one_frame_per_step(data):
    section = package_section()
    n = max(len(e.get("steps") or []) for e in section["worked_examples"])
    view = make()
    assert view["state"] == "done" and view["kind"] == "explainer" and view["backend"] is None
    assert view["request_text"] is None and view["job_id"] is None and view["error"] is None
    assert view["source"] == "worked-example" and len(view["frames"]) == n
    chosen = next(e for e in section["worked_examples"] if len(e.get("steps") or []) == n)  # the fullest, earliest
    assert view["title"] == chosen["title"]
    for k, frame in enumerate(view["frames"], 1):
        assert frame["n"] == k and frame["work_html"] and '<svg' in frame["figure_html"]
        assert f"step {k} of {n}" in frame["figure_html"].lower()
    maths = [s for s in chosen["steps"] if s.get("format") == "math"]
    assert sum("<math" in f["work_html"] for f in view["frames"]) == len(maths)
    assert "<math" in view["question_html"] and view["answer_html"]
    again = listed()
    assert len(again) == 1 and again[0]["frames"] == view["frames"]       # kept, redrawn the same
    record = json.loads(cr.store_path(COURSE, SLOT).read_text(encoding="utf-8"))["items"][0]
    assert [s["pointer"] for s in record["explainer"]["steps"]][0].startswith("/units/0/sections/1/worked_examples/")
    assert jobs.list_jobs(COURSE) == [] and scripts.list_scripts(COURSE) == []


def test_installed_explainer_uses_the_published_view_without_an_authoring_contract(data, monkeypatch):
    path = data / "guides" / COURSE / "learner_view.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": [{
        "id": "u1", "number": "1", "title": "Installed unit",
        "blocks": [], "sections": [{
            "id": SECTION_ID, "number": "1.2", "title": TITLE,
            "blocks": [{"kind": "group", "data": {"title": "Worked examples", "children": [{
                "kind": "worked", "data": {
                    "title": {"text": "Published worked example"},
                    "question": {"text": "What is 2 + 2?"},
                    "setup": [{"kind": "list", "data": {"label": "Knowns", "items": [
                        {"text": "2 + 2"},
                    ]}}],
                    "steps": [
                        [[{"kind": "math", "atom": f"/units/0/sections/0/worked_examples/0/steps/0/work",
                           "text": "2+2"}], [{"kind": "td", "text": "Add the terms."}], []],
                        [[{"kind": "math", "atom": f"/units/0/sections/0/worked_examples/0/steps/1/work",
                           "text": "=4"}], [{"kind": "td", "text": "State the result."}], []],
                    ],
                    "reveal": [{"kind": "kv", "atom": "/units/0/sections/0/worked_examples/0/answer",
                                "text": "The result is 4."}],
                    "after": [{"kind": "ref", "atom": "/units/0/sections/0/worked_examples/0/exam_tip",
                               "text": "Show the operation."}],
                },
            }]}}],
        }],
    }]}), encoding="utf-8")
    monkeypatch.setattr(practice, "_load_contract", lambda *args, **kwargs: (None, None, None))

    spec = explainer.section_steps(COURSE, SECTION_ID)
    assert spec["source"] == "worked-example"
    assert spec["pointer"] == "/units/0/sections/0/worked_examples/0"
    assert [step["work"] for step in spec["steps"]] == ["2+2", "=4"]
    assert all(step["format"] == "math" for step in spec["steps"])
    assert spec["steps"][0]["pointer"].endswith("/worked_examples/0/steps/0")
    made = make()
    assert made["state"] == "done" and len(made["frames"]) == 2
    stepped = practice.start_steps(COURSE, SECTION_ID)
    assert stepped["status"] == "ready" and stepped["set"]["count"] == 2


def test_the_section_is_found_by_its_title_when_no_id_is_sent(data):
    view = make(topic="1.2 " + TITLE, section_id=None)
    assert view["state"] == "done" and len(view["frames"]) >= 2


def test_a_focus_picks_the_worked_example_it_names(data):
    first = package_section()["worked_examples"][0]
    view = make(prompt=first["title"])
    assert view["state"] == "done" and view["title"] == first["title"]
    assert len(view["frames"]) == len(first["steps"])


def test_without_worked_examples_the_procedure_is_walked(data, monkeypatch):
    fake_section(monkeypatch, {"title": "Fake section", "worked_examples": [],
                               "procedure": [{"step": "1", "action": "Write it.", "write": "$x=1$"},
                                             {"step": "2", "action": "Check it.", "write": "Yes."}]})
    view = make(topic="Fake section", section_id="s-x-1")
    assert view["state"] == "done" and view["source"] == "procedure" and len(view["frames"]) == 2
    assert "<math" in view["frames"][0]["work_html"] and "Check it." in view["frames"][1]["reason_html"]


def test_nothing_to_step_through_reads_failed_with_the_reason(data, monkeypatch):
    fake_section(monkeypatch, {"title": "Fake section", "worked_examples": [{"title": "no steps", "steps": []}]})
    view = make(topic="Fake section", section_id="s-x-1")
    assert view["state"] == "failed" and "no worked example or procedure" in view["error"]
    assert "frames" not in view


def test_an_unknown_section_reads_failed_and_asks_for_a_section(data):
    view = make(topic="Not a section of this course", section_id="s-9-9")
    assert view["state"] == "failed" and "Open a section of the study guide" in view["error"]


def test_hostile_step_text_is_escaped_by_the_render_bridge(data, monkeypatch):
    hostile = '<img src=x onerror="window.__pwned=1"><script>window.__pwned=2</script>'
    fake_section(monkeypatch, {"title": "Fake section", "worked_examples": [
        {"title": hostile, "question": hostile, "answer": hostile, "knowns": [hostile],
         "steps": [{"work": hostile, "reason": hostile}, {"work": "javascript:alert(1)", "format": "math", "reason": hostile}]}]})
    view = make(topic="Fake section", section_id="s-x-1")
    assert view["state"] == "done" and len(view["frames"]) == 2
    blob = json.dumps({k: v for k, v in view.items() if k.endswith("html") or k == "frames"})
    assert "<script" not in blob.lower() and "<img" not in blob.lower()
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", blob, re.I)
    assert "&lt;img src=x onerror=" in view["frames"][0]["work_html"]


def test_with_the_engines_off_the_steps_still_show_as_escaped_text(data, monkeypatch):
    monkeypatch.setenv("GUIDE_HTML_ENGINES", "none")
    view = make()
    assert view["state"] == "done" and len(view["frames"]) >= 2
    assert all(f["figure_html"] == "" and f["work_html"].startswith("<p>") for f in view["frames"])


def test_published_inline_foundations_and_syllabus_resolve(data, monkeypatch):
    module = practice.learner_view_module(practice.protocol_root())
    contract = json.loads(Path(practice.package_path(COURSE, practice.protocol_root())).read_text(encoding="utf-8"))
    contract["unit0"] = json.loads((ROOT / "setup/unit0-math-foundations.json").read_text(encoding="utf-8"))
    view = module.learner_view(contract)
    published_section = view["units"][1]["sections"][0]
    worked = [node for node in practice._walk_view(published_section["blocks"]) if node.get("kind") == "worked"]
    assert worked
    for node in worked:
        node["data"]["question"]["text"] = "Published example prompt"
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (None, None, None))
    assert explainer.section_steps(COURSE, "s-1-1")["question"] == "Published example prompt"
    index = practice.guide(COURSE)
    assert index["units"][0]["sections"][0]["id"] == "P0.1"
    assert index["units"][1]["sections"][0]["id"] == "s-1-1"
    for sid in ("s-1-1", "P0.1"):
        assert practice.start_steps(COURSE, sid)["status"] == "ready"
    first = practice.start_steps(COURSE, "P0.1")
    items = first["set"]["items"]
    assert len(items) == 5
    for key in ("card_id", "item_id"):
        assert len({item[key] for item in items}) == len(items)
    assert first["fade"]["asked"] == 1
    assert practice.answer_step(first["set"]["set_id"], first["asked"][0], "good")["pass"]["result"] == "pass"
    second = practice.start_steps(COURSE, "P0.1")
    assert second["fade"]["asked"] == 2
    for card in second["asked"]:
        result = practice.answer_step(second["set"]["set_id"], card, "good")
    assert result["pass"]["result"] == "pass"


def test_stale_published_guide_uses_bundled_procedure(data):
    path = practice.published_view_path("communication-business")
    path.parent.mkdir(parents=True)
    contract = {"units": [{"number": "1", "sections": [{"number": "1.1", "title": "Old",
        "worked_examples": [{"question": "Stale example?", "steps": ["Old answer"]}]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    path.write_text(json.dumps(view), encoding="utf-8")
    assert practice.published_guide("communication-business") is None
    spec = explainer.section_steps("communication-business", "s-1-1")
    assert spec["source"] == "procedure" and spec["steps"]
    assert explainer.section_steps("communication-business", "s-1-2")["steps"]


def test_inline_contract_foundations_and_syllabus_resolve(data, monkeypatch):
    root = practice.protocol_root()
    contract = json.loads(Path(practice.package_path(COURSE, root)).read_text(encoding="utf-8"))
    contract["unit0"] = json.loads((ROOT / "setup/unit0-math-foundations.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(practice, "_load_contract", lambda course, package, root: (contract, "test", None))
    index = practice.guide(COURSE)
    assert index["units"][0]["sections"][0]["id"] == "P0.1"
    assert index["units"][1]["sections"][0]["id"] == "s-1-1"
    foundation = explainer.section_steps(COURSE, "P0.1")
    syllabus = explainer.section_steps(COURSE, "s-1-1")
    assert foundation["title"] != syllabus["title"]
    assert foundation["steps"] != syllabus["steps"]
    for sid in ("s-1-1", "P0.1"):
        assert practice.start_steps(COURSE, sid)["status"] == "ready"


def test_published_omitted_section_does_not_shift_contract_alignment(data):
    root = practice.protocol_root()
    contract = json.loads(Path(practice.package_path(COURSE, root)).read_text(encoding="utf-8"))
    view = practice.learner_view_module(root).learner_view(contract)
    sections = view["units"][0]["sections"]
    sections[:] = [s for s in sections if s["id"] != "s-1-1"]
    second = next(s for s in sections if s["id"] == "s-1-2")
    worked = [node for node in practice._walk_view(second["blocks"]) if node.get("kind") == "worked"]
    assert worked
    for node in worked:
        node["data"]["question"]["text"] = "Section 1.2 published example"
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    assert explainer.section_steps(COURSE, "s-1-2")["question"] == "Section 1.2 published example"


@pytest.mark.parametrize("topic_id", ["s-1-1", None])
def test_inline_foundation_id_cannot_shadow_syllabus(data, monkeypatch, topic_id):
    root = practice.protocol_root()
    contract = json.loads(Path(practice.package_path(COURSE, root)).read_text(encoding="utf-8"))
    topic = {"title": "Foundation example", "worked_examples": [{"question": "Foundation question", "steps": ["First", "Second"]}],
             "exercises": [{"question": "Foundation quiz?", "answer": "Foundation answer"}]}
    if topic_id is not None:
        topic["id"] = topic_id
    contract["unit0"] = {"topics": [topic]}
    view = practice.learner_view_module(root).learner_view(contract)
    sid = practice.learner_view_module(root).foundation_section_id(topic)
    assert view["units"][0]["sections"][0]["id"] == sid
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (contract, "test", None))
    index = practice.guide(COURSE)
    assert index["units"][0]["sections"][0]["id"] == sid
    assert practice.scope_items(index, f"section:{sid}", "quiz")[0][0]["prompt"] == "Foundation quiz?"
    spec = explainer.section_steps(COURSE, sid)
    assert spec["question"] == "Foundation question"
    assert spec["pointer"].startswith(f"/unit-0-foundations/{sid}/")
    assert all(step["pointer"].startswith(f"/unit-0-foundations/{sid}/") for step in spec["steps"])
    assert explainer.section_steps(COURSE, "s-1-1")["question"] != "Foundation question"
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    assert practice.guide(COURSE)["units"][0]["sections"][0]["id"] == sid
    spec = explainer.section_steps(COURSE, sid)
    assert spec["question"] == "Foundation question"
    assert spec["pointer"].startswith(f"/unit-0-foundations/{sid}/")
    assert all(step["pointer"].startswith(f"/unit-0-foundations/{sid}/") for step in spec["steps"])
    assert explainer.section_steps(COURSE, "s-1-1")["question"] != "Foundation question"


def test_published_worked_steps_keep_numbers_reason_only_and_source_index(data, monkeypatch):
    contract = {"units": [{"number": "1", "sections": [{"number": "1.1", "worked_examples": [
        {"title": "Empty", "steps": []},
        {"title": "Numbered", "steps": [
            {"step": 2, "reason": "Conclude."},
            {"step": 1, "work": "Start."},
        ]},
    ]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (None, None, None))
    spec = explainer.section_steps(COURSE, "s-1-1")
    assert spec["pointer"] == "/units/0/sections/0/worked_examples/1"
    assert [step["work"] for step in spec["steps"]] == ["Start.", "Conclude."]
    assert spec["steps"][1]["reason"] == ""
    assert [step["pointer"] for step in spec["steps"]] == [
        "/units/0/sections/0/worked_examples/1/steps/1",
        "/units/0/sections/0/worked_examples/1/steps/0",
    ]
    assert practice.start_steps(COURSE, "s-1-1")["status"] == "ready"


def test_published_only_examples_without_syllabus_quizzes(data, monkeypatch):
    course = "communication-business"
    contract = {"unit0": {"topics": [{"id": "P0.1", "title": "Foundation", "worked_examples": [
        {"title": "Foundation worked", "steps": [{"work": "Foundation step"}]}]}]},
        "units": [{"number": "1", "sections": [{"number": "1.1", "title": "Syllabus",
        "worked_examples": [{"title": "Syllabus worked", "steps": [{"work": "Syllabus step"}]}]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    path = practice.published_view_path(course)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (None, None, None))
    assert practice.published_guide(course) is None
    for sid, title, work in [("s-1-1", "Syllabus worked", "Syllabus step"),
                             ("P0.1", "Foundation worked", "Foundation step")]:
        spec = explainer.section_steps(course, sid)
        assert spec["title"] == title and spec["steps"][0]["work"] == work


def test_python_example_is_identical_before_and_after_publishing(data):
    course = "python"
    root = practice.protocol_root()
    contract = json.loads(Path(practice.package_path(course, root)).read_text(encoding="utf-8"))
    before = explainer.section_steps(course, "s-20-2")
    view = practice.learner_view_module(root).learner_view(contract)
    path = practice.published_view_path(course)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    after = explainer.section_steps(course, "s-20-2")
    assert (after["title"], after["question"], after["pointer"]) == (before["title"], before["question"], before["pointer"])
    assert [s["pointer"] for s in after["steps"]] == [s["pointer"] for s in before["steps"]]


def test_published_sections_use_cache_without_rebuilding_contract(data, monkeypatch):
    root = practice.protocol_root()
    module = practice.learner_view_module(root)
    contract = json.loads(Path(practice.package_path(COURSE, root)).read_text(encoding="utf-8"))
    view = module.learner_view(contract)
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    calls = []
    original = explainer._published_sections
    monkeypatch.setattr(explainer, "_published_sections", lambda value: (calls.append(1), original(value))[1])
    monkeypatch.setattr(module, "learner_view", lambda *args: pytest.fail("published sections require no contract rebuild"))
    first = explainer._sections(COURSE)
    assert explainer._sections(COURSE) is first
    assert calls == [1]


def test_stale_syllabus_with_foundation_example_falls_back(data):
    course = "communication-business"
    contract = {"unit0": {"topics": [{"id": "CB0.1", "title": "Foundation", "worked_examples": [
        {"steps": [{"work": "Foundation step"}]}]}]},
        "units": [{"number": "1", "sections": [{"number": "1.1", "title": "Old"}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    path = practice.published_view_path(course)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    for sid in ("s-1-1", "s-1-2"):
        assert explainer.section_steps(course, sid)["steps"]


def test_published_problem_and_numbered_math_steps_survive(data, monkeypatch):
    contract = {"units": [{"number": "1", "sections": [{"number": "1.1", "worked_examples": [{
        "problem": "Find the result.", "steps": [
            {"step": 2, "action": "Finish.", "write": "b", "format": "math"},
            {"step": 1, "action": "Start.", "write": "a", "format": "math"},
        ]}]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (None, None, None))
    spec = explainer.section_steps(COURSE, "s-1-1")
    assert [s["work"] for s in spec["steps"]] == ["a", "b"]
    assert [s["n"] for s in spec["steps"]] == [1, 2]
    rendered = explainer.frames_view(spec)
    assert "Find the result." in rendered["question_html"]
    assert all("<math" in frame["work_html"] for frame in rendered["frames"])


def test_malformed_published_section_id_uses_contract(data):
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    contract = {"units": [{"number": "1", "sections": [{"number": "1.2", "worked_examples": [
        {"question": "Question?", "steps": [{"work": "Answer"}]}]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    view["units"][0]["sections"].append({"id": ["x"]})
    path.write_text(json.dumps(view), encoding="utf-8")
    assert explainer.section_steps(COURSE, SECTION_ID)["question"] == "Question?"


def test_shifted_published_ids_are_repaired_for_all_consumers(data):
    contract = {"unit0": {"topics": [{"title": "Foundation"}]}, "units": [{"number": "1", "sections": [
        {"number": "1.1", "title": "Syllabus", "worked_examples": [{"question": "Published question", "steps": ["Answer"]}]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    view["units"][0]["sections"][0]["id"] = "s-u1-1"
    view["units"][1]["sections"][0]["id"] = "s-u2-1"
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    assert practice.published_guide(COURSE)["units"][1]["sections"][0]["id"] == "s-1-1"
    rendered, source = render_bridge.guide_view(COURSE, data_root=data)
    assert source == "published" and rendered["units"][1]["sections"][0]["id"] == "s-1-1"
    assert rendered["units"][0]["sections"][0]["id"] == practice.learner_view_module(practice.protocol_root()).foundation_section_id({"title": "Foundation"})
    assert explainer.section_steps(COURSE, "s-1-1")["question"] == "Published question"


@pytest.mark.parametrize("units", [[], 42])
def test_empty_or_invalid_published_units_fall_back_to_contract(data, units):
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": units}), encoding="utf-8")
    assert explainer.section_steps(COURSE, "s-1-1")["steps"]


def test_published_blank_work_uses_math_write(data, monkeypatch):
    contract = {"units": [{"number": "1", "sections": [{"number": "1.1", "worked_examples": [
        {"question": "Square", "steps": [{"work": "", "write": "x^2", "format": "math"}]}]}]}]}
    view = practice.learner_view_module(practice.protocol_root()).learner_view(contract)
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(view), encoding="utf-8")
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (None, None, None))
    step = explainer.section_steps(COURSE, "s-1-1")["steps"][0]
    assert step["work"] == "x^2" and step["format"] == "math"


def test_malformed_published_sections_fall_back_to_contract(data):
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": [{"id": "u1", "sections": 42}]}), encoding="utf-8")
    spec = explainer.section_steps(COURSE, "s-1-1")
    assert spec and spec["section_id"] == "s-1-1"


def test_malformed_nested_published_fields_are_skipped():
    view = {"units": [{"sections": [{"id": "s-1-1", "blocks": [
        {"kind": "worked", "data": {"steps": 42, "setup": 42, "reveal": 42, "after": 42}},
        {"kind": "table", "data": {"title": "procedure", "rows": 42}}]}]}]}
    assert explainer._published_sections(view)[0][3]["worked_examples"] == []


def test_malformed_definition_rest_does_not_break_explainer(data):
    path = practice.published_view_path(COURSE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"units": [{"id": "u1", "sections": [{"id": "s-1-1", "blocks": [
        {"kind": "def", "data": {"term": {"text": "Term", "atom": "/term"}, "rest": 42}}]}]}]}), encoding="utf-8")
    assert explainer.section_steps(COURSE, "s-1-1")["steps"]


@pytest.mark.parametrize("published", [False, True])
@pytest.mark.parametrize("anonymous", [False, True, "duplicate-title"])
def test_foundation_reorder_preserves_step_sets_and_history(data, monkeypatch, published, anonymous):
    root = practice.protocol_root()
    contract = json.loads(Path(practice.package_path(COURSE, root)).read_text(encoding="utf-8"))
    contract["unit0"] = {"topics": [
        {"id": sid, "title": sid, "worked_examples": [{"question": sid, "steps": [f"{sid} first", f"{sid} second"]}]}
        for sid in ("P0.1", "P0.2")]}
    if anonymous:
        for topic in contract["unit0"]["topics"]:
            topic.pop("id")
            if anonymous == "duplicate-title":
                topic["title"] = "Shared title"
    module = practice.learner_view_module(root)
    ids = [module.foundation_section_id(topic, disambiguate=anonymous == "duplicate-title") if anonymous else topic["id"] for topic in contract["unit0"]["topics"]]
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (contract, "test", None))
    path = practice.published_view_path(COURSE)
    if published:
        path.parent.mkdir(parents=True)
    def publish():
        if published:
            path.write_text(json.dumps(practice.learner_view_module(root).learner_view(contract)), encoding="utf-8")
        explainer._CACHE.clear()
        practice._PUBLISHED_GUIDES.clear()
    publish()
    if anonymous:
        practice.atomic_write_json(practice.steps_path(), {"schema": practice.STEPS_SCHEMA, "courses": {COURSE: {
            "/unit-0-foundations/s-u0-1/worked_examples/0": {"fade": 2, "passes": 7, "misses": 0, "history": []}}}})
    before = {sid: practice.start_steps(COURSE, sid) for sid in ids}
    assert all(result["fade"]["passes"] == 0 for result in before.values())
    practice.answer_step(before[ids[0]]["set"]["set_id"], before[ids[0]]["asked"][0], "good")
    contract["unit0"]["topics"].reverse()
    publish()
    after = {sid: practice.start_steps(COURSE, sid) for sid in ids}
    for sid in before:
        assert [i["card_id"] for i in before[sid]["set"]["items"]] == [i["card_id"] for i in after[sid]["set"]["items"]]
        assert before[sid]["set"]["set_id"] == after[sid]["set"]["set_id"]
    assert after[ids[0]]["fade"]["passes"] == 1
    assert after[ids[1]]["fade"]["passes"] == 0
    assert len([s for s in practice.list_sets(COURSE)["sets"] if s["kind"] == "steps"]) == 2


def test_malformed_contract_collections_and_foundation_title(data, monkeypatch):
    contract = {"units": 42, "unit0": {"topics": [{"title": 42, "worked_examples": [
        {"question": "Question", "steps": ["First", "Second"]}]}]}}
    monkeypatch.setattr(practice, "_load_contract", lambda *args: (contract, "test", None))
    index = practice.guide(COURSE)
    sid = index["units"][0]["sections"][0]["id"]
    assert practice.start_steps(COURSE, sid)["status"] == "ready"
    assert practice.learner_view_module(practice.protocol_root()).learner_view(contract)["units"][0]["sections"]
