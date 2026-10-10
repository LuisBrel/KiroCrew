"""VPC model dropdowns built from the model registry (R28 B2), executed with Node and a minimal hook runtime.

The picker lists main first, then alternatives, each with its licence and installed badges; a model that
cannot run is shown but disabled; a pick asks the backend for resolve_job_settings with the previous model
as from_model and shows the returned change list under the dropdown.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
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
PAGE = ROOT / "ui" / "dist" / "production" / "page.mjs"
SERVER = ROOT / "backend" / "studio" / "server.py"
# The Ada recipe's H3 motion node (configs/creative-workflows/biography-ada-lovelace-h3-v1.json:25-54).
H3_NODE = {
    "id": "motion-01", "provider": "comfyui",
    "request": {"capability": "image_to_video", "workflow_id": "minimax_h3_i2v_turbo_fast", "width": 1152, "height": 640,
                "fps": 24, "seed": 700301, "prompt": "She writes steadily with the quill.",
                "negative_prompt": "camera-only motion over a frozen image",
                "parameters": {"include_experimental": True, "timeout": 3300,
                               "overrides": {"num_frames": 107, "negative_prompt": "camera-only motion over a frozen image"},
                               "expected_workflow_sha256": "e04f8ef49f0cc642fe6b79f078c5379b4a7318f3dd558efca56a4c0834150ccb"}},
}
UNWIRED = {
    "model_id": "example/unwired-video", "label": "Unwired cloud video (fixture)", "role": "alternative",
    "licence_badge": "licence unknown", "installed_badge": "cloud", "runnable": False,
    "reason": "adapter not built", "location": "cloud",
}
HARNESS = r"""
const React = { Fragment: "fragment" };
const h = (type, props, ...children) => ({ type, props: props || {}, children });
const arr = (value) => Array.isArray(value) ? value : [];
const obj = (value) => value && typeof value === "object" && !Array.isArray(value) ? value : {};
const API = "/apps/pipeline-studio/api/studio";
const H3_NODE = NODE;
const posts = [];
const api = { get: async () => OPTIONS, post: async (path, body) => { posts.push({ path, body }); return REPLY; } };
const useAppApi = () => api;
let hooks = [], index = 0;
function useState(initial) { const i = index++; if (!(i in hooks)) hooks[i] = initial; return [hooks[i], (value) => { hooks[i] = typeof value === "function" ? value(hooks[i]) : value; }]; }
function useRef(initial) { const i = index++; if (!(i in hooks)) hooks[i] = { current: initial }; return hooks[i]; }
function useEffect() { index++; }
SLICE
modelOptionsCache = OPTIONS;
function render(component, props) { index = 0; return component(props); }
function find(node, predicate, out = []) {
  if (!node || typeof node !== "object") return out;
  if (predicate(node)) out.push(node);
  for (const child of node.children || []) {
    if (Array.isArray(child)) child.forEach((value) => find(value, predicate, out)); else find(child, predicate, out);
  }
  return out;
}
const text = (node) => typeof node === "string" ? node : node && node.children ? node.children.flat().map(text).join("") : "";
const applied = [];
const props = { kind: "i2v", location: "cloud", current: "google/veo-3.1-fast",
  cloudParameters: { resolution: "720p", aspect_ratio: "9:16" }, onApply: (id, result) => applied.push([id, result.cloud_parameters]) };
const first = render(ModelPicker, props);
const select = find(first, (node) => node.type === "select")[0];
const options = find(select, (node) => node.type === "option").map((node) => ({ value: node.props.value, disabled: !!node.props.disabled, label: text(node) }));
await select.props.onChange({ target: { value: "example/unwired-video" } });
const postsAfterBlocked = posts.length;
await select.props.onChange({ target: { value: "runway/gen-4.5" } });
await new Promise((resolve) => setTimeout(resolve, 0));
const second = render(ModelPicker, { ...props, current: "runway/gen-4.5" });
const lines = find(second, (node) => node.type === "li").map(text);
const blocked = render(ModelPicker, { ...props, current: "example/unwired-video" });
const callouts = find(blocked, (node) => node.props && node.props.className === "vpc-callout warn").map(text);
hooks = [];
const unknown = render(ModelPicker, { ...props, current: "vendor/custom-video" });
const placeholder = text(find(unknown, (node) => node.type === "option")[0]);
hooks = [];
const catalogTree = render(CatalogModelPicker, { workflowId: "minimax_h3_i2v_turbo_fast", node: H3_NODE, edit: null, onPatch: () => {} });
const catalog = find(catalogTree, (node) => node.type === ModelPicker)[0];
const patched = [];
patchHostedVideoChoice((value) => patched.push(value), { parameters: { first_frame: { url: "https://x/f.png" }, resolution: "4K" } }, "runway/gen-4.5", { resolution: "720p", aspect_ratio: "16:9" });
process.stdout.write(JSON.stringify({ options, postsAfterBlocked, posts, applied, lines, callouts, placeholder,
  catalog: { kind: catalog.props.kind, location: catalog.props.location, current: catalog.props.current, preview: catalog.props.preview ?? null,
    specId: catalog.props.specId ?? null, texts: find(catalogTree, (node) => node.type === "div").map(text) },
  jobs: [hostedVideoJob({ capability: "text_to_video" }, {}), hostedVideoJob({ capability: "image_to_video" }, {}),
         hostedVideoJob({ capability: "image_to_video" }, { last_frame: {} })],
  patched }));
"""


def _run(options, reply):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the model picker")
    source = PAGE.read_text(encoding="utf-8")
    picker = source[source.index("const MODEL_JOB_LABELS") : source.index("function Inspector(")]
    script = (f"const OPTIONS = {json.dumps(options)};\nconst REPLY = {json.dumps(reply)};\nconst NODE = {json.dumps(H3_NODE)};\n"
              + HARNESS.replace("SLICE", picker))
    # The script goes in on stdin: as a -e argument it passes Windows' 32767-character command-line limit (WinError 206).
    result = subprocess.run([node, "--input-type=module"], input=script, capture_output=True, text=True, timeout=30, encoding="utf-8")
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def test_model_picker_lists_registry_cloud_models_and_shows_the_change_list():
    options = studio_models.model_options()
    options["kinds"]["i2v"].append(UNWIRED)
    reply = {"model_id": "runway/gen-4.5", "lines": ["3840x2160 -> 1280x720: Runway: Gen-4.5 offers fixed sizes; nearest is 1280x720"],
             "cloud_parameters": {"resolution": "720p", "aspect_ratio": "16:9"}}
    out = _run(options, reply)

    cloud = [row for row in options["kinds"]["i2v"] if row["location"] == "cloud"]
    assert [o["value"] for o in out["options"]] == [""] + [row["model_id"] for row in cloud]
    assert out["options"][1] == {"value": "google/veo-3.1-fast", "disabled": False,
                                 "label": "Veo 3.1 Fast (OpenRouter) · alternative · licence unknown · cloud"}
    assert out["options"][-1] == {"value": "example/unwired-video", "disabled": True,
                                  "label": "Unwired cloud video (fixture) · alternative · licence unknown · cloud · adapter not built"}
    assert out["postsAfterBlocked"] == 0
    assert out["posts"] == [{"path": "/apps/pipeline-studio/api/studio/model-settings", "body": {
        "model_id": "runway/gen-4.5", "job": "i2v", "from_model": "google/veo-3.1-fast",
        "cloud_parameters": {"resolution": "720p", "aspect_ratio": "9:16"}}}]
    assert out["applied"] == [["runway/gen-4.5", {"resolution": "720p", "aspect_ratio": "16:9"}]]
    assert out["lines"] == reply["lines"]
    assert out["callouts"] == ["Unwired cloud video (fixture) · adapter not built · it cannot be started."]
    assert out["placeholder"] == "Current: vendor/custom-video · not in the registry"
    assert out["jobs"] == ["t2v", "i2v", "flf"]
    assert out["patched"] == [{"parameters": {"first_frame": {"url": "https://x/f.png"}, "resolution": "720p",
                                              "aspect_ratio": "16:9", "model": "runway/gen-4.5"}}]


def test_local_catalog_node_gets_a_preview_picker_for_its_own_model_and_job():
    # R28 named this picker a preview. Since R29 U2 it switches the node, so the "Preview only" note is gone.
    out = _run(studio_models.model_options(), {"model_id": "x", "lines": []})
    assert out["catalog"]["kind"] == "i2v"
    assert out["catalog"]["location"] == "local"
    assert out["catalog"]["current"] == "minimax-h3"
    assert out["catalog"]["preview"] is None
    assert out["catalog"]["specId"] == "minimax_h3_i2v_turbo_fast"
    assert not any("Preview only" in line for line in out["catalog"]["texts"])


def test_local_i2v_options_put_the_main_model_first_and_disable_what_cannot_run():
    rows = [row for row in studio_models.model_options()["kinds"]["i2v"] if row["location"] == "local"]
    assert rows[0]["model_id"] == "minimax-h3" and rows[0]["role"] == "main"
    hunyuan = next(row for row in rows if row["model_id"] == "hunyuanvideo-1.5")
    assert (hunyuan["runnable"], hunyuan["reason"], hunyuan["installed_badge"]) == (False, "not installed", "not installed")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SWITCH_HARNESS = r"""
const React = { Fragment: "fragment" };
const h = (type, props, ...children) => ({ type, props: props || {}, children });
const arr = (value) => Array.isArray(value) ? value : [];
const obj = (value) => value && typeof value === "object" && !Array.isArray(value) ? value : {};
const requestOf = (node) => obj(node && node.request);
const API = "/apps/pipeline-studio/api/studio";
const posts = [];
const api = { get: async () => OPTIONS, post: async (path, body) => { posts.push({ path, body: JSON.parse(JSON.stringify(body)) }); return REPLY; } };
const useAppApi = () => api;
let hooks = [], index = 0;
function useState(initial) { const i = index++; if (!(i in hooks)) hooks[i] = initial; return [hooks[i], (value) => { hooks[i] = typeof value === "function" ? value(hooks[i]) : value; }]; }
function useRef(initial) { const i = index++; if (!(i in hooks)) hooks[i] = { current: initial }; return hooks[i]; }
function useEffect() { index++; }
SLICE
modelOptionsCache = OPTIONS;
function render(component, props) { hooks = []; index = 0; return component(props); }
function find(node, predicate, out = []) {
  if (!node || typeof node !== "object") return out;
  if (predicate(node)) out.push(node);
  for (const child of node.children || []) {
    if (Array.isArray(child)) child.forEach((value) => find(value, predicate, out)); else find(child, predicate, out);
  }
  return out;
}
const text = (node) => typeof node === "string" ? node : node && node.children ? node.children.flat().map(text).join("") : "";
const out = {};
SCENARIO
process.stdout.write(JSON.stringify(out));
"""


def _switch(scenario, reply=None, options=None):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the node editor pickers")
    source = PAGE.read_text(encoding="utf-8")
    slice_ = source[source.index("function FirstFrameEditor(") : source.index("function Inspector(")]
    script = (f"const OPTIONS = {json.dumps(options or studio_models.model_options())};\nconst REPLY = {json.dumps(reply or {})};\n"
              f"const NODE = {json.dumps(H3_NODE)};\n" + SWITCH_HARNESS.replace("SLICE", slice_).replace("SCENARIO", scenario))
    result = subprocess.run([node, "--input-type=module"], input=script, capture_output=True, text=True, timeout=30, encoding="utf-8")
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


WAN_SETTINGS = {"width": 832, "height": 480, "frames": 105, "fps": 24, "seconds": 4.375, "steps": 4, "cfg": 1.0, "sampler": "euler",
                "scheduler": "simple", "shift": 5.0, "negative_prompt": "camera-only motion over a frozen image", "seed": 700301,
                "loras": [{"name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", "strength": 1.0}]}
SWITCH_REPLY = {"model_id": "wan-2.2", "job": "i2v", "from_model": "minimax-h3", "runnable": True, "reason": "",
                "settings": WAN_SETTINGS, "lines": ["frames 107 -> 105: Wan 2.2 needs 4n+1 frames"]}
NODE_SETTINGS = {"width": 1152, "height": 640, "fps": 24, "seed": 700301, "negative_prompt": "camera-only motion over a frozen image", "frames": 107}


def test_local_model_switch_emits_the_workflow_id_and_derived_settings_as_one_edit():
    out = _switch(r"""
const patches = [];
const tree = render(CatalogModelPicker, { workflowId: "minimax_h3_i2v_turbo_fast", node: NODE, edit: null, onPatch: (value) => patches.push(value) });
const picker = find(tree, (n) => n.type === ModelPicker)[0];
out.first = { current: picker.props.current, specId: picker.props.specId, overrides: picker.props.overrides, preview: picker.props.preview ?? null };
picker.props.onApply("wan-2.2", REPLY);
out.patches = patches;
const switched = render(CatalogModelPicker, { workflowId: "minimax_h3_i2v_turbo_fast", node: NODE, edit: { node_id: "motion-01", ...patches[0] }, onPatch: () => {} });
const again = find(switched, (n) => n.type === ModelPicker)[0];
out.second = { current: again.props.current, specId: again.props.specId, overrides: again.props.overrides, key: again.props.key };
out.texts = find(switched, (n) => n.type === "div").map(text);
out.firstKey = picker.props.key;
""", SWITCH_REPLY)
    assert out["first"] == {"current": "minimax-h3", "specId": "minimax_h3_i2v_turbo_fast", "overrides": NODE_SETTINGS, "preview": None}
    assert out["patches"] == [{"workflow_id": "i2v", "settings": WAN_SETTINGS}]
    assert out["second"] == {"current": "wan-2.2", "specId": "i2v", "key": out["firstKey"],
                             "overrides": {"width": 832, "height": 480, "fps": 24, "seed": 700301,
                                           "negative_prompt": "camera-only motion over a frozen image", "frames": 105}}
    assert "Workflow for this node: i2v (the first i2v workflow spec for wan-2.2). Validate and save to apply the switch." in out["texts"]
    assert not any("Preview only" in line for line in out["texts"])


def test_switching_back_to_the_node_model_keeps_its_own_workflow_spec():
    out = _switch(r"""
const patches = [];
const tree = render(CatalogModelPicker, { workflowId: "minimax_h3_i2v_turbo_fast", node: NODE, edit: { node_id: "motion-01", workflow_id: "i2v" }, onPatch: (value) => patches.push(value) });
find(tree, (n) => n.type === ModelPicker)[0].props.onApply("minimax-h3", REPLY);
out.patches = patches;
""", {**SWITCH_REPLY, "model_id": "minimax-h3", "settings": {"width": 1152}})
    assert out["patches"] == [{"workflow_id": "minimax_h3_i2v_turbo_fast", "settings": {"width": 1152}}]


def test_model_picker_sends_spec_id_next_to_from_model_only_when_given():
    out = _switch(r"""
const props = { kind: "i2v", location: "local", current: "minimax-h3", specId: "minimax_h3_i2v_turbo_fast", overrides: { width: 1152, seed: 700301 } };
let select = find(render(ModelPicker, props), (n) => n.type === "select")[0];
await select.props.onChange({ target: { value: "wan-2.2" } });
await new Promise((resolve) => setTimeout(resolve, 0));
select = find(render(ModelPicker, { kind: "i2v", location: "local", current: "minimax-h3" }), (n) => n.type === "select")[0];
await select.props.onChange({ target: { value: "wan-2.2" } });
await new Promise((resolve) => setTimeout(resolve, 0));
out.posts = posts;
""", SWITCH_REPLY)
    assert out["posts"] == [
        {"path": "/apps/pipeline-studio/api/studio/model-settings",
         "body": {"model_id": "wan-2.2", "job": "i2v", "from_model": "minimax-h3", "spec_id": "minimax_h3_i2v_turbo_fast",
                  "overrides": {"width": 1152, "seed": 700301}}},
        {"path": "/apps/pipeline-studio/api/studio/model-settings",
         "body": {"model_id": "wan-2.2", "job": "i2v", "from_model": "minimax-h3"}}]


FIRST = {"url": "https://assets.example.test/first.png", "sha256": "1" * 64, "bytes": 10}
LAST = {"url": "https://assets.example.test/last.png", "sha256": "2" * 64, "bytes": 11}


@pytest.mark.parametrize("model, parameters, roles, note", [
    ("google/veo-3.1-fast", {"first_frame": FIRST}, ["first", "last"], None),
    ("bytedance/seedance-2.0", {"first_frame": FIRST, "last_frame": LAST}, ["first", "last"], None),
    ("google/veo-3.1-fast", {}, ["first"], "Add a first frame to set a last frame."),
    ("runway/gen-4.5", {"first_frame": FIRST}, ["first"], None),
    ("alibaba/wan-3.0", {"first_frame": FIRST}, ["first"], None),
    ("vendor/custom-video", {"first_frame": FIRST}, ["first"], None),
])
def test_last_frame_field_appears_only_for_flf_capable_hosted_models(model, parameters, roles, note):
    out = _switch(r"""
const tree = render(HostedFrameEditors, { model: MODEL, parameters: PARAMETERS, onPatch: () => {}, keyBase: "w:n" });
out.roles = find(tree, (n) => n.type === FirstFrameEditor).map((n) => n.props.role || "first");
out.notes = find(tree, (n) => n.type === "div" && n.props.className === "vpc-note").map(text);
""".replace("MODEL", json.dumps(model)).replace("PARAMETERS", json.dumps(parameters)))
    assert out["roles"] == roles
    assert out["notes"] == ([note] if note else [])


def test_last_frame_editor_patches_the_exact_parameter_and_follows_the_first_frame():
    out = _switch(r"""
const patches = [];
const tree = render(HostedFrameEditors, { model: "google/veo-3.1-fast", parameters: { first_frame: FIRSTF, last_frame: LASTF }, onPatch: (value) => patches.push(value), keyBase: "w:n" });
const [first, last] = find(tree, (n) => n.type === FirstFrameEditor);
last.props.onChange(LASTF); last.props.onChange(null); first.props.onChange(FIRSTF); first.props.onChange(null);
const lone = find(render(HostedFrameEditors, { model: "google/veo-3.1-fast", parameters: { first_frame: FIRSTF }, onPatch: (value) => patches.push(value), keyBase: "w:n" }), (n) => n.type === FirstFrameEditor)[0];
lone.props.onChange(null);
out.patches = patches;
out.keys = [first.props.key, last.props.key];
const editor = render(FirstFrameEditor, { value: LASTF, onChange: () => {}, role: "last" });
out.last = { label: text(find(editor, (n) => n.type === "div" && n.props.className === "vpc-label")[0]),
  file: find(editor, (n) => n.type === "input" && n.props.type === "file")[0].props["aria-label"],
  url: find(editor, (n) => n.type === "input" && n.props.type === "url")[0].props.id,
  remove: text(find(editor, (n) => n.type === "button")[0]) };
const plain = render(FirstFrameEditor, { value: FIRSTF, onChange: () => {} });
out.first = { label: text(find(plain, (n) => n.type === "div" && n.props.className === "vpc-label")[0]),
  file: find(plain, (n) => n.type === "input" && n.props.type === "file")[0].props["aria-label"],
  url: find(plain, (n) => n.type === "input" && n.props.type === "url")[0].props.id,
  remove: text(find(plain, (n) => n.type === "button")[0]) };
""".replace("FIRSTF", json.dumps(FIRST)).replace("LASTF", json.dumps(LAST)))
    assert out["patches"] == [{"parameters": {"last_frame": LAST}}, {"parameters": {"last_frame": None}},
                              {"parameters": {"first_frame": FIRST}}, {"parameters": {"first_frame": None, "last_frame": None}},
                              {"parameters": {"first_frame": None}}]
    assert out["keys"] == ["w:n", "w:n:last"]
    assert out["last"] == {"label": "Last frame · optional end image for first-last frame models", "file": "Choose last-frame image",
                           "url": "vpc-last-frame-url", "remove": "Remove last frame · keep the first frame only"}
    assert out["first"] == {"label": "First frame · optional continuity reference", "file": "Choose first-frame image",
                            "url": "vpc-reference-url", "remove": "Remove reference · use text prompt only"}


INSPECTOR_HARNESS = r"""
const React = { Fragment: "fragment" };
const h = (type, props, ...children) => ({ type, props: props || {}, children });
const arr = (value) => Array.isArray(value) ? value : [];
const obj = (value) => value && typeof value === "object" && !Array.isArray(value) ? value : {};
const requestOf = (node) => obj(node && node.request);
const promptOf = (node) => typeof requestOf(node).prompt === "string" ? requestOf(node).prompt : "";
const paramsOf = (node) => ({ ...obj(requestOf(node).parameters) });
const voiceOf = () => "";
const modelOptions = () => [], voiceChoices = () => [], inputLabels = () => [], cloudProviders = () => [], cloudCheckMatches = () => false;
const hostedVideoJob = () => "flf", hostedCloudParameters = () => null, patchHostedVideoChoice = () => {}, patchHostedVideoModel = () => {};
const Empty = () => null, Notice = () => null, LocalVideoPicker = () => null, ModelPicker = () => null, CatalogModelPicker = () => null;
function HostedFrameEditors() { return null; }
function FirstFrameEditor() { return null; }
INSPECTOR
function find(node, predicate, out = []) {
  if (!node || typeof node !== "object") return out;
  if (predicate(node)) out.push(node);
  for (const child of node.children || []) { if (Array.isArray(child)) child.forEach((v) => find(v, predicate, out)); else find(child, predicate, out); }
  return out;
}
const text = (node) => typeof node === "string" ? node : node && node.children ? node.children.flat().map(text).join("") : "";
const node = { id: "motion-cloud", provider: "openrouter_video",
  request: { capability: "image_to_video", quote_mode: "openrouter_video", workflow_id: "openrouter.image_to_video.v1", prompt: "She lifts her head.", duration_seconds: 6,
    parameters: { model: "google/veo-3.1-fast", resolution: "720p", aspect_ratio: "16:9", first_frame: FIRSTF, last_frame: LASTF } } };
const patches = [];
const tree = Inspector({ workflow: { id: "recipe:cloud", nodes: [node] }, node, edit: null, voices: [], count: 0, canSave: false, draft: null, review: null, busy: "",
  execution: { enabled: false, reason: "off" }, selectedRun: null, hostedQuote: null, onQuote: () => {}, onPatch: (v) => patches.push(v),
  onValidate: () => {}, onSave: () => {}, onStart: () => {}, onRetake: () => {} });
const editors = find(tree, (n) => n.type === HostedFrameEditors);
process.stdout.write(JSON.stringify({ editors: editors.map((n) => ({ model: n.props.model, keyBase: n.props.keyBase, key: n.props.key, last: n.props.parameters.last_frame })),
  firsts: find(tree, (n) => n.type === FirstFrameEditor).length,
  counts: find(tree, (n) => n.type === "span" && n.props.className === "vpc-note" && / editable · /.test(text(n))).map(text) }));
"""


def test_hosted_inspector_mounts_the_frame_editors_and_counts_last_frame_as_editable():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the Inspector")
    source = PAGE.read_text(encoding="utf-8")
    inspector = source[source.index("function Inspector(") : source.index("function Runs(")]
    script = INSPECTOR_HARNESS.replace("INSPECTOR", inspector).replace("FIRSTF", json.dumps(FIRST)).replace("LASTF", json.dumps(LAST))
    result = subprocess.run([node, "--input-type=module"], input=script, capture_output=True, text=True, timeout=30, encoding="utf-8")
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    out = json.loads(result.stdout)
    assert out["editors"] == [{"model": "google/veo-3.1-fast", "keyBase": "recipe:cloud:motion-cloud", "key": "recipe:cloud:motion-cloud:frames", "last": LAST}]
    assert out["firsts"] == 0
    assert out["counts"] == ["2 editable · 0 read only"]
