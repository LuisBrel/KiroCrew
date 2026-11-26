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
