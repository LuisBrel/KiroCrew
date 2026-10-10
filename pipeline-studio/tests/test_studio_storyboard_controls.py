"""R31 T6 (scope add from the conductor, after R31 U): the Storyboard tab's run controls carry the
data-run-control attribute, and its stage-gate tablist uses tabs.mjs (aria-selected only, roving
tabIndex, Left/Right wrap, Home/End; Up/Down still move, the list is vertical).

The real storyboard.mjs runs on the DOM stand-in of tests/test_studio_storyboard_ui.py; nothing is sent.
"""
from __future__ import annotations

import re

from test_studio_storyboard_ui import UI, full_example, run_ui  # noqa: E402  (skips without the engine)

ATTRIBUTE = '"data-run-control": ""'
# The 22 labels storyboard.mjs was matched by in run_controls.mjs RUN_CONTROL_LABELS before R31 T6.
FORMER_LABELS = ["Pick take", "Lock", "Unlock", "Retake", "Animate", "Approve shot", "Remove approval for shot",
                 "Split shot", "Resolve note", "Pin note", "Pin note and retake", "Create board", "Start retake",
                 "Start", "Add scene", "Generate all frames", "Animate all approved", "Generate final voice",
                 "Add music", "Cut", "Continuous", "In-between"]
SOURCE = (UI / "storyboard.mjs").read_text(encoding="utf-8")


def test_every_former_label_is_rendered_by_a_marked_call_site():
    lines = SOURCE.splitlines()
    for label in FORMER_LABELS:
        rendered = re.compile(r'"' + re.escape(label) + r'(?:"|[ :])')
        hits = [line for line in lines if rendered.search(line) and ATTRIBUTE in line]
        assert hits, f"no marked control renders {label!r}"


def test_the_marked_call_sites_are_exactly_these():
    assert SOURCE.count(ATTRIBUTE) == 25
    assert '"data-run-control": "true"' not in SOURCE


MARKED_IN_VIEW = r"""
const ref = { board: DATA.board };
serve(ref, (method, path) => { if (method === "GET" && path === API + "/assets") return { assets: [] }; });
await mount();
const former = DATA.labels;
const labelOf = (n) => String(n.props["aria-label"] || text(n)).replace(/\s+/g, " ").trim();
const matches = (label) => former.some((entry) => label === entry || label.startsWith(entry + " ") || label.startsWith(entry + ":"));
const view = () => findAll((n) => (n.type === "button" || n.type === "input") && matches(labelOf(n)))
  .map((n) => [labelOf(n), n.props["data-run-control"] === undefined ? null : n.props["data-run-control"]]);
const out = { frames: view() };
await click(gateTab("Motion"));
out.motion = view();
await click(gateTab("Story"));
out.story = view();
finish(out);
"""


def test_every_rendered_control_with_a_former_label_carries_the_attribute(tmp_path):
    out = run_ui(tmp_path, MARKED_IN_VIEW, {"board": full_example(), "labels": FORMER_LABELS})
    for gate in ("frames", "motion", "story"):
        assert out[gate], gate
        assert [label for label, mark in out[gate] if mark != ""] == [], gate
    assert [label for label, _ in out["frames"]] == [
        "Lock frames", "Generate all frames", "Retake start frame f01", "Unlock start frame f01",
        "Pick take t12 for end frame f02", "Retake end frame f02", "Lock end frame f02", "Remove approval for shot 01",
        "Cut", "Continuous", "In-between", "Pick take t12 for start frame f02", "Retake start frame f02",
        "Lock start frame f02", "Approve shot 02", "Resolve note n07"]


GATES = r"""
const ref = { board: DATA };
serve(ref);
await mount();
const list = () => findAll((n) => n.props.role === "tablist" && n.props["aria-label"] === "Stage gates")[0];
const gates = () => findAll((n) => n.type === "button" && n.props.role === "tab" && String(n.props.className).startsWith("vs-gate"))
  .map((n) => ({ id: n.props["data-tab"], selected: n.props["aria-selected"], tabIndex: n.props.tabIndex, pressed: n.props["aria-pressed"] === undefined ? null : n.props["aria-pressed"] }));
const selected = () => gates().filter((g) => g.selected === true).map((g) => g.id);
const before = gates();
const seen = [];
let prevented = 0;
for (const key of ["End", "ArrowRight", "ArrowLeft", "Home", "ArrowDown", "ArrowUp", "Tab", "a"]) {
  list().props.onKeyDown({ key, preventDefault() { prevented += 1; }, currentTarget: { querySelector: () => null } });
  await R.flush();
  seen.push([key, ...selected()]);
}
finish({ before, seen, prevented, orientation: list().props["aria-orientation"] });
"""


def test_the_stage_gates_rove_with_tabs_mjs(tmp_path):
    out = run_ui(tmp_path, GATES, full_example())
    assert out["before"] == [
        {"id": "story", "selected": False, "tabIndex": -1, "pressed": None},
        {"id": "frames", "selected": True, "tabIndex": 0, "pressed": None},
        {"id": "motion", "selected": False, "tabIndex": -1, "pressed": None},
        {"id": "finish", "selected": False, "tabIndex": -1, "pressed": None},
    ]
    assert out["seen"] == [["End", "finish"], ["ArrowRight", "story"], ["ArrowLeft", "finish"], ["Home", "story"],
                           ["ArrowDown", "frames"], ["ArrowUp", "story"], ["Tab", "story"], ["a", "story"]]
    assert out["prevented"] == 6
    assert out["orientation"] == "vertical"


def test_the_gate_tablist_is_built_from_tabs_mjs():
    assert 'import { tabListKeyDown, tabProps } from "./tabs.mjs";' in SOURCE
    assert re.findall(r"""role: ["']tab["']""", SOURCE) == []
    assert len(re.findall(r"\.\.\.tabProps\(item\.id, gateId\)", SOURCE)) == 1
    assert len(re.findall(r"tabListKeyDown\(GATE_IDS, gateId, ", SOURCE)) == 1
