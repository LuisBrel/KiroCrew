"""VPC Storyboard tab (R29 U1, P4 S7), executed in Node with a fake fetch and a minimal React hook renderer.

The backend does not exist yet, so every route answers from a scripted fake that follows contract R29-v1.
The stale{} map is always the server's: these tests feed it and check that the UI only shows it.
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import sys as _r30_sys  # R30 M2 plumbing: the engine is not in this package
from pathlib import Path as _R30Path
import pytest as _r30_pytest
_r30_sys.path.insert(0, str(_R30Path(__file__).resolve().parent))
from studio_support import ENGINE as _R30_ENGINE  # noqa: E402
if _R30_ENGINE is None:
    _r30_pytest.skip("needs the video-pipeline engine: set PIPELINE_STUDIO_REPO", allow_module_level=True)
_r30_sys.path.insert(0, str(_R30_ENGINE))
from pipeline import studio_models

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui" / "dist" / "production"
SRC = DIST = UI  # R30 M2 plumbing: Pipeline Studio ships one prebuilt copy, no ui/src
API = "/apps/pipeline-studio/api/studio"
CONTINUOUS_WHY = "Continuous link: the two shots already share one frame, so there is nothing to bridge."
CUT_WHY = "Cut link: set it to In-between in the Frames stage first."

REACT_STUB = r"""
export const Fragment = Symbol.for("react.fragment");
const store = new Map();
let frame = null, dirty = false, effects = [];
function flat(list, out = []) {
  for (const c of list) { if (Array.isArray(c)) flat(c, out); else if (c !== null && c !== undefined && c !== false && c !== true) out.push(c); }
  return out;
}
export function createElement(type, props, ...children) { return { type, props: props || {}, children: flat(children) }; }
const same = (a, b) => Array.isArray(a) && Array.isArray(b) && a.length === b.length && a.every((v, i) => Object.is(v, b[i]));
function cell() { if (!frame) throw new Error("hook outside render"); const i = frame.index++; return [frame.hooks, i]; }
export function useState(initial) {
  const [hooks, i] = cell();
  if (!(i in hooks)) {
    const c = { value: typeof initial === "function" ? initial() : initial };
    c.set = (next) => { const v = typeof next === "function" ? next(c.value) : next; if (!Object.is(v, c.value)) { c.value = v; dirty = true; } };
    hooks[i] = c;
  }
  return [hooks[i].value, hooks[i].set];
}
export function useRef(initial) { const [hooks, i] = cell(); if (!(i in hooks)) hooks[i] = { current: initial }; return hooks[i]; }
export function useMemo(fn, deps) { const [hooks, i] = cell(); const c = hooks[i]; if (c && same(c.deps, deps)) return c.value; hooks[i] = { value: fn(), deps }; return hooks[i].value; }
export function useCallback(fn, deps) { return useMemo(() => fn, deps); }
export function useEffect(fn, deps) {
  const [hooks, i] = cell();
  const c = hooks[i] || (hooks[i] = { effect: true, deps: undefined, cleanup: undefined, ran: false });
  if (!c.ran || !deps || !same(c.deps, deps)) { c.deps = deps; effects.push([c, fn]); }
}
export const useLayoutEffect = useEffect;
const childPath = (path, c, i) => path + "/" + (c && typeof c === "object" && c.props && c.props.key !== undefined && c.props.key !== null ? "k" + String(c.props.key) : String(i));
function expand(node, path, seen) {
  if (node === null || node === undefined || typeof node === "boolean") return null;
  if (typeof node !== "object") return String(node);
  if (Array.isArray(node)) return { type: "#list", props: {}, children: node.map((n, i) => expand(n, childPath(path, n, i), seen)).filter((x) => x !== null) };
  if (typeof node.type === "function") {
    const key = path + ">" + (node.type.name || "anon");
    seen.add(key);
    let hooks = store.get(key);
    if (!hooks) { hooks = []; store.set(key, hooks); }
    const previous = frame;
    frame = { hooks, index: 0 };
    let out;
    try { out = node.type({ ...node.props, children: node.children.length ? node.children : node.props.children }); } finally { frame = previous; }
    return expand(out, key, seen);
  }
  const type = node.type === Fragment ? "#fragment" : node.type;
  return { type, props: node.props, children: node.children.map((c, i) => expand(c, childPath(path, c, i), seen)).filter((x) => x !== null) };
}
export const __test = {
  root: null, tree: null,
  renderOnce() {
    const seen = new Set();
    dirty = false; effects = [];
    this.tree = expand(this.root, "root", seen);
    for (const [key, hooks] of [...store]) {
      if (seen.has(key)) continue;
      for (const c of hooks) if (c && c.effect && c.cleanup) { try { c.cleanup(); } catch { /* unmount */ } }
      store.delete(key);
    }
    const run = effects; effects = [];
    for (const [c, fn] of run) { if (c.cleanup) c.cleanup(); const r = fn(); c.cleanup = typeof r === "function" ? r : undefined; c.ran = true; }
    return this.tree;
  },
  async flush(limit = 300) {
    for (let i = 0; i < limit; i++) {
      this.renderOnce();
      for (let k = 0; k < 4; k++) await new Promise((r) => setTimeout(r, 0));
      if (!dirty) return this.tree;
    }
    throw new Error("render did not settle");
  },
};
"""

SDK_STUB = "export function useAppApi() { return globalThis.__api; }\n"

COMMON = r"""
import fs from "node:fs";
import { createElement as h, __test as R } from "react";
const API = "/apps/pipeline-studio/api/studio";
const calls = [];
function apiError(status, payload) {
  const error = new Error(String(payload.error || "HTTP " + status));
  error.name = "ApiError"; error.status = status; error.body = JSON.stringify(payload);
  return error;
}
let route = () => { throw apiError(404, { error: "not_found" }); };
globalThis.__api = {
  get: async (path) => { calls.push({ method: "GET", path }); return route("GET", path, null); },
  post: async (path, body) => { const copy = JSON.parse(JSON.stringify(body)); calls.push({ method: "POST", path, body: copy }); return route("POST", path, copy); },
};
globalThis.window = globalThis;
const clone = (value) => JSON.parse(JSON.stringify(value));
function walk(node, fn) { if (!node || typeof node !== "object") return; fn(node); for (const child of node.children || []) walk(child, fn); }
function findAll(predicate) { const out = []; walk(R.tree, (node) => { if (node.props && predicate(node)) out.push(node); }); return out; }
function text(node) { if (typeof node === "string") return node; if (!node) return ""; return (node.children || []).map(text).join(""); }
const allText = () => text(R.tree);
const byLabel = (label) => findAll((node) => node.props["aria-label"] === label);
function button(label, { index = 0, aria = false } = {}) {
  const list = findAll((node) => node.type === "button" && (aria ? node.props["aria-label"] === label : text(node) === label));
  if (!list[index]) throw new Error("no button " + label + " (found " + list.length + ")");
  return list[index];
}
const fakeEvent = (node, extra) => ({ preventDefault() {}, stopPropagation() {}, target: node, currentTarget: node, ...(extra || {}) });
async function click(node) { await node.props.onClick(fakeEvent(node)); return R.flush(); }
async function change(node, value) { await node.props.onChange({ target: { value } }); return R.flush(); }
async function blur(node, value) { await node.props.onBlur({ target: { value } }); return R.flush(); }
const posts = (suffix) => calls.filter((c) => c.method === "POST" && c.path === API + suffix).map((c) => c.body);
const gets = (prefix) => calls.filter((c) => c.method === "GET" && c.path.startsWith(API + prefix)).map((c) => c.path);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const live = () => text(findAll((node) => node.props.className === "vs-live")[0]);
const gateTab = (name) => findAll((node) => node.type === "button" && node.props.role === "tab" && node.props.className.startsWith("vs-gate") && text(node).includes(name))[0];
function finish(value) { fs.writeFileSync(process.env.OUT_FILE, JSON.stringify(value)); process.exit(0); }
const { default: StoryboardPage } = await import(process.env.UI_DIR + "/storyboard.mjs");
async function mount(props) { R.root = h(StoryboardPage, { pollMs: 25, ...(props || {}) }); return R.flush(); }
function serve(boardRef, extra) {
  route = (method, path, body) => {
    if (path === API + "/storyboard") return { projects: [{ project_id: boardRef.board.project_id, title: boardRef.board.title, revision: boardRef.board.revision, updated_at: boardRef.board.updated_at }] };
    if (path === API + "/storyboard?project=" + boardRef.board.project_id) return { storyboard: clone(boardRef.board) };
    if (extra) { const value = extra(method, path, body); if (value !== undefined) return value; }
    throw apiError(404, { error: "not_found" });
  };
}
"""

# storyboard-staged-flow.md §2b, verbatim (the four omitted takes stay omitted here).
EXAMPLE = json.loads(r"""
{
  "schema": "vpc.storyboard.v1",
  "project_id": "ada-lovelace-60s",
  "title": "Ada Lovelace, the first programmer",
  "revision": 37,
  "updated_at": "2026-10-06T08:10:00+02:00",
  "canvas": {"width": 1152, "height": 640, "fps": 24, "aspect": "16:9", "set_by": "motion_model",
             "changes": ["1280x720 -> 1152x640: MiniMax-H3 needs width and height divisible by 32"]},
  "models": {"frames": "qwen-image-2.1", "motion": "minimax-h3-i2v-turbo",
             "in_between": "minimax-h3-flf2v-turbo", "voice_scratch": "macos-say",
             "voice_final": "voxcpm2", "music": null},
  "stages": {"story": {"state": "locked", "locked_at": "2026-10-06T07:52:00+02:00", "locked_revision": 12},
             "frames": {"state": "open", "locked_at": null, "locked_revision": null},
             "motion": {"state": "not_started", "locked_at": null, "locked_revision": null},
             "voice": {"state": "not_started", "locked_at": null, "locked_revision": null},
             "edit": {"state": "not_started", "locked_at": null, "locked_revision": null},
             "delivery": {"state": "not_started", "locked_at": null, "locked_revision": null}},
  "acts": [{"id": "act-1", "title": "A curious child", "scene_ids": ["s01", "s02"]}],
  "scenes": [
    {"id": "s01", "number": 1, "act_id": "act-1", "title": "At the desk",
     "description": "Young Victorian woman at a writing desk, one candle, notebook open.",
     "what_moves": "She writes, the flame flickers, she lifts her head.",
     "narration": "In 1843 Ada Lovelace wrote the first published program.",
     "duration_s": 4.458, "shot_ids": ["s01a"], "source": {"decomposer_shot_id": 1, "recipe_nodes": ["art-01", "motion-01", "voice-01"]}},
    {"id": "s02", "number": 2, "act_id": "act-1", "title": "The engine notes",
     "description": "Close on her notes: circles, columns, a table of operations.",
     "what_moves": "Camera drifts across the page; ink lines catch the light.",
     "narration": "Her notes on Babbage's engine ran longer than the paper itself.",
     "duration_s": 4.458, "shot_ids": ["s02a"], "source": {"decomposer_shot_id": 2, "recipe_nodes": []}}
  ],
  "shots": {
    "s01a": {"id": "s01a", "scene_id": "s01", "index": 0, "technique": "flf", "start_frame": "f01", "end_frame": "f02",
             "duration_s": 4.458, "approved": true,
             "motion": {"take_ids": ["t40"], "picked": "t40", "locked": false},
             "voice": {"take_ids": ["t05"], "picked": "t05", "locked": false}},
    "s02a": {"id": "s02a", "scene_id": "s02", "index": 0, "technique": "i2v", "start_frame": "f02", "end_frame": null,
             "duration_s": 4.458, "approved": false,
             "motion": {"take_ids": [], "picked": null, "locked": false},
             "voice": {"take_ids": ["t06"], "picked": "t06", "locked": false}}
  },
  "frames": {
    "f01": {"id": "f01", "prompt": "…", "negative_prompt": "…", "seed": 700201, "used_by": ["s01a.start"],
            "take_ids": ["t11"], "picked": "t11", "locked": true},
    "f02": {"id": "f02", "prompt": "…", "negative_prompt": "…", "seed": 700202, "used_by": ["s01a.end", "s02a.start"],
            "take_ids": ["t12", "t44"], "picked": "t44", "locked": false}
  },
  "links": [{"id": "l-s01a-s02a", "from_shot": "s01a", "to_shot": "s02a", "mode": "continuous", "in_between": null}],
  "takes": {
    "t44": {"id": "t44", "kind": "frame", "owner": "f02", "run_id": "studio:9f2c…", "node_id": "art-02",
            "status": "complete",
            "output": {"path": "nodes/art-02/out.png", "sha256": "…", "bytes": 1810233, "media_type": "image"},
            "model_id": "qwen-image-2.1", "workflow_id": "broll_image_illustrated", "seed": 700212,
            "settings_sha256": "…", "prompt_sha256": "…",
            "prompt_delta": "Fix: keep the candle at the desk edge, not in her hand.",
            "notes_applied": ["n07"], "built_from": {"start_take": null, "end_take": null, "text_sha256": "…"},
            "elapsed_s": 131, "created_at": "2026-10-06T08:05:00+02:00", "production_approved": false},
    "t40": {"id": "t40", "kind": "motion", "owner": "s01a", "run_id": "studio:71aa…", "node_id": "motion-01",
            "status": "complete", "output": {"path": "nodes/motion-01/out.mp4", "sha256": "…", "bytes": 6120044, "media_type": "video"},
            "model_id": "minimax-h3-flf2v-turbo", "workflow_id": "minimax_h3_flf2v_turbo_fast", "seed": 700301,
            "settings_sha256": "…", "prompt_sha256": "…", "prompt_delta": "", "notes_applied": [],
            "built_from": {"start_take": "t11", "end_take": "t12", "text_sha256": null},
            "elapsed_s": 662, "created_at": "2026-10-06T07:58:00+02:00", "production_approved": false}
  },
  "notes": [{"id": "n07", "target": {"scene": "s02", "shot": "s02a", "stage": "frames", "item": "f02", "take": "t12"},
             "region": [0.62, 0.18, 0.2, 0.5], "time_s": null,
             "text": "Keep the candle at the desk edge, not in her hand.",
             "status": "applied", "applied_in_take": "t44", "created_at": "2026-10-06T08:01:00+02:00"}],
  "stale": {"s01a.motion": {"reason": "end frame f02 changed (t12 → t44)", "kind": "upstream", "since_revision": 37}}
}
""")


def _take(take_id, kind, owner, media, path, status="complete", **extra):
    take = {"id": take_id, "kind": kind, "owner": owner, "run_id": "studio:r29-fixture", "node_id": owner, "status": status,
            "output": {"path": path, "sha256": "0" * 64, "bytes": 1000, "media_type": media},
            "model_id": "qwen-image-2.1", "workflow_id": "fixture", "seed": 1, "settings_sha256": "0" * 64, "prompt_sha256": "0" * 64,
            "prompt_delta": "", "notes_applied": [], "built_from": {"start_take": None, "end_take": None, "text_sha256": None},
            "elapsed_s": 120, "created_at": "2026-10-06T07:00:00+02:00", "production_approved": False,
            "progress": None, "failure": None, "compare_id": None, "batch_id": None}
    take.update(extra)
    return take


def full_example():
    """§2b plus the four takes it omits for length, so every take id on the board resolves."""
    board = copy.deepcopy(EXAMPLE)
    board["takes"].update({
        "t05": _take("t05", "voice_scratch", "s01a", "audio", "nodes/voice-01/out.wav"),
        "t06": _take("t06", "voice_scratch", "s02a", "audio", "nodes/voice-02/out.wav"),
        "t11": _take("t11", "frame", "f01", "image", "nodes/art-01/out.png"),
        "t12": _take("t12", "frame", "f02", "image", "nodes/art-02/take-a.png"),
    })
    return board


def run_ui(tmp_path, scenario, data=None, modules=SRC):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required to execute the Storyboard tab")
    react = tmp_path / "node_modules" / "react"
    sdk = tmp_path / "node_modules" / "@kirocrew" / "app-sdk"
    for folder, body in ((react, REACT_STUB), (sdk, SDK_STUB)):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "package.json").write_text(json.dumps({"name": folder.name, "type": "module", "main": "index.js"}), encoding="utf-8")
        (folder / "index.js").write_text(body, encoding="utf-8")
    ui = tmp_path / "ui"
    ui.mkdir(exist_ok=True)
    for module in modules.glob("*.mjs"):
        shutil.copyfile(module, ui / module.name)
    out = tmp_path / "out.json"
    script = ("const DATA = " + json.dumps(data) + ";\n" + COMMON + "\ntry {\n" + scenario
              + "\n} catch (error) { finish({ __error: String((error && error.stack) || error) }); }\n")
    (tmp_path / "run.mjs").write_text(script, encoding="utf-8")
    env = {**os.environ, "OUT_FILE": str(out), "UI_DIR": "./ui"}
    result = subprocess.run([node, "run.mjs"], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=90)
    if not out.exists():
        raise AssertionError(result.stdout + result.stderr)
    value = json.loads(out.read_text(encoding="utf-8"))
    assert "__error" not in value, value["__error"]
    return value



def test_storyboard_tab_is_registered_and_renders_the_page(tmp_path):
    studio = (SRC / "studio.mjs").read_text(encoding="utf-8")
    assert '["storyboard", "Storyboard"]' in studio
    assert 'import StoryboardPage from "./storyboard.mjs";' in studio
    out = run_ui(tmp_path, r"""
const { default: Studio } = await import(process.env.UI_DIR + "/studio.mjs");
route = (method, path) => { if (path === API + "/storyboard") return { projects: [] }; throw apiError(404, { error: "not_found" }); };
R.root = h(Studio, {});
await R.flush();
const tabs = () => findAll((node) => node.type === "button" && node.props.className === "vps-tab");
const before = findAll((node) => node.props.className === "vs-studio").length;
await click(tabs().find((node) => text(node) === "Storyboard"));
finish({ labels: tabs().map(text), before, after: findAll((node) => node.props.className === "vs-studio").length,
  selected: tabs().filter((node) => node.props["aria-selected"]).map(text), listGets: gets("/storyboard"), empty: allText().includes("No storyboards yet") });
""")
    assert out["labels"] == ["Creative workflows", "History & biography", "Storyboard", "Compare", "Gates & review", "Publish",
                             "Analytics"]
    assert (out["before"], out["after"]) == (0, 1)
    assert out["selected"] == ["Storyboard"]
    assert out["listGets"] == [API + "/storyboard"]
    assert out["empty"] is True


def test_section_2b_example_renders_in_board_filmstrip_and_timeline(tmp_path):
    out = run_ui(tmp_path, r"""
const ref = { board: DATA };
serve(ref);
await mount();
const view = (label) => byLabel(label).length;
const result = { board: {
  view: view("Board"), cards: findAll((n) => n.type === "h3").map(text), acts: findAll((n) => n.type === "h2").map(text),
  crumb: allText().includes("Frames") && allText().includes("revision 37"),
  links: findAll((n) => n.props.className === "vs-link").map((n) => n.props["aria-label"]),
  pressed: findAll((n) => n.type === "button" && n.props["aria-pressed"] === "true" && ["Cut", "Continuous", "In-between"].includes(text(n))).map(text),
  sceneBadges: findAll((n) => n.props.className === "vs-badge warn").map(text),
  omitted: findAll((n) => n.type === "li" && text(n).startsWith("Take t12")).map(text) } };
await click(button("Filmstrip"));
const cells = () => findAll((n) => n.props.className === "vs-cell");
result.filmstrip = { view: view("Filmstrip"), cells: cells().map((n) => n.props["aria-label"]), joints: findAll((n) => n.props.className === "vs-joint").map((n) => n.props["aria-label"]),
  selectedCard: findAll((n) => n.type === "h3").map(text) };
const first = cells()[0];
first.props.onKeyDown(fakeEvent(first, { key: "ArrowRight" }));
await R.flush();
result.afterArrow = cells().map((n) => n.props["aria-pressed"]);
await click(button("Timeline"));
result.timeline = { view: view("Timeline"), segs: findAll((n) => n.type === "button" && /^vs-seg /.test(String(n.props.className)))
  .map((n) => [n.props["aria-label"], n.props.style.flex, n.props["aria-pressed"]]), marks: findAll((n) => n.props.className === "vs-mark").map((n) => n.props["aria-label"]),
  selectedCard: findAll((n) => n.type === "h3").map(text) };
const seg = findAll((n) => n.type === "button" && /^vs-seg /.test(String(n.props.className)))[1];
seg.props.onKeyDown(fakeEvent(seg, { key: "Home" }));
await R.flush();
result.afterHome = findAll((n) => n.type === "button" && /^vs-seg /.test(String(n.props.className))).map((n) => n.props["aria-pressed"]);
finish(result);
""", EXAMPLE)
    board = out["board"]
    assert board["view"] == 1
    assert board["cards"] == ["01 · At the desk", "02 · The engine notes"]
    assert board["acts"] == ["A curious child"]
    assert board["crumb"] is True
    assert board["links"] == ["Link 01 to 02"]
    assert board["pressed"] == ["Continuous"]
    assert board["sceneBadges"] == ["1 stale"]
    assert board["omitted"] == ["Take t12details not in this board"] * 2
    assert out["filmstrip"]["view"] == 1
    assert out["filmstrip"]["cells"] == ["Scene 01, At the desk, stale", "Scene 02, The engine notes, not animated"]
    assert out["filmstrip"]["joints"] == ["link continuous"]
    assert out["filmstrip"]["selectedCard"] == ["01 · At the desk"]
    assert out["afterArrow"] == ["false", "true"]
    assert out["timeline"]["view"] == 1
    assert out["timeline"]["segs"] == [["Shot 01, 4.5 seconds, stale", "4.458 1 0", "false"],
                                       ["Shot 02, 4.5 seconds, not animated", "4.458 1 0", "true"]]
    assert out["timeline"]["marks"] == ["link continuous"]
    assert out["timeline"]["selectedCard"] == ["02 · The engine notes"]
    assert out["afterHome"] == ["true", "false"]


def test_pick_sends_the_exact_edit_payload_and_a_revision_mismatch_reloads(tmp_path):
    out = run_ui(tmp_path, r"""
const ref = { board: DATA };
let reply = null;
serve(ref, (method, path, body) => (path === API + "/storyboard/edit" ? reply(body) : undefined));
await mount();
reply = () => { const next = clone(ref.board); next.revision = 38; next.frames.f02.picked = "t12"; ref.board = next; return { storyboard: clone(next) }; };
await click(button("Pick take t12 for start frame f02", { aria: true }));
const first = posts("/storyboard/edit");
const at38 = allText().includes("revision 38");
reply = () => { const next = clone(ref.board); next.revision = 40; ref.board = next; throw apiError(409, { error: "revision_mismatch", revision: 40 }); };
const before = gets("/storyboard?project=").length;
await click(button("Pick take t44 for start frame f02", { aria: true }));
finish({ first, at38, second: posts("/storyboard/edit")[1], reloads: gets("/storyboard?project=").length - before, message: live(), at40: allText().includes("revision 40") });
""", full_example())
    assert out["first"] == [{"project": "ada-lovelace-60s", "base_revision": 37, "ops": [{"op": "pick_take", "item": "f02", "take": "t12"}]}]
    assert out["at38"] is True
    assert out["second"] == {"project": "ada-lovelace-60s", "base_revision": 38, "ops": [{"op": "pick_take", "item": "f02", "take": "t44"}]}
    assert out["reloads"] == 1
    assert out["message"] == ("The board changed elsewhere (now revision 40). Reloaded it at revision 40; "
                              "your change was not applied, so make it again.")
    assert out["at40"] is True


STALE_SCENARIO = r"""
serve({ board: DATA });
await mount();
await click(gateTab("Motion"));
const badges = findAll((n) => n.props.className === "vs-badge warn" && text(n).startsWith("stale"));
finish({ badges: badges.map(text), titles: badges.map((n) => n.props.title), flags: findAll((n) => n.props.className === "flag vs-badge warn").map(text) });
"""


@pytest.mark.parametrize("locked, prefix", [(None, "stale"), (False, "stale"), (True, "stale · locked")])
def test_server_stale_entry_shows_its_badge_and_reason(tmp_path, locked, prefix):
    board = full_example()
    if locked is not None:
        board["stale"]["s01a.motion"]["locked"] = locked
    out = run_ui(tmp_path, STALE_SCENARIO, board)
    assert out["badges"] == [prefix + ": end frame f02 changed (t12 → t44)"]
    assert out["titles"] == ["end frame f02 changed (t12 → t44)"]
    assert out["flags"] == []


def test_ui_shows_no_staleness_the_server_did_not_send(tmp_path):
    board = full_example()
    board["stale"] = {}  # t40 was built from t12 while f02 now picks t44: only the server may call that stale.
    out = run_ui(tmp_path, STALE_SCENARIO, board)
    assert out == {"badges": [], "titles": [], "flags": []}


def _motion_open(mode):
    board = full_example()
    board["stages"]["frames"] = {"state": "locked", "locked_at": "2026-10-06T09:00:00+02:00", "locked_revision": 36}
    board["stages"]["motion"] = {"state": "open", "locked_at": None, "locked_revision": None}
    board["links"][0]["mode"] = mode
    if mode == "in_between":
        board["links"][0]["in_between"] = {"prompt": "", "duration_s": 2.0, "take_ids": [], "picked": None, "locked": False}
        board["frames"]["f02"]["used_by"] = ["s01a.end"]
        board["frames"]["f03"] = {"id": "f03", "prompt": "p", "negative_prompt": "", "seed": 3, "used_by": ["s02a.start"],
                                  "take_ids": ["t13"], "picked": "t13", "locked": False}
        board["takes"]["t13"] = _take("t13", "frame", "f03", "image", "nodes/art-03/out.png")
        board["shots"]["s02a"]["start_frame"] = "f03"
    return board


PLAN = {"plan_sha256": "a" * 64, "runs": 1, "nodes": 3, "chunks": [{"index": 0, "nodes": 3, "items": ["l-s01a-s02a.in_between"]}],
        "seconds": {"low": 600, "high": 780}, "basis": ["H3 motion ~11 min per 4.458 s shot (measured); in-between assumed equal (inferred)"],
        "cost": {"currency": "USD", "amount": 0, "quote_required": False}, "approvals_required": [], "skipped": []}


@pytest.mark.parametrize("mode, disabled, reason", [
    ("continuous", True, CONTINUOUS_WHY),
    ("cut", True, CUT_WHY),
    ("in_between", False, None),
])
def test_link_mode_controls_animate_in_between_and_says_why(tmp_path, mode, disabled, reason):
    out = run_ui(tmp_path, r"""
serve({ board: DATA.board }, (method, path) => (path === API + "/storyboard/plan" ? DATA.plan : undefined));
await mount();
const go = button("Animate in-between 01→02");
const describedBy = go.props["aria-describedby"] || null;
const reason = describedBy ? text(findAll((n) => n.props.id === describedBy)[0]) : null;
const result = { gate: allText().includes("Stage 3 of 4"), disabled: !!go.props.disabled, describedBy, reason };
if (!go.props.disabled) { await click(go); result.plan = posts("/storyboard/plan"); result.panel = byLabel("Estimate before this run").length; }
finish(result);
""", {"board": _motion_open(mode), "plan": PLAN})
    assert out["gate"] is True
    assert out["disabled"] is disabled
    assert out["reason"] == reason
    assert out["describedBy"] == ("why-l-s01a-s02a.in_between" if reason else None)
    if not disabled:
        assert out["plan"] == [{"project": "ada-lovelace-60s", "stage": "in_between", "scope": ["l-s01a-s02a.in_between"]}]
        assert out["panel"] == 1


CLOUD_PLAN = {
    "plan_sha256": "b" * 64, "runs": 1, "nodes": 2, "chunks": [{"index": 0, "nodes": 2, "items": ["f01", "f02"]}],
    "seconds": {"low": 240, "high": 420},
    "basis": ["still ~2 min each, measured 2026-09-29 on the M4 Max at 1152x640", "cloud latency not measured (inferred)"],
    "cost": {"currency": "USD", "amount": 0.08, "quote_required": True},
    "approvals_required": [{"item": "f01", "provider": "openrouter_image", "model": "bytedance-seed/seedream-4.5"},
                           {"item": "f02", "provider": "openrouter_image", "model": "bytedance-seed/seedream-4.5"}],
    "skipped": [{"item": "f03", "reason": "locked"}],
}
GOOD = {"f01": {"path": "workspace/private/image-approvals/r29/f01.json", "sha256": "1" * 64},
        "f02": {"path": "workspace/private/image-approvals/r29/f02.json", "sha256": "2" * 64}}


def test_estimate_panel_shows_basis_and_exactly_one_approval_row_per_cloud_call(tmp_path):
    out = run_ui(tmp_path, r"""
serve({ board: DATA.board }, (method, path) => {
  if (path === API + "/storyboard/plan") return DATA.plan;
  if (path === API + "/storyboard/generate") return { batch_id: "b-1", status: "submitted", queued: ["t50", "t51"] };
});
await mount();
await click(button("Generate all frames"));
const panel = () => byLabel("Estimate before this run")[0];
const start = () => findAll((n) => n.type === "button" && text(n).startsWith("Start"))[0];
const rows = findAll((n) => n.type === "li" && n.props["data-approval"]);
const result = { plan: posts("/storyboard/plan"), label: text(panel()).includes("Estimate, not a countdown."),
  basis: text(byLabel("Estimate basis")[0]), basisItems: findAll((n) => n.props["aria-label"] === "Estimate basis")[0].children.map(text),
  rows: rows.map((n) => n.props["data-approval"]), inputsPerRow: rows.map((n) => n.children.filter((c) => c.type === "input").length),
  approveAll: findAll((n) => n.type === "button" && /approve all/i.test(text(n))).length,
  time: text(panel()).includes("Time: 4 min–7 min"), cost: text(panel()).includes("Cost: $0.08 USD · live quote at launch"),
  skipped: text(byLabel("Skipped items")[0]), startDisabled: [!!start().props.disabled] };
const input = (label) => byLabel(label)[0];
await change(input("Approval path for f01"), DATA.good.f01.path);
await change(input("Approval SHA-256 for f01"), DATA.good.f01.sha256);
result.startDisabled.push(!!start().props.disabled);
await change(input("Approval path for f02"), "workspace/private/video-approvals/r29/f02.json");
await change(input("Approval SHA-256 for f02"), DATA.good.f02.sha256);
result.alert = text(findAll((n) => n.props.role === "alert")[0]);
result.startDisabled.push(!!start().props.disabled);
await change(input("Approval path for f02"), DATA.good.f02.path);
result.startDisabled.push(!!start().props.disabled);
await click(start());
result.generate = posts("/storyboard/generate");
result.submitted = text(findAll((n) => n.props.role === "status" && n.props.className === "vs-banner vs-small")[0]);
finish(result);
""", {"board": full_example(), "plan": CLOUD_PLAN, "good": GOOD})
    assert out["plan"] == [{"project": "ada-lovelace-60s", "stage": "frames", "scope": []}]
    assert out["label"] is True
    assert out["basisItems"] == CLOUD_PLAN["basis"]
    assert out["rows"] == ["f01", "f02"]
    assert out["inputsPerRow"] == [2, 2]
    assert out["approveAll"] == 0
    assert out["time"] is True and out["cost"] is True
    assert out["skipped"] == "f03 — locked"
    assert out["startDisabled"] == [True, True, True, False]
    assert out["alert"] == "f02: Enter a canonical approval path and SHA-256 for openrouter_image."
    assert out["generate"] == [{"project": "ada-lovelace-60s", "base_revision": 37, "plan_sha256": "b" * 64, "approvals": GOOD}]
    assert out["submitted"] == "Submitted. Frames: batch b-1 · 2 take(s) queued."


def test_gate_unmet_shows_the_missing_list(tmp_path):
    missing = ["shot 02 has no end frame for its first-last-frame technique", "frame f02 has an open note"]
    out = run_ui(tmp_path, r"""
serve({ board: DATA.board }, (method, path) => { if (path === API + "/storyboard/edit") throw apiError(409, { error: "gate_unmet", missing: DATA.missing }); });
await mount();
await click(button("Lock frames"));
const alert = findAll((n) => n.props.role === "alert")[0];
finish({ edit: posts("/storyboard/edit"), head: text(alert.children[0]), items: byLabel("Missing before Lock frames")[0].children.map(text), message: live() });
""", {"board": full_example(), "missing": missing})
    assert out["edit"] == [{"project": "ada-lovelace-60s", "base_revision": 37, "ops": [{"op": "lock_stage", "stage": "frames"}]}]
    assert out["head"] == "Cannot lock frames yet: 2 left"
    assert out["items"] == missing
    assert out["message"] == "Cannot lock frames yet: 2 left."


LOCK_STORY = r"""
const ref = { board: DATA.board };
serve(ref, (method, path) => {
  if (path === API + "/storyboard/edit") { const next = clone(ref.board); next.revision = 38; next.stages.story.state = "locked"; next.stages.frames.state = "open"; ref.board = next; return { storyboard: clone(next) }; }
  if (path === API + "/storyboard/plan") return DATA.plan;
  if (path === API + "/storyboard/generate") return { batch_id: "b-voice", status: "submitted", queued: ["t60", "t61"] };
});
await mount();
await click(button("Lock story"));
finish({ order: calls.filter((c) => c.method === "POST").map((c) => c.path.slice(API.length)), edit: posts("/storyboard/edit"), plan: posts("/storyboard/plan"),
  generate: posts("/storyboard/generate"), message: live() });
"""


def _story_open():
    board = full_example()
    board["stages"]["story"] = {"state": "open", "locked_at": None, "locked_revision": None}
    board["stages"]["frames"] = {"state": "not_started", "locked_at": None, "locked_revision": None}
    return board


def test_lock_story_chains_the_scratch_voice_plan_then_generate(tmp_path):
    plan = {**PLAN, "plan_sha256": "c" * 64, "basis": ["macOS say: seconds per scene (inferred)"], "chunks": [{"index": 0, "nodes": 2, "items": ["s01a.voice", "s02a.voice"]}]}
    out = run_ui(tmp_path, LOCK_STORY, {"board": _story_open(), "plan": plan})
    assert out["order"] == ["/storyboard/edit", "/storyboard/plan", "/storyboard/generate"]
    assert out["edit"] == [{"project": "ada-lovelace-60s", "base_revision": 37, "ops": [{"op": "lock_stage", "stage": "story"}]}]
    assert out["plan"] == [{"project": "ada-lovelace-60s", "stage": "voice_scratch", "scope": []}]
    assert out["generate"] == [{"project": "ada-lovelace-60s", "base_revision": 38, "plan_sha256": "c" * 64}]
    assert out["message"] == "Submitted. Scratch voice: batch b-voice · 2 take(s) queued."


def test_lock_story_stops_for_approval_when_the_scratch_voice_is_a_paid_model(tmp_path):
    plan = {**PLAN, "approvals_required": [{"item": "s01a.voice", "provider": "openrouter_video", "model": "x-ai/grok-voice-tts-1.0"}]}
    out = run_ui(tmp_path, LOCK_STORY, {"board": _story_open(), "plan": plan})
    assert out["order"] == ["/storyboard/edit", "/storyboard/plan"]
    assert out["generate"] == []
    assert out["message"] == "Story locked. The scratch voice uses a paid model: approve each call to start it."


def test_polls_while_a_take_generates_and_stops_once_none_are_active(tmp_path):
    board = full_example()
    board["frames"]["f02"]["take_ids"].append("t45")
    board["takes"]["t45"] = _take("t45", "frame", "f02", "image", "nodes/art-02/take-c.png", status="generating", elapsed_s=None, output=None,
                                  progress={"step": 5, "steps": 8, "updated_at": "2026-10-06T09:00:05+02:00"})
    done = copy.deepcopy(board)
    done["revision"] = 38
    done["takes"]["t45"].update(status="failed", progress=None, failure="ComfyUI ran out of memory on art-02")
    out = run_ui(tmp_path, r"""
const ref = { board: DATA.generating };
let served = 0;
route = (method, path) => {
  if (path === API + "/storyboard") return { projects: [{ project_id: "ada-lovelace-60s", title: "Ada", revision: 37, updated_at: "" }] };
  if (path === API + "/storyboard?project=ada-lovelace-60s") { served += 1; return { storyboard: clone(served === 1 ? DATA.generating : DATA.done) }; }
  throw apiError(404, { error: "not_found" });
};
await mount({ pollMs: 300 });
const step = allText().includes("step 5/8");
await sleep(450); await R.flush();
const afterPoll = gets("/storyboard?project=").length;
await sleep(700); await R.flush();
finish({ step, afterPoll, later: gets("/storyboard?project=").length, failure: allText().includes("Failed: ComfyUI ran out of memory on art-02") });
""", {"generating": board, "done": done})
    assert out["step"] is True
    assert out["afterPoll"] == 2
    assert out["later"] == 2
    assert out["failure"] is True


def test_fix_here_pins_a_region_note_and_resolve_closes_one(tmp_path):
    out = run_ui(tmp_path, r"""
const ref = { board: DATA };
serve(ref, (method, path) => { if (path === API + "/storyboard/edit") { const next = clone(ref.board); next.revision += 1; ref.board = next; return { storyboard: clone(next) }; } });
await mount();
const notes = text(byLabel("Notes on scene 02")[0]);
await click(button("Fix here on start frame f02", { aria: true }));
await change(byLabel("What is wrong, exactly")[0], "Candle in her hand");
const draw = findAll((n) => n.props["data-draw"] === "region")[0];
const target = { getBoundingClientRect: () => ({ left: 0, top: 0, width: 200, height: 100 }), setPointerCapture() {} };
draw.props.onPointerDown({ clientX: 60, clientY: 20, pointerId: 1, currentTarget: target });
draw.props.onPointerMove({ clientX: 90, clientY: 50, currentTarget: target });
draw.props.onPointerUp({ clientX: 100, clientY: 70, currentTarget: target });
await R.flush();
const regionText = byLabel("Region box as x, y, width, height from 0 to 1")[0].props.value;
const delta = text(findAll((n) => n.type === "code").slice(-1)[0]);
await click(button("Pin note"));
const pinned = posts("/storyboard/edit");
await click(button("Resolve note n07", { aria: true }));
finish({ notes, regionText, delta, pinned, resolve: posts("/storyboard/edit")[1], panelClosed: byLabel("Fix here").length });
""", full_example())
    assert "applied in take t44" in out["notes"]
    assert out["regionText"] == "0.3, 0.2, 0.2, 0.5"
    assert out["delta"] == "Fix: Candle in her hand"
    assert out["pinned"] == [{"project": "ada-lovelace-60s", "base_revision": 37, "ops": [{
        "op": "add_note", "target": {"scene": "s02", "shot": "s02a", "stage": "frames", "item": "f02", "take": "t44"},
        "text": "Candle in her hand", "region": [0.3, 0.2, 0.2, 0.5]}]}]
    assert out["resolve"] == {"project": "ada-lovelace-60s", "base_revision": 38, "ops": [{"op": "resolve_note", "note": "n07"}]}
    assert out["panelClosed"] == 0


def test_story_inline_edits_add_split_and_model_choice_send_contract_ops(tmp_path):
    out = run_ui(tmp_path, r"""
const ref = { board: DATA.board };
serve(ref, (method, path, body) => {
  if (path === API + "/storyboard/edit") { const next = clone(ref.board); next.revision += 1; ref.board = next; return { storyboard: clone(next) }; }
  if (path === API + "/model-options") return DATA.options;
  if (path === API + "/model-settings") return { model_id: body.model_id, lines: ["voice profile -> piper default: Piper has one voice per model"] };
});
await mount();
const field = (id) => findAll((n) => n.props.id === id)[0];
const keyBefore = field("sb-narration-s01").props.key;
await blur(field("sb-title-s01"), "At the writing desk");
await blur(field("sb-duration_s-s01"), "0");
const refused = live();
await blur(field("sb-duration_s-s01"), "5.5");
await blur(field("sb-narration-s02"), DATA.board.scenes[1].narration);
await click(button("Add scene"));
await click(button("Split shot 01 into shots", { aria: true }));
await R.flush();
const select = findAll((n) => n.type === "select" && n.props.id === "vpc-model-any-tts")[0];
await select.props.onChange({ target: { value: "piper" } });
await sleep(20); await R.flush();
finish({ ops: posts("/storyboard/edit").map((b) => [b.base_revision, b.ops]), refused, settings: posts("/model-settings"),
  keyKept: field("sb-narration-s01").props.key === keyBefore, revision: allText().includes("revision 42"),
  changes: findAll((n) => n.props["aria-label"] === "Settings changed by the model choice").map(text) });
""", {"board": _story_open(), "options": studio_models.model_options()})
    assert out["revision"] is True
    assert out["keyKept"] is True  # an unchanged field is not remounted when the revision moves (focus survives)
    assert out["refused"] == "Duration must be a positive number of seconds."
    assert out["ops"] == [
        [37, [{"op": "set_scene", "scene": "s01", "fields": {"title": "At the writing desk"}}]],
        [38, [{"op": "set_scene", "scene": "s01", "fields": {"duration_s": 5.5}}]],
        [39, [{"op": "add_scene", "after": "s01", "act": "act-1", "fields": {"title": "New scene"}}]],
        [40, [{"op": "split_shot", "shot": "s01a"}]],
        [41, [{"op": "set_model", "slot": "voice_scratch", "model": "piper"}]],
    ]
    assert out["settings"] == [{"model_id": "piper", "job": "tts", "from_model": "macos-say"}]
    assert out["changes"] == ["voice profile -> piper default: Piper has one voice per model"]


def test_frames_stage_approve_lock_link_mode_and_unwired_model_is_disabled(tmp_path):
    options = studio_models.model_options()
    out = run_ui(tmp_path, r"""
const ref = { board: DATA.board };
serve(ref, (method, path) => {
  if (path === API + "/storyboard/edit") { const next = clone(ref.board); next.revision += 1; ref.board = next; return { storyboard: clone(next) }; }
  if (path === API + "/model-options") return DATA.options;
});
await mount();
await click(button("Approve shot 02", { aria: true }));
await click(button("Lock end frame f02", { aria: true }));
await click(button("Cut"));
const select = findAll((n) => n.type === "select" && n.props.id === "vpc-model-any-t2i")[0];
const options = findAll((n) => n.type === "option" && n.props.value === "qwen-image-2512");
finish({ ops: posts("/storyboard/edit").map((b) => b.ops), disabled: options.map((n) => !!n.props.disabled), label: options.map(text), current: select.props.value });
""", {"board": full_example(), "options": options})
    assert out["ops"] == [[{"op": "approve_shot", "shot": "s02a", "approved": True}],
                          [{"op": "lock_item", "item": "f02", "locked": True}],
                          [{"op": "set_link_mode", "link": "l-s01a-s02a", "mode": "cut"}]]
    row = next(item for item in options["kinds"]["t2i"] if item["model_id"] == "qwen-image-2512")
    assert row["runnable"] is False
    expected = " · ".join(part for part in (row["label"], row["role"], row["licence_badge"], row["installed_badge"], row["reason"]) if part)
    assert out["disabled"] == [True]
    assert out["label"] == [expected]
    assert out["current"] == "qwen-image-2.1"


def test_new_board_validates_and_posts_the_create_payload(tmp_path):
    created = copy.deepcopy(EXAMPLE)
    created.update(project_id="steam-age", title="Steam age", revision=0, scenes=[], shots={}, frames={}, links=[], takes={}, notes=[], stale={}, acts=[])
    out = run_ui(tmp_path, r"""
let listed = [];
route = (method, path, body) => {
  if (path === API + "/storyboard") return { projects: listed };
  if (path === API + "/storyboard/create") { listed = [{ project_id: "steam-age", title: "Steam age", revision: 0, updated_at: "" }]; return { storyboard: clone(DATA) }; }
  if (path === API + "/storyboard?project=steam-age") return { storyboard: clone(DATA) };
  throw apiError(404, { error: "not_found" });
};
await mount();
const empty = allText().includes("No storyboards yet");
await click(button("New board"));
await change(byLabel("Project id")[0], "Steam Age");
await change(byLabel("Board title")[0], "Steam age");
await click(button("Create board"));
const refused = text(findAll((n) => n.props.role === "alert")[0]);
const before = posts("/storyboard/create").length;
await change(byLabel("Project id")[0], "steam-age");
await click(button("Decompose beats"));
await change(byLabel("Beats")[0], "Beat one. Beat two.");
await click(button("Create board"));
finish({ empty, refused, before, create: posts("/storyboard/create"), message: live(), select: findAll((n) => n.props.id === "vs-project")[0].props.value });
""", created)
    assert out["empty"] is True
    assert out["refused"].startswith("Project id: lowercase letters")
    assert out["before"] == 0
    assert out["create"] == [{"project": "steam-age", "title": "Steam age", "source": {"kind": "decompose", "beats": "Beat one. Beat two."}}]
    assert out["message"] == "Created board steam-age."
    assert out["select"] == "steam-age"


def test_animatic_plays_picked_stills_and_scratch_voice_at_true_timing(tmp_path):
    board = full_example()
    for scene in board["scenes"]:
        scene["duration_s"] = 1.0
    for shot in board["shots"].values():
        shot["duration_s"] = 1.0
    out = run_ui(tmp_path, r"""
const board = clone(DATA);
const files = {};
for (const [id, mime] of [["t11", "image/png"], ["t44", "image/png"], ["t05", "audio/wav"], ["t06", "audio/wav"]]) {
  const bytes = Buffer.from("r29-" + id);
  const sha256 = (await import("node:crypto")).createHash("sha256").update(bytes).digest("hex");
  const take = board.takes[id];
  take.run_id = "studio:r29-fixture"; take.output = { ...take.output, path: "nodes/" + id + "/out", sha256, bytes: bytes.length };
  files[take.output.path] = { data_url: "data:" + mime + ";base64," + bytes.toString("base64"), mime_type: mime, bytes: bytes.length, sha256 };
}
serve({ board }, (method, path) => {
  if (path.startsWith(API + "/media-data?")) { const query = new URLSearchParams(path.split("?")[1]); const file = files[query.get("path")]; if (file && query.get("sha256") === file.sha256) return file; }
});
await mount();
await click(button("Play animatic"));
await sleep(100); await R.flush();
const panel = () => byLabel("Animatic")[0];
const first = { status: text(findAll((n) => n.type === "b" && n.props.role === "status")[0]), img: findAll((n) => n.type === "img" && n.props.alt === "Animatic still, shot 01").length,
  audio: findAll((n) => n.type === "audio" && n.props.autoPlay === true).map((n) => n.props["aria-label"]) };
await sleep(1100); await R.flush();
const second = { status: text(findAll((n) => n.type === "b" && n.props.role === "status")[0]), audio: findAll((n) => n.type === "audio" && n.props.autoPlay === true).map((n) => n.props["aria-label"]) };
const sources = findAll((n) => ["img", "audio", "video"].includes(n.type)).map((n) => String(n.props.src));
finish({ first, second, sources, mediaPaths: calls.filter((c) => c.method === "GET" && !c.path.startsWith(API + "/storyboard") && c.path !== API + "/model-options").map((c) => c.path.split("?")[0]) });
""", board)
    assert out["first"]["status"] == "Animatic 01 · 1/2 · 1.0 s"
    assert out["first"]["img"] == 1
    assert out["first"]["audio"] == ["Scratch voice, shot 01"]
    assert out["second"]["status"] == "Animatic 02 · 2/2 · 1.0 s"
    assert out["second"]["audio"] == ["Scratch voice, shot 02"]
    assert out["sources"] and all(source.startswith("blob:") for source in out["sources"])
    assert set(out["mediaPaths"]) == {API + "/media-data"}


@pytest.mark.parametrize("name", ["storyboard.mjs", "studio.mjs"])
def test_no_html_string_sinks_in_the_storyboard_modules(name):
    source = (SRC / name).read_text(encoding="utf-8")
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "dangerouslySetInnerHTML", "document.write", "createContextualFragment"):
        assert sink not in source, f"{name} uses {sink}"


@pytest.mark.parametrize("name", ["storyboard.mjs", "studio.mjs", "page.mjs"])
def test_source_and_dist_bytes_match_and_parse(name):
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required for node --check")
    # R31 T6: one pass; SRC and DIST are the same folder (tests/test_ui_production.py proves one copy).
    result = subprocess.run([node, "--check", str(DIST / name)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_page_mjs_change_is_export_keywords_only():
    """page.mjs may only gain `export` on existing declarations (R29 U1 file rule)."""
    exported = re.findall(r"^export (?:async )?function (\w+)\(", (SRC / "page.mjs").read_text(encoding="utf-8"), flags=re.M)
    assert exported == ["cloudProviders", "cloudApprovalMap", "redactFailureDetail", "ModelPicker", "verifiedPreviewBlob"]



def _in_between_board(prompt=""):
    board = full_example()
    board["links"][0].update(mode="in_between", in_between={"prompt": prompt, "duration_s": 1.0, "take_ids": [], "picked": None, "locked": False})
    return board


EDITS = r"""
const ref = { board: DATA };
serve(ref, (method, path) => {
  if (path === API + "/storyboard/edit") { const next = clone(ref.board); next.revision += 1; ref.board = next; return { storyboard: clone(next) }; }
});
await mount();
const field = (id) => findAll((n) => n.props.id === id)[0];
"""


def test_in_between_prompt_and_duration_send_set_in_between_with_only_the_changed_field(tmp_path):
    out = run_ui(tmp_path, EDITS + r"""
await click(gateTab("Motion"));
const empty = findAll((n) => n.props.id === "sb-ib-empty-l-s01a-s02a").map(text);
await blur(field("sb-ib-prompt-l-s01a-s02a"), "Ink lines flow from the page into the engine drawing.");
await blur(field("sb-ib-duration_s-l-s01a-s02a"), "1");
await blur(field("sb-ib-duration_s-l-s01a-s02a"), "0");
const refused = live();
await blur(field("sb-ib-duration_s-l-s01a-s02a"), "1.5");
await blur(field("sb-ib-prompt-l-s01a-s02a"), "");
finish({ empty, refused, ops: posts("/storyboard/edit").map((b) => [b.base_revision, b.ops]),
  labels: findAll((n) => n.type === "label" && String(n.props.htmlFor).startsWith("sb-ib-")).map(text) });
""", _in_between_board())
    assert out["empty"] == ["No prompt yet: the planner skips this in-between until it has one."]
    assert out["refused"] == "In-between duration must be a positive number of seconds."
    assert out["ops"] == [
        [37, [{"op": "set_in_between", "link": "l-s01a-s02a", "fields": {"prompt": "Ink lines flow from the page into the engine drawing."}}]],
        [38, [{"op": "set_in_between", "link": "l-s01a-s02a", "fields": {"duration_s": 1.5}}]],
    ]
    assert out["labels"] == ["In-between 01→02 prompt", "In-between 01→02 duration (seconds)"]


def test_in_between_editor_is_read_only_when_motion_is_locked_or_the_link_is_not_in_between(tmp_path):
    locked = _in_between_board("Ink flows.")
    locked["stages"]["frames"]["state"] = "locked"
    locked["stages"]["motion"]["state"] = "locked"
    scenario = r"""
await click(gateTab("Motion"));
finish({ inputs: findAll((n) => String(n.props.id).startsWith("sb-ib-prompt-") || String(n.props.id).startsWith("sb-ib-duration_s-")).length,
  shown: findAll((n) => n.props.id === "sb-ib-readonly-l-s01a-s02a").map(text) });
"""
    out = run_ui(tmp_path, EDITS + scenario, locked)
    assert out == {"inputs": 0, "shown": ["In-between prompt: Ink flows. · 1.0 s · Motion is locked. Unlock motion to change it."]}
    out = run_ui(tmp_path / "continuous", EDITS + scenario, full_example())
    assert out == {"inputs": 0, "shown": []}


def test_frame_prompt_negative_prompt_and_seed_send_set_frame_with_only_the_changed_field(tmp_path):
    board = full_example()
    board["frames"]["f02"].update(prompt="Close on her notes.", negative_prompt="watermark", seed=700202)
    out = run_ui(tmp_path, EDITS + r"""
const id = (name) => "sb-fr-" + name + "-f02-s02a-start";
await blur(field(id("prompt")), "Close on her notes, candle at the desk edge.");
await blur(field(id("negative_prompt")), "watermark");
await blur(field(id("seed")), "1.5");
const refused = live();
await blur(field(id("seed")), "700300");
await blur(field(id("negative_prompt")), "watermark, logo");
finish({ refused, ops: posts("/storyboard/edit").map((b) => [b.base_revision, b.ops]),
  labels: findAll((n) => n.type === "label" && String(n.props.htmlFor).startsWith("sb-fr-") && String(n.props.htmlFor).endsWith("-f02-s02a-start")).map(text) });
""", board)
    assert out["refused"] == "Seed must be a whole number from 0 to 9007199254740991."
    assert out["ops"] == [
        [37, [{"op": "set_frame", "frame": "f02", "fields": {"prompt": "Close on her notes, candle at the desk edge."}}]],
        [38, [{"op": "set_frame", "frame": "f02", "fields": {"seed": 700300}}]],
        [39, [{"op": "set_frame", "frame": "f02", "fields": {"negative_prompt": "watermark, logo"}}]],
    ]
    assert out["labels"] == ["Frame f02 prompt", "Frame f02 negative prompt", "Frame f02 seed"]


def test_frame_fields_are_read_only_when_frames_is_locked(tmp_path):
    board = full_example()
    board["stages"]["frames"]["state"] = "locked"
    out = run_ui(tmp_path, EDITS + r"""
await click(gateTab("Frames"));
finish({ inputs: findAll((n) => String(n.props.id).startsWith("sb-fr-")).length,
  shown: findAll((n) => n.props.className === "vs-small vs-muted" && text(n).startsWith("Frame f02 prompt:")).map(text) });
""", board)
    assert out["inputs"] == 0
    assert out["shown"] == ["Frame f02 prompt: … · negative: … · seed 700202 · Frames is locked. Unlock frames to change it."] * 2
