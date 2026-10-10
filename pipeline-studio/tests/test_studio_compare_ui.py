"""VPC Compare tab (R29 U2, Phase 3), executed in Node with U1's hook runtime and a scripted fake backend.

The fake answers the compare routes exactly as contract R29-v1 and pipeline/compare_job.py (R29 A) shape them.
Nothing here starts a run: every route is a recorded fake.
"""

from __future__ import annotations

import copy
import hashlib
import shutil
import subprocess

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
from test_studio_storyboard_ui import API, DIST, SRC, full_example, run_ui

CID = "0123456789abcdef0123456789abcdef"
PLAN_SHA = "b" * 64
REF = {"run_id": "studio:r29-ref", "path": "nodes/art-02/out.png", "sha256": "c" * 64}
TARGET = {"project": "ada-lovelace-60s", "item": "s02a.motion"}
NOTICE = "Picking a take is not approval to publish."
MEDIA_SHA = hashlib.sha256(b"r29-video-h3").hexdigest()  # media-data below serves exactly these 12 bytes
VEO_OK = {"path": "workspace/private/video-approvals/r29/veo.json", "sha256": "1" * 64}
SEED_OK = {"path": "workspace/private/video-approvals/r29/seedance.json", "sha256": "2" * 64}
UNWIRED = {
    "model_id": "example/unwired-video", "label": "Unwired cloud video (fixture)", "role": "alternative",
    "licence_badge": "licence unknown", "installed_badge": "cloud", "runnable": False,
    "reason": "adapter not built", "location": "cloud",
}


def options():
    value = studio_models.model_options()
    value["kinds"]["i2v"].append(copy.deepcopy(UNWIRED))
    return value


def entry(model_id, label, location, status="planned", **extra):
    video = {"width": 1152, "height": 640, "frames": 107, "fps": 24, "seconds": 4.458, "steps": 4, "seed": 700301}
    row = {"model_id": model_id, "label": label, "location": location,
           "workflow_id": "openrouter.image_to_video.v1" if location == "cloud" else model_id.replace("-", "_") + "_i2v",
           "settings": video, "changes": [], "installed": True if location == "cloud" else "unknown",
           "runnable": status != "skipped", "reason": None, "quote_required": location == "cloud",
           "status": status, "run_id": None, "output": None, "elapsed_s": None, "cost": None, "error": None}
    row.update(extra)
    return row


H3 = ("minimax-h3", "MiniMax-H3 (i2v / t2v / flf2v, Turbo)", "local")
WAN = ("wan-2.2", "Wan 2.2", "local")
VEO = ("google/veo-3.1-fast", "Veo 3.1 Fast (OpenRouter)", "cloud")
SEEDANCE = ("bytedance/seedance-2.0", "Seedance 2.0 (OpenRouter)", "cloud")


def doc(entries, **extra):
    value = {"schema": "vpc.compare.v1", "compare_id": CID, "plan_sha256": PLAN_SHA, "created_at": "2026-10-06T12:00:00+02:00",
             "job": "i2v", "prompt": "She lifts her head.", "negative_prompt": "flicker", "seed": 700301,
             "reference": copy.deepcopy(REF), "target": copy.deepcopy(TARGET), "entries": entries,
             "chosen": None, "contact_sheet": None, "production_approved": False}
    value.update(extra)
    return value


def plan_answer(compare):
    keys = ("model_id", "label", "location", "workflow_id", "settings", "changes", "installed", "runnable", "reason", "quote_required")
    return {"compare_id": compare["compare_id"], "plan_sha256": compare["plan_sha256"],
            "entries": [{**{k: e[k] for k in keys}, "draft_id": e.get("draft_id")} for e in compare["entries"]]}


COMPARE = r"""
const { default: ComparePage } = await import(process.env.UI_DIR + "/compare.mjs");
async function mountCompare(props) { R.root = h(ComparePage, { pollMs: 25, ...(props || {}) }); return R.flush(); }
const state = { options: DATA.options, doc: DATA.doc || null, list: DATA.list || [], docs: DATA.docs || null, reads: 0 };
function serveCompare(extra) {
  route = (method, path, body) => {
    if (extra) { const value = extra(method, path, body); if (value !== undefined) return value; }
    if (path === API + "/model-options") return clone(state.options);
    if (method === "GET" && path === API + "/compare") return { compares: clone(state.list) };
    if (method === "GET" && path === API + "/compare?compare=" + (state.doc && state.doc.compare_id)) {
      state.reads += 1;
      if (state.docs) state.doc = state.docs[Math.min(state.reads - 1, state.docs.length - 1)];
      return { compare: clone(state.doc) };
    }
    if (method === "GET" && path.startsWith(API + "/compare?compare=")) throw apiError(404, { error: "unknown_compare", detail: "no such compare" });
    if (path === API + "/compare/plan") return clone(DATA.plan);
    throw apiError(404, { error: "not_found" });
  };
}
const field = (label) => byLabel(label)[0];
const checkbox = (id) => findAll((n) => n.type === "input" && n.props.type === "checkbox" && n.props.value === id)[0];
async function tick(node, checked) { await node.props.onChange({ target: { checked, value: node.props.value } }); return R.flush(); }
const columns = () => findAll((n) => n.type === "article" && String(n.props["aria-label"]).startsWith("Compare column "));
const startButton = () => button("Start compare");
"""


def run(tmp_path, scenario, **data):
    data.setdefault("options", options())
    compare = data.get("doc")
    if compare and compare.get("entries") and not data.get("list"):
        data["list"] = [{"compare_id": compare["compare_id"], "created_at": compare["created_at"], "job": compare["job"],
                         "prompt": compare["prompt"], "target": compare["target"], "models": [e["model_id"] for e in compare["entries"]],
                         "statuses": [e["status"] for e in compare["entries"]], "chosen": compare["chosen"], "production_approved": False}]
    return run_ui(tmp_path, COMPARE + scenario, data)


def test_compare_tab_is_registered_and_opens_the_compare_page(tmp_path):
    studio = (SRC / "studio.mjs").read_text(encoding="utf-8")
    assert '["compare", "Compare"]' in studio
    assert 'import ComparePage from "./compare.mjs";' in studio
    out = run(tmp_path, r"""
const { default: Studio } = await import(process.env.UI_DIR + "/studio.mjs");
serveCompare();
R.root = h(Studio, {});
await R.flush();
const tabs = () => findAll((node) => node.type === "button" && node.props.className === "vps-tab");
await click(tabs().find((node) => text(node) === "Compare"));
finish({ labels: tabs().map(text), selected: tabs().filter((n) => n.props["aria-selected"]).map(text),
  pages: findAll((n) => n.props.className === "vs-studio vs-comparepage").length, gets: calls.filter((c) => c.method === "GET").map((c) => c.path) });
""")
    assert out["labels"] == ["Creative workflows", "History & biography", "Storyboard", "Compare", "Gates & review", "Publish",
                             "Analytics"]
    assert out["selected"] == ["Compare"]
    assert out["pages"] == 1
    assert API + "/compare" in out["gets"] and API + "/model-options" in out["gets"]


def test_standalone_plan_payload_is_exact(tmp_path):
    compare = doc([entry(*H3)], job="t2i", reference=None, target=None, negative_prompt="")
    out = run(tmp_path, r"""
serveCompare();
await mountCompare();
await change(field("Job"), "t2i");
await change(field("Prompt"), "A brass engine on a desk.");
await change(field("Seed"), "42");
const before = { plan: button("Plan compare").props.disabled, picked: findAll((n) => n.type === "input" && n.props.type === "checkbox" && n.props.checked).map((n) => n.props.value) };
await tick(checkbox("flux.2-klein-4b"), true);
const blocked = { checked: checkbox("flux.2-klein-4b").props.checked, disabled: checkbox("flux.2-klein-4b").props.disabled };
await click(button("Plan compare"));
finish({ before, blocked, plans: posts("/compare/plan"), reads: state.reads });
""", plan=plan_answer(compare), doc=compare)
    assert out["before"] == {"plan": False, "picked": ["qwen-image-2.1"]}
    assert out["blocked"] == {"checked": False, "disabled": True}
    assert out["plans"] == [{"job": "t2i", "prompt": "A brass engine on a desk.", "seed": 42, "reference": None, "model_ids": ["qwen-image-2.1"]}]
    assert out["reads"] == 1


def test_plan_reasons_block_a_bad_form(tmp_path):
    out = run(tmp_path, r"""
serveCompare();
await mountCompare();
const why = () => text(findAll((n) => n.props.id === "compare-plan-why")[0]);
const result = {};
await change(field("Job"), "i2v");
result.noPrompt = [button("Plan compare").props.disabled, why()];
await change(field("Prompt"), "She lifts her head.");
await change(field("Seed"), "1.5");
result.badSeed = [button("Plan compare").props.disabled, why()];
await change(field("Seed"), "7");
result.noReference = [button("Plan compare").props.disabled, why()];
finish({ ...result, plans: posts("/compare/plan").length });
""")
    assert out["noPrompt"] == [True, "Write a prompt."]
    assert out["badSeed"] == [True, "Enter a whole seed from 0 to 2147483647."]
    assert out["noReference"] == [True, "Image to video needs a reference still: pick one from a storyboard."]
    assert out["plans"] == 0


def test_model_picks_list_main_first_and_disable_what_cannot_run(tmp_path):
    out = run(tmp_path, r"""
serveCompare();
await mountCompare();
await change(field("Job"), "i2v");
const boxes = findAll((n) => n.type === "input" && n.props.type === "checkbox");
finish({ rows: boxes.map((n) => [n.props.value, !!n.props.disabled, n.props["aria-label"]]) });
""")
    rows = {value: (disabled, label) for value, disabled, label in out["rows"]}
    assert out["rows"][0][0] == "minimax-h3"
    assert rows["hunyuanvideo-1.5"][0] is True
    assert rows["hunyuanvideo-1.5"][1].endswith("· not installed")
    assert rows["example/unwired-video"] == (True, "Unwired cloud video (fixture) · alternative · licence unknown · cloud · adapter not built")
    assert rows["wan-2.2"][0] is False and rows["google/veo-3.1-fast"][0] is False


def test_columns_put_the_main_model_first_and_show_the_take_facts(tmp_path):
    h3 = entry(*H3, status="complete", run_id="studio:r29-h3", elapsed_s=365,
               output={"path": "nodes/motion/out.mp4", "sha256": MEDIA_SHA, "media_type": "video", "bytes": 12})
    wan = entry(*WAN, status="failed", error="ComfyUI said: token=abc123 out of memory",
                changes=["frames 107 -> 105: Wan 2.2 needs 4n+1 frames"])
    hun = entry("hunyuanvideo-1.5", "HunyuanVideo 1.5", "local", status="skipped", reason="not installed", installed=False)
    compare = doc([wan, hun, h3])
    out = run(tmp_path, r"""
serveCompare((method, path) => { if (path.startsWith(API + "/media-data?")) return { data_url: "data:video/mp4;base64,cjI5LXZpZGVvLWgz", mime_type: "video/mp4", bytes: 12, sha256: new URLSearchParams(path.split("?")[1]).get("sha256") }; });
await mountCompare();
await click(button("Open compare " + DATA.doc.compare_id, { aria: true }));
await sleep(30); await R.flush();
const cols = columns().map((col) => {
  const dts = []; walk(col, (n) => { if (n.type === "dt") dts.push(text(n)); });
  const dds = []; walk(col, (n) => { if (n.type === "dd") dds.push(text(n)); });
  const pill = []; walk(col, (n) => { if (n.type === "span" && String(n.props.className).startsWith("vs-badge")) pill.push(text(n)); });
  return { label: col.props["aria-label"], facts: Object.fromEntries(dts.map((k, i) => [k, dds[i]])), pill: pill[0], text: text(col) };
});
const videos = findAll((n) => n.type === "video").map((n) => String(n.props.src));
finish({ cols, videos, header: text(byLabel("Compare header")[0]), banner: findAll((n) => n.props.className === "vs-banner").map(text) });
""", doc=compare, list=[{"compare_id": CID, "created_at": compare["created_at"], "job": "i2v", "prompt": compare["prompt"],
                         "target": TARGET, "models": ["wan-2.2", "hunyuanvideo-1.5", "minimax-h3"],
                         "statuses": ["failed", "skipped", "complete"], "chosen": None, "production_approved": False}])
    assert [c["label"] for c in out["cols"]] == ["Compare column minimax-h3", "Compare column wan-2.2", "Compare column hunyuanvideo-1.5"]
    first = out["cols"][0]
    assert first["pill"] == "Done"
    assert first["facts"] == {"Runs on": "Local", "Workflow": "minimax_h3_i2v", "Length": "107 f @ 24 fps · 4.5 s",
                              "Steps": "4", "Wall time": "06:05", "Cost": "local, no fee"}
    assert out["cols"][1]["pill"] == "Failed"
    assert "token=[redacted]" in out["cols"][1]["text"] and "abc123" not in out["cols"][1]["text"]
    assert "frames 107 -> 105: Wan 2.2 needs 4n+1 frames" in out["cols"][1]["text"]
    assert out["cols"][2]["pill"] == "Skipped"
    assert "not installed" in out["cols"][2]["text"]
    assert out["videos"] and all(src.startswith("blob:") for src in out["videos"])
    assert "She lifts her head." in out["header"] and "Seed 700301" in out["header"]
    assert out["banner"] == [NOTICE]


START = r"""
serveCompare((method, path, body) => {
  if (path === API + "/compare/start") return { batch_id: "batch-r29", status: "submitted", queued: ["minimax-h3"] };
});
await mountCompare();
await click(button("Open compare " + DATA.doc.compare_id, { aria: true }));
"""


def test_start_needs_one_valid_approval_per_cloud_entry_and_sends_them(tmp_path):
    compare = doc([entry(*H3), entry(*VEO), entry(*SEEDANCE),
                   entry("example/unwired-video", "Unwired", "cloud", status="skipped", reason="adapter not built")])
    out = run(tmp_path, START + r"""
const why = () => text(findAll((n) => n.props.id === "compare-start-why")[0]);
const rows = findAll((n) => n.type === "input" && String(n.props["aria-label"]).startsWith("Approval path for ")).map((n) => n.props["aria-label"]);
const steps = { none: [startButton().props.disabled, why()] };
await change(field("Approval path for google/veo-3.1-fast"), DATA.veo.path);
await change(field("Approval SHA-256 for google/veo-3.1-fast"), DATA.veo.sha256);
steps.one = [startButton().props.disabled, why()];
await change(field("Approval path for bytedance/seedance-2.0"), DATA.seedance.path);
await change(field("Approval SHA-256 for bytedance/seedance-2.0"), "XYZ");
steps.badSha = [startButton().props.disabled, why()];
await change(field("Approval SHA-256 for bytedance/seedance-2.0"), DATA.seedance.sha256);
steps.both = [startButton().props.disabled, why()];
await click(startButton());
finish({ rows, steps, approveAll: findAll((n) => n.type === "button" && /approve all/i.test(text(n))).length, starts: posts("/compare/start"), message: live() });
""", doc=compare, list=[], veo=VEO_OK, seedance=SEED_OK)
    assert out["rows"] == ["Approval path for google/veo-3.1-fast", "Approval path for bytedance/seedance-2.0"]
    assert out["approveAll"] == 0
    assert out["steps"]["none"] == [True, "Veo 3.1 Fast (OpenRouter): Enter a canonical approval path and SHA-256 for openrouter_video."]
    assert out["steps"]["one"] == [True, "Seedance 2.0 (OpenRouter): Enter a canonical approval path and SHA-256 for openrouter_video."]
    assert out["steps"]["badSha"] == [True, "Seedance 2.0 (OpenRouter): Enter a canonical approval path and SHA-256 for openrouter_video."]
    assert out["steps"]["both"] == [False, ""]
    assert out["starts"] == [{"compare_id": CID, "plan_sha256": PLAN_SHA,
                              "approvals": {"google/veo-3.1-fast": VEO_OK, "bytedance/seedance-2.0": SEED_OK}}]
    assert out["message"] == "Started batch batch-r29 · 1 queued."


def test_local_only_start_sends_no_approvals(tmp_path):
    out = run(tmp_path, START + r"""
await click(startButton());
finish({ starts: posts("/compare/start") });
""", doc=doc([entry(*H3), entry(*WAN)]), list=[])
    assert out["starts"] == [{"compare_id": CID, "plan_sha256": PLAN_SHA}]


def test_plan_changed_says_plan_again(tmp_path):
    out = run(tmp_path, r"""
serveCompare((method, path) => { if (path === API + "/compare/start") throw apiError(409, { error: "plan_changed", detail: "plan hash differs" }); });
await mountCompare();
await click(button("Open compare " + DATA.doc.compare_id, { aria: true }));
await click(startButton());
finish({ message: live() });
""", doc=doc([entry(*H3)]), list=[])
    assert out["message"] == "The plan changed since it was made (plan hash differs). Plan it again."


def test_get_quote_posts_the_entry_draft_id(tmp_path):
    quote = {"draft_id": "draft-veo-r29", "execution_enabled": False, "draft_workflow_sha256": "e" * 64, "draft_record_sha256": "f" * 64,
             "proposal": {"approved": False, "max_estimated_total_usd": "0.48",
                          "quotes": [{"request_sha256": "a" * 64, "estimated_cost_usd": "0.48", "expires_at": "2099-01-01T00:00:00Z",
                                      "payload": {"model": "google/veo-3.1-fast", "duration": 6, "resolution": "720p", "aspect_ratio": "16:9"}}]}}
    compare = doc([entry(*H3), entry(*VEO, draft_id="draft-veo-r29"), entry(*SEEDANCE)])
    out = run(tmp_path, r"""
serveCompare((method, path) => { if (path === API + "/video-quote") return clone(DATA.quote); });
await mountCompare();
await click(button("Open compare " + DATA.doc.compare_id, { aria: true }));
const seedance = button("Get quote for bytedance/seedance-2.0", { aria: true });
await click(button("Get quote for google/veo-3.1-fast", { aria: true }));
finish({ quotes: posts("/video-quote"), veo: text(columns()[1]), seedance: [seedance.props.disabled, seedance.props.title] });
""", doc=compare, list=[], quote=quote)
    assert out["quotes"] == [{"draft_id": "draft-veo-r29"}]
    assert "Quote $0.48 · expires 2099-01-01T00:00:00Z · not approved" in out["veo"]
    assert out["seedance"] == [True, "No saved cloud draft for this column yet, so there is nothing to quote."]


def test_use_this_take_sends_the_exact_payload_and_keeps_the_banner(tmp_path):
    out_h3 = {"path": "nodes/motion/h3.mp4", "sha256": MEDIA_SHA, "media_type": "video", "bytes": 12}
    out_wan = {"path": "nodes/motion/wan.mp4", "sha256": MEDIA_SHA, "media_type": "video", "bytes": 12}
    before = doc([entry(*H3, status="complete", run_id="studio:r29-h3", output=out_h3),
                  entry(*WAN, status="complete", run_id="studio:r29-wan", output=out_wan), entry(*VEO)])
    after = copy.deepcopy(before)
    after["chosen"] = {"model_id": "wan-2.2"}
    out = run(tmp_path, r"""
serveCompare((method, path, body) => {
  if (path === API + "/compare/use") { state.docs = [DATA.after]; state.reads = 0; return { chosen: { model_id: body.model_id }, storyboard: { project: "ada-lovelace-60s", item: "s02a.motion", ops: [], picked: true, reason: null } }; }
  if (path.startsWith(API + "/media-data?")) { const q = new URLSearchParams(path.split("?")[1]); return { data_url: "data:video/mp4;base64,cjI5LXZpZGVvLWgz", mime_type: "video/mp4", bytes: 12, sha256: q.get("sha256") }; }
});
await mountCompare();
await click(button("Open compare " + DATA.doc.compare_id, { aria: true }));
const radios = () => findAll((n) => n.type === "input" && n.props.type === "radio");
const states = radios().map((n) => [n.props["aria-label"], !!n.props.disabled, !!n.props.checked]);
const wan = radios().find((n) => n.props["aria-label"] === "Use this take: Wan 2.2");
await wan.props.onChange({ target: { checked: true } }); await R.flush();
finish({ states, uses: posts("/compare/use"), after: radios().map((n) => [n.props["aria-label"], !!n.props.checked]), message: live(),
  banner: findAll((n) => n.props.className === "vs-banner").map(text) });
""", doc=before, after=after, list=[])
    assert out["states"] == [["Use this take: MiniMax-H3 (i2v / t2v / flf2v, Turbo)", False, False], ["Use this take: Wan 2.2", False, False]]
    assert out["uses"] == [{"compare_id": CID, "model_id": "wan-2.2"}]
    assert ["Use this take: Wan 2.2", True] in out["after"]
    assert out["message"] == "Chose Wan 2.2. Recorded as the picked take of s02a.motion in ada-lovelace-60s. " + NOTICE
    assert out["banner"] == [NOTICE]


def test_polls_while_entries_run_and_stops_once_all_are_final(tmp_path):
    done = {"path": "nodes/motion/h3.mp4", "sha256": MEDIA_SHA, "media_type": "video", "bytes": 12}
    docs = [doc([entry(*H3, status="queued"), entry(*WAN, status="queued")]),
            doc([entry(*H3, status="running"), entry(*WAN, status="queued")]),
            doc([entry(*H3, status="complete", run_id="studio:r29-h3", output=done), entry(*WAN, status="failed", error="boom")])]
    out = run(tmp_path, r"""
serveCompare((method, path) => { if (path.startsWith(API + "/media-data?")) throw apiError(404, { error: "not_found" }); });
await mountCompare();
await click(button("Open compare " + DATA.doc.compare_id, { aria: true }));
for (let i = 0; i < 12; i++) { await sleep(30); await R.flush(); }
const settled = state.reads;
for (let i = 0; i < 6; i++) { await sleep(30); await R.flush(); }
finish({ settled, later: state.reads, pills: columns().map((col) => { let p = ""; walk(col, (n) => { if (!p && n.type === "span" && String(n.props.className).startsWith("vs-badge")) p = text(n); }); return p; }) });
""", doc=docs[0], docs=docs, list=[])
    assert out["settled"] == 3
    assert out["later"] == 3
    assert out["pills"] == ["Done", "Failed"]


def test_shared_scrub_and_sync_playback_move_every_video(tmp_path):
    out_h3 = {"path": "nodes/motion/h3.mp4", "sha256": MEDIA_SHA, "media_type": "video", "bytes": 12}
    out_wan = {"path": "nodes/motion/wan.mp4", "sha256": MEDIA_SHA, "media_type": "video", "bytes": 12}
    compare = doc([entry(*H3, status="complete", run_id="studio:r29-h3", output=out_h3),
                   entry(*WAN, status="complete", run_id="studio:r29-wan", output=out_wan)])
    out = run(tmp_path, r"""
serveCompare((method, path) => { if (path.startsWith(API + "/media-data?")) { const q = new URLSearchParams(path.split("?")[1]); return { data_url: "data:video/mp4;base64,cjI5LXZpZGVvLWgz", mime_type: "video/mp4", bytes: 12, sha256: q.get("sha256") }; } });
await mountCompare();
await click(button("Open compare " + DATA.doc.compare_id, { aria: true }));
await sleep(30); await R.flush();
const fakes = findAll((n) => n.type === "video").map((n) => { const el = { currentTime: 0, played: 0, paused: 0, play() { this.played += 1; return Promise.resolve(); }, pause() { this.paused += 1; } }; n.props.ref(el); return [n, el]; });
await change(field("Scrub all takes"), "2.5");
const scrubbed = fakes.map(([, el]) => el.currentTime);
const sync = button("Sync playback");
const pressed = sync.props["aria-pressed"];
fakes[0][0].props.onPlay({ currentTarget: fakes[0][1] });
const synced = fakes.map(([, el]) => el.played);
await click(sync);
fakes[0][0].props.onPlay({ currentTarget: fakes[0][1] });
finish({ scrubbed, pressed, synced, unsynced: fakes.map(([, el]) => el.played), after: button("Sync playback").props["aria-pressed"], max: field("Scrub all takes").props.max });
""", doc=compare, list=[])
    assert out["scrubbed"] == [2.5, 2.5]
    assert out["pressed"] == "true"
    assert out["synced"] == [0, 1]
    assert out["unsynced"] == [0, 1]
    assert out["after"] == "false"
    assert out["max"] == 4.458


def _board_with_hex_shas():
    board = full_example()
    for take in board["takes"].values():
        take["output"]["sha256"] = "9" * 64
        take["run_id"] = "studio:r29-board"
    return board


STORYBOARD_TO_COMPARE = r"""
const { default: Studio } = await import(process.env.UI_DIR + "/studio.mjs");
const ref = { board: DATA.board };
serve(ref, (method, path) => {
  if (path === API + "/model-options") return clone(state.options);
  if (method === "GET" && path === API + "/compare") return { compares: [] };
  if (path === API + "/compare/plan") return clone(DATA.plan);
  if (method === "GET" && path === API + "/compare?compare=" + DATA.doc.compare_id) return { compare: clone(DATA.doc) };
  if (path.startsWith(API + "/media-data?")) throw apiError(404, { error: "not_found" });
});
R.root = h(Studio, {});
await R.flush();
const tabs = () => findAll((node) => node.type === "button" && node.props.className === "vps-tab");
await click(tabs().find((node) => text(node) === "Storyboard"));
"""


def test_compare_models_from_a_motion_item_opens_compare_prefilled_with_target_job_and_start_take(tmp_path):
    compare = doc([entry(*H3)])
    out = run(tmp_path, STORYBOARD_TO_COMPARE + r"""
await click(gateTab("Motion"));
const motion = button("Compare models for motion 02", { aria: true });
const disabled = !!motion.props.disabled;
await click(motion);
const form = { selected: tabs().filter((n) => n.props["aria-selected"]).map(text), job: field("Job").props.value, prompt: field("Prompt").props.value,
  seed: field("Seed").props.value, reference: text(field("Reference").children.find((o) => o.props.value === field("Reference").props.value)),
  target: text(findAll((n) => n.props.id === "compare-target")[0]) };
await change(field("Seed"), "700301");
await click(button("Plan compare"));
finish({ disabled, form, plans: posts("/compare/plan") });
""", board=_board_with_hex_shas(), plan=plan_answer(compare), doc=compare)
    assert out["disabled"] is False
    assert out["form"] == {"selected": ["Compare"], "job": "i2v", "prompt": "Camera drifts across the page; ink lines catch the light.",
                           "seed": "", "reference": "Start frame f02 · take t44",
                           "target": "Records the take you pick into s02a.motion of ada-lovelace-60s."}
    assert out["plans"] == [{"job": "i2v", "prompt": "Camera drifts across the page; ink lines catch the light.", "seed": 700301,
                             "reference": {"run_id": "studio:r29-board", "path": "nodes/art-02/out.png", "sha256": "9" * 64},
                             "model_ids": ["minimax-h3"], "target": {"project": "ada-lovelace-60s", "item": "s02a.motion"}}]


def test_compare_models_from_a_frame_item_prefills_t2i_with_its_prompt_and_seed(tmp_path):
    compare = doc([entry(*H3)], job="t2i", reference=None)
    board = _board_with_hex_shas()
    board["frames"]["f02"]["prompt"] = "Close on her notes."
    board["frames"]["f02"]["negative_prompt"] = "watermark"
    out = run(tmp_path, STORYBOARD_TO_COMPARE + r"""
await click(gateTab("Frames"));
await click(button("Compare models for end frame f02", { aria: true }));
await click(button("Plan compare"));
finish({ plans: posts("/compare/plan") });
""", board=board, plan=plan_answer(compare), doc=compare)
    assert out["plans"] == [{"job": "t2i", "prompt": "Close on her notes.", "negative_prompt": "watermark", "seed": 700202,
                             "reference": None, "model_ids": ["qwen-image-2.1"], "target": {"project": "ada-lovelace-60s", "item": "f02"}}]


def test_compare_models_on_motion_waits_for_a_picked_start_frame(tmp_path):
    board = _board_with_hex_shas()
    board["frames"]["f02"]["picked"] = None
    out = run(tmp_path, STORYBOARD_TO_COMPARE + r"""
await click(gateTab("Motion"));
const motion = button("Compare models for motion 02", { aria: true });
finish({ disabled: !!motion.props.disabled, title: motion.props.title });
""", board=board, plan={}, doc=doc([]))
    assert out == {"disabled": True, "title": "Pick a start frame take first: the compare starts from it."}


def test_a_standalone_compare_takes_its_reference_from_a_picked_storyboard_still(tmp_path):
    compare = doc([entry(*H3)], target=None)
    out = run(tmp_path, r"""
const ref = { board: DATA.board };
serve(ref, (method, path) => {
  if (path === API + "/model-options") return clone(state.options);
  if (method === "GET" && path === API + "/compare") return { compares: [] };
  if (path === API + "/compare/plan") return clone(DATA.plan);
  if (method === "GET" && path === API + "/compare?compare=" + DATA.doc.compare_id) return { compare: clone(DATA.doc) };
});
await mountCompare();
await change(field("Prompt"), "She lifts her head.");
await change(field("Seed"), "3");
await click(button("Load storyboard stills"));
await change(field("Storyboard"), "ada-lovelace-60s");
const choices = field("Reference").children.map(text);
const wanted = field("Reference").children.find((o) => text(o) === "Storyboard ada-lovelace-60s · frame f02 · take t44").props.value;
await change(field("Reference"), wanted);
await click(button("Plan compare"));
finish({ choices, plans: posts("/compare/plan") });
""", board=_board_with_hex_shas(), plan=plan_answer(compare), doc=compare)
    assert out["choices"] == ["None · text only", "Storyboard ada-lovelace-60s · frame f01 · take t11", "Storyboard ada-lovelace-60s · frame f02 · take t44"]
    assert out["plans"] == [{"job": "i2v", "prompt": "She lifts her head.", "seed": 3,
                             "reference": {"run_id": "studio:r29-board", "path": "nodes/art-02/out.png", "sha256": "9" * 64},
                             "model_ids": ["minimax-h3"]}]


def test_no_html_string_sinks_in_compare_mjs():
    source = (SRC / "compare.mjs").read_text(encoding="utf-8")
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "dangerouslySetInnerHTML", "document.write", "createContextualFragment"):
        assert sink not in source, f"compare.mjs uses {sink}"


@pytest.mark.parametrize("name", ["compare.mjs", "studio.mjs", "storyboard.mjs", "page.mjs"])
def test_changed_modules_ship_byte_identical_and_parse(name):
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required for node --check")
    # R31 U: one pass; SRC and DIST are the same folder (tests/test_ui_production.py proves one copy).
    result = subprocess.run([node, "--check", str(DIST / name)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
