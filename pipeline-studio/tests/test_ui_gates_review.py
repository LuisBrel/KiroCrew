"""Gates & review (R31 G): the Production studio's UI for the engine's gates and the A/V review queue.

R31 Q moved both into Pipeline Studio's backend as five signed, GATED routes and retired the
repo dashboard that showed them; production/gates_review.mjs is their page. The real module
runs under node on the React stand-in of tests/test_studio_storyboard_ui.py (read from that
file, not imported, so these checks also run without the engine) and the DOM stand-in of
tests/test_ui_run_controls.py. Every route is a scripted fake: no browser, no network.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ui_run_controls import FAKE_DOM  # noqa: E402

APP = Path(__file__).resolve().parents[1]
PRODUCTION = APP / "ui" / "dist" / "production"
NODE = shutil.which("node")
API = "/apps/pipeline-studio/api/studio"


def _stand_in(name: str) -> str:
    tree = ast.parse((Path(__file__).resolve().parent / "test_studio_storyboard_ui.py").read_text(encoding="utf-8"))
    return next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == name for t in node.targets))


REACT_STUB = _stand_in("REACT_STUB")
SDK_STUB = _stand_in("SDK_STUB")
COMMON = r"""
import fs from "node:fs";
import { createElement as h, __test as R } from "react";
const API = "/apps/pipeline-studio/api/studio";
const RC = await import(process.env.UI_DIR + "/run_controls.mjs");
const M = await import(process.env.UI_DIR + "/gates_review.mjs");
const calls = [];
const clone = (value) => JSON.parse(JSON.stringify(value));
function apiError(status, payload) {
  const error = new Error(String(payload.error || "HTTP " + status));
  error.name = "ApiError"; error.status = status; error.body = JSON.stringify(payload);
  return error;
}
let route = () => { throw apiError(404, { error: "not_found" }); };
let raw = () => { throw new Error("no raw route"); };
globalThis.__api = {
  get: async (path) => { calls.push({ method: "GET", path }); return clone(route("GET", path, null)); },
  post: async (path, body) => { const copy = clone(body); calls.push({ method: "POST", path, body: copy }); return clone(route("POST", path, copy)); },
  raw: async (path, options) => { calls.push({ method: "RAW", path, options: clone(options) }); return raw(path, options); },
};
function walk(node, fn) { if (!node || typeof node !== "object") return; fn(node); for (const child of node.children || []) walk(child, fn); }
function findAll(predicate) { const out = []; walk(R.tree, (node) => { if (node.props && predicate(node)) out.push(node); }); return out; }
function text(node) { if (typeof node === "string") return node; if (!node) return ""; return (node.children || []).map(text).join(""); }
const allText = () => text(R.tree);
const byLabel = (label) => findAll((node) => node.props["aria-label"] === label);
const one = (label) => { const list = byLabel(label); if (list.length !== 1) throw new Error("expected one " + label + ", found " + list.length); return list[0]; };
const fakeEvent = (node, extra) => ({ preventDefault() {}, stopPropagation() {}, target: node, currentTarget: node, ...(extra || {}) });
async function click(label) { await one(label).props.onClick(fakeEvent(one(label))); return R.flush(); }
async function type(label, value) { await one(label).props.onChange({ target: { value } }); return R.flush(); }
async function tick(label, checked) { await one(label).props.onChange({ target: { checked } }); return R.flush(); }
const posts = (suffix) => calls.filter((c) => c.method === "POST" && c.path === API + suffix).map((c) => c.body);
const gets = () => calls.filter((c) => c.method === "GET").map((c) => c.path);
const live = (name) => text(one(name + " status"));
const alerts = () => findAll((n) => n.props.role === "alert").map(text);
const buttons = () => findAll((n) => n.type === "button").map((n) => [n.props["aria-label"] || text(n), n.props["data-run-control"] === undefined ? null : n.props["data-run-control"]]);
function finish(value) { fs.writeFileSync(process.env.OUT_FILE, JSON.stringify(value)); process.exit(0); }
function serve(data, extra) {
  route = (method, path, body) => {
    if (extra) { const value = extra(method, path, body); if (value !== undefined) return value; }
    if (method === "GET" && path === API + "/gates") return data.gates;
    if (method === "GET" && path === API + "/review-queue") return data.queue;
    if (method === "POST" && path === API + "/gates/decide") return { ok: true, session_id: body.session_id, request_id: body.request_id, action: body.action, event_sha256: "f".repeat(64) };
    if (method === "POST" && path === API + "/review-queue/decide") return { ok: true, entry: { ...data.queue.entries[0], status: "candidate_approved_pending_production_acceptance" } };
    throw apiError(404, { error: "not_found" });
  };
}
async function mount() { R.root = h(M.default, {}); return R.flush(); }
async function openQueue() { const tab = findAll((n) => n.props.role === "tab" && n.props["data-tab"] === "queue")[0]; await tab.props.onClick(); return R.flush(); }
"""

BYTES = b"zz-candidate-bytes"
REQUEST_A, REQUEST_B, REQUEST_C = "a" * 32, "b" * 32, "c" * 32
FINAL_REFUSAL = "Final Delivery Review approval needs a configured reviewer credential"
GATES = {
    "gates": [
        {"waiting": True, "phase": "Storyboard Review", "action": None, "modification": "", "reason": "",
         "session_id": "zz-run-1", "request_id": REQUEST_A, "artifacts": [{"path": "storyboard.json"}],
         "requested_at": "2026-10-07T00:10:00+00:00"},
        {"waiting": True, "phase": "Final Delivery Review", "action": None, "modification": "", "reason": "",
         "session_id": "zz-run-2", "request_id": REQUEST_B, "artifacts": [], "requested_at": "2026-10-07T00:20:00+00:00"},
        {"waiting": False, "phase": "Script Review", "action": "modify", "modification": "tighten the hook",
         "reason": "tighten the hook", "session_id": "zz-run-3", "request_id": REQUEST_C, "artifacts": [],
         "requested_at": "2026-10-06T23:00:00+00:00", "decided_by": "pipeline-studio",
         "decided_at": "2026-10-06T23:05:00+00:00"},
    ],
    "errors": [{"session_id": "zz-bad", "error": "review ledger is unreadable: truncated"}],
    "truncated": False,
}
ENTRY = {
    "entry_id": "zz-entry-v1", "family_id": "zz-family", "label": "Ada 60s cut", "status": "pending_independent_human_review",
    "candidate_only": True, "production_accepted": False, "builder_id": "zz-builder", "package_id": "zz-package",
    "final_media_sha256": hashlib.sha256(BYTES).hexdigest(), "final_media_bytes": len(BYTES),
    "session_id": "zz-run-9", "request_id": "d" * 32, "request_event_sha256": "e" * 64,
    "phase_id": "Candidate Exact A/V Review", "required_review_modes": ["normal_speed", "frame_step"],
    "required_visual_observations": ["faces_stable"], "required_audio_gates": ["pronunciation_passed", "no_clipping"],
    "decision": None, "truth_boundary": "candidate review only",
    "media_route": "/studio/review-queue/media?entry_id=zz-entry-v1",
    "required_disclaimer": "CANDIDATE HUMAN REVIEW — NOT PRODUCTION",
}
DECIDED = {**ENTRY, "entry_id": "zz-entry-v0", "label": "Ada 60s first cut", "status": "rejected",
           "media_route": "/studio/review-queue/media?entry_id=zz-entry-v0",
           "decision": {"type": "rejected", "actor": "pipeline-studio", "actor_role": "approver",
                        "reason": "voice clips in shot 2", "created_at": "2026-10-06T22:00:00+00:00",
                        "event_sha256": "9" * 64}}
QUEUE = {"valid": False, "entries": [ENTRY, DECIDED], "errors": [{"entry_id": "zz-broken", "error": "entry hash changed"}],
         "reviewer": {"actor": "pipeline-studio", "role": "approver"}, "production_accepted": False}
DATA = {"gates": GATES, "queue": QUEUE, "bytes": list(BYTES)}
CHECKS = ["Normal speed", "Frame step", "Faces stable", "Pronunciation passed", "No clipping"]


@unittest.skipIf(NODE is None, "node is needed to load the page modules")
class GatesReview(unittest.TestCase):
    def run_ui(self, scenario: str, data=DATA):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, body in (("react", REACT_STUB), (os.path.join("@kirocrew", "app-sdk"), SDK_STUB)):
                folder = root / "node_modules" / name
                folder.mkdir(parents=True)
                (folder / "package.json").write_text(json.dumps({"name": folder.name, "type": "module", "main": "index.js"}), encoding="utf-8")
                (folder / "index.js").write_text(body, encoding="utf-8")
            ui = root / "ui"
            ui.mkdir()
            for module in PRODUCTION.glob("*.mjs"):
                shutil.copyfile(module, ui / module.name)
            out = root / "out.json"
            script = ("const DATA = " + json.dumps(data) + ";\n" + FAKE_DOM + COMMON + "\ntry {\n" + scenario
                      + "\n} catch (error) { finish({ __error: String((error && error.stack) || error) }); }\n")
            (root / "run.mjs").write_text(script, encoding="utf-8")
            env = {**os.environ, "OUT_FILE": str(out), "UI_DIR": "./ui"}
            proc = subprocess.run([NODE, "run.mjs"], cwd=root, env=env, capture_output=True, text=True,
                                  encoding="utf-8", timeout=90)
            if not out.exists():
                raise AssertionError(proc.stdout[-2000:] + proc.stderr[-2000:])
            value = json.loads(out.read_text(encoding="utf-8"))
        self.assertNotIn("__error", value, value.get("__error"))
        return value

    def test_the_two_reads_render_the_gates_and_the_queue(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
const gates = { gets: gets(), live: live("Gates"), articles: findAll((n) => n.type === "article").map((n) => n.props["aria-label"]),
  buttons: buttons(), text: allText() };
await openQueue();
finish({ gates, queue: { live: live("A/V review queue"), articles: findAll((n) => n.type === "article").map((n) => n.props["aria-label"]),
  buttons: buttons(), checks: findAll((n) => n.type === "input" && n.props.type === "checkbox").map((n) => [n.props["aria-label"], n.props.checked, n.props["data-run-control"] ?? null]),
  text: allText() }, gets: gets() });
""")
        self.assertEqual(out["gates"]["gets"], [API + "/gates", API + "/review-queue"])
        self.assertEqual(out["gates"]["live"], "2 waiting · 3 gates. 1 review ledger could not be read.")
        self.assertEqual(out["gates"]["articles"], ["Gate Storyboard Review for zz-run-1", "Gate Final Delivery Review for zz-run-2",
                                                    "Gate Script Review for zz-run-3"])
        self.assertEqual(out["gates"]["buttons"], [
            ["Gates (2 waiting)", None], ["A/V review queue (1 pending)", None], ["Refresh gates", ""],
            ["Continue Storyboard Review for zz-run-1", ""], ["Modify Storyboard Review for zz-run-1", ""],
            ["Reject Storyboard Review for zz-run-1", ""],
            ["Continue Final Delivery Review for zz-run-2", ""], ["Modify Final Delivery Review for zz-run-2", ""],
            ["Reject Final Delivery Review for zz-run-2", ""]])
        self.assertIn("Modification requested by pipeline-studio at 2026-10-06T23:05:00+00:00: tighten the hook", out["gates"]["text"])
        self.assertIn("zz-bad: review ledger is unreadable: truncated", out["gates"]["text"])
        self.assertEqual(out["queue"]["live"], "1 pending · 2 candidates. 1 invalid queue entry was withheld. Decisions are recorded as "
                                               "pipeline-studio (approver); a candidate approval never grants production or publication authority.")
        self.assertEqual(out["queue"]["articles"], ["Candidate Ada 60s cut", "Candidate Ada 60s first cut"])
        self.assertEqual(out["queue"]["buttons"], [
            ["Gates (2 waiting)", None], ["A/V review queue (1 pending)", None], ["Refresh review queue", ""],
            ["Play Ada 60s cut", ""], ["Approve candidate Ada 60s cut", ""], ["Request retake of Ada 60s cut", ""],
            ["Reject Ada 60s cut", ""], ["Play Ada 60s first cut", ""]])
        self.assertEqual(out["queue"]["checks"], [[f"{label} for Ada 60s cut", False, None] for label in CHECKS])
        self.assertIn("CANDIDATE HUMAN REVIEW — NOT PRODUCTION", out["queue"]["text"])
        self.assertIn("Rejected by pipeline-studio (approver) at 2026-10-06T22:00:00+00:00: voice clips in shot 2", out["queue"]["text"])
        self.assertIn("zz-broken: entry hash changed", out["queue"]["text"])
        self.assertEqual(out["gets"], [API + "/gates", API + "/review-queue"])

    def test_each_gate_decision_sends_its_exact_body(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
await click("Continue Storyboard Review for zz-run-1");
await type("Instructions for Storyboard Review in zz-run-1", "  tighten the hook  ");
await click("Modify Storyboard Review for zz-run-1");
await type("Instructions for Storyboard Review in zz-run-1", "off-brand");
await click("Reject Storyboard Review for zz-run-1");
finish({ posts: posts("/gates/decide"), gets: gets(), live: live("Gates"), alerts: alerts() });
""")
        self.assertEqual(out["posts"], [
            {"session_id": "zz-run-1", "request_id": REQUEST_A, "action": "continue"},
            {"session_id": "zz-run-1", "request_id": REQUEST_A, "action": "modify", "text": "tighten the hook"},
            {"session_id": "zz-run-1", "request_id": REQUEST_A, "action": "reject", "text": "off-brand"}])
        # Each decision re-reads the gates; the queue was read once, on mount.
        self.assertEqual(out["gets"], [API + "/gates", API + "/review-queue"] + [API + "/gates"] * 3)
        self.assertEqual(out["live"], "Recorded reject for Storyboard Review in zz-run-1. 2 waiting · 3 gates. "
                                      "1 review ledger could not be read.")
        self.assertEqual(out["alerts"], [])

    def test_modify_needs_text_and_the_text_is_capped(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
await type("Instructions for Storyboard Review in zz-run-1", "   ");
await click("Modify Storyboard Review for zz-run-1");
const empty = alerts();
await type("Instructions for Storyboard Review in zz-run-1", "x".repeat(2001));
await click("Reject Storyboard Review for zz-run-1");
const long = alerts();
await type("Instructions for Storyboard Review in zz-run-1", "x".repeat(2000));
await click("Reject Storyboard Review for zz-run-1");
finish({ empty, long, posts: posts("/gates/decide").map((b) => [b.action, b.text.length]), after: alerts() });
""")
        self.assertEqual(out["empty"], ["Modify needs instructions: say what to change."])
        self.assertEqual(out["long"], ["Keep the text to 2000 characters or fewer."])
        self.assertEqual(out["posts"], [["reject", 2000]])
        self.assertEqual(out["after"], [])

    def test_a_refused_gate_decision_shows_the_engine_message_exactly(self):
        out = self.run_ui(r"""
serve(DATA, (method, path, body) => {
  if (method !== "POST") return undefined;
  if (body.session_id === "zz-run-2") throw apiError(409, { error: "reviewer_unconfigured", detail: "%FINAL%" });
  throw apiError(409, { error: "gate_refused", detail: "stale or mismatched review request_id" });
});
await mount();
await click("Continue Final Delivery Review for zz-run-2");
const final = alerts();
await click("Continue Storyboard Review for zz-run-1");
finish({ final, both: alerts(), posts: posts("/gates/decide").length, gets: gets().length });
""".replace("%FINAL%", FINAL_REFUSAL))
        self.assertEqual(out["final"], [FINAL_REFUSAL])
        self.assertEqual(out["both"], ["stale or mismatched review request_id", FINAL_REFUSAL])
        self.assertEqual((out["posts"], out["gets"]), (2, 2))  # a refusal re-reads nothing

    def test_each_queue_decision_sends_the_full_checklist(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
await openQueue();
const fill = async (notes, shots) => {
  for (const label of DATA.checks) await tick(label + " for Ada 60s cut", label !== "Frame step");
  await type("Notes for Ada 60s cut", notes);
  await type("Shots to retake for Ada 60s cut", shots);
};
for (const label of DATA.checks) await tick(label + " for Ada 60s cut", true);
await click("Approve candidate Ada 60s cut");
const cleared = findAll((n) => n.type === "input" && n.props.type === "checkbox").map((n) => n.props.checked);
await fill("  voice clips in shot 2 ", " shot-02, ,shot-03 ");
await click("Request retake of Ada 60s cut");
await fill("voice clips in shot 2", "shot-09");
await click("Reject Ada 60s cut");
finish({ posts: posts("/review-queue/decide"), alerts: alerts(), gets: gets(), cleared });
""", {**DATA, "checks": CHECKS})
        everything = {"review_modes": {"normal_speed": True, "frame_step": True}, "visual_observations": {"faces_stable": True},
                      "audio_gates": {"pronunciation_passed": True, "no_clipping": True}}
        partial = {**everything, "review_modes": {"normal_speed": True, "frame_step": False}}
        self.assertEqual(out["posts"], [
            {"entry_id": "zz-entry-v1", "decision": "approve_candidate", "reason": "", **everything, "retake_scope": {}},
            {"entry_id": "zz-entry-v1", "decision": "request_retake", "reason": "voice clips in shot 2", **partial,
             "retake_scope": {"shot_ids": ["shot-02", "shot-03"], "instructions": "voice clips in shot 2"}},
            {"entry_id": "zz-entry-v1", "decision": "reject", "reason": "voice clips in shot 2", **partial, "retake_scope": {}}])
        self.assertEqual(out["alerts"], [])
        # A recorded decision clears that candidate's checklist and re-reads the queue.
        self.assertEqual(out["cleared"], [False] * 5)
        self.assertEqual(out["gets"], [API + "/gates", API + "/review-queue"] + [API + "/review-queue"] * 3)

    def test_an_incomplete_checklist_or_missing_notes_sends_nothing(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
await openQueue();
await tick("Normal speed for Ada 60s cut", true);
await click("Approve candidate Ada 60s cut");
const approve = alerts();
await click("Request retake of Ada 60s cut");
const retake = alerts();
await type("Notes for Ada 60s cut", "   ");
await click("Reject Ada 60s cut");
finish({ approve, retake, reject: alerts(), posts: posts("/review-queue/decide") });
""")
        self.assertEqual(out["approve"], ["Every required review mode, visual observation, and audio gate must pass."])
        self.assertEqual(out["retake"], ["Concrete notes are required for rejection or retake."])
        self.assertEqual(out["reject"], ["Concrete notes are required for rejection or retake."])
        self.assertEqual(out["posts"], [])

    def test_a_candidate_plays_only_when_its_bytes_match_the_queue_entry(self):
        out = self.run_ui(r"""
const response = (bytes, type, status = 200) => ({ ok: status >= 200 && status < 300, status,
  headers: { get: (name) => name.toLowerCase() === "content-type" ? type : null },
  arrayBuffer: async () => new Uint8Array(bytes).buffer, clone() { return this; },
  json: async () => JSON.parse(Buffer.from(bytes).toString("utf8")) });
serve(DATA);
await mount();
await openQueue();
const seen = {};
for (const [name, value] of [["changed", response([...DATA.bytes, 1], "video/mp4")], ["text", response(DATA.bytes, "text/html")],
                             ["gone", response([...Buffer.from(JSON.stringify({ error: "review candidate is unavailable or changed" }))], "application/json", 404)],
                             ["ok", response(DATA.bytes, "video/mp4; codecs=avc1")]]) {
  raw = () => value;
  await click("Play Ada 60s cut");
  seen[name] = { alerts: alerts(), players: findAll((n) => n.type === "video").map((n) => [n.props["aria-label"], String(n.props.src).startsWith("blob:"), n.props.controls]) };
}
finish({ seen, raws: calls.filter((c) => c.method === "RAW").map((c) => [c.path, c.options]) });
""")
        changed = "The candidate's bytes differ from its queue entry, so it is not shown."
        self.assertEqual(out["seen"]["changed"], {"alerts": [changed], "players": []})
        self.assertEqual(out["seen"]["text"], {"alerts": ["The candidate is not a video or audio file (text/html)."], "players": []})
        self.assertEqual(out["seen"]["gone"], {"alerts": ["review candidate is unavailable or changed"], "players": []})
        self.assertEqual(out["seen"]["ok"], {"alerts": [], "players": [["Playback of Ada 60s cut", True, True]]})
        self.assertEqual(out["raws"], [[API + "/review-queue/media?entry_id=zz-entry-v1", {"method": "GET", "cache": "no-store"}]] * 4)

    def test_a_forged_media_route_is_never_requested(self):
        forged = {**ENTRY, "media_route": "/studio/review-queue/media?entry_id=zz-entry-v1&path=../secrets"}
        out = self.run_ui(r"""
serve(DATA);
await mount();
await openQueue();
await click("Play Ada 60s cut");
finish({ alerts: alerts(), raws: calls.filter((c) => c.method === "RAW").length });
""", {**DATA, "queue": {**QUEUE, "entries": [forged]}})
        self.assertEqual(out, {"alerts": ["This queue entry names no valid media route."], "raws": 0})

    def test_a_locked_pc_sends_no_gated_read_and_locks_every_route_control(self):
        out = self.run_ui(r"""
serve(DATA);
RC.setRunCapabilities({ run_controls: false, platform: "win32" });
await mount();
const lockedRead = { gets: gets(), gates: live("Gates") };
await openQueue();
lockedRead.queue = live("A/V review queue");
// Rendered with run controls on, then locked: every control that calls a gated route is marked, nothing else.
RC.setRunCapabilities({ run_controls: true, platform: "darwin" });
serve(DATA);
R.root = null; await R.flush(); await mount();
const toDom = (node) => {
  if (!node || typeof node !== "object") return null;
  const attrs = {};
  for (const [key, value] of Object.entries(node.props || {})) if (typeof value === "string" || typeof value === "number") attrs[key] = String(value);
  const el = new El(String(node.type).replace(/^#/, "x-"), text(node), attrs);
  for (const child of node.children || []) { const d = toDom(child); if (d) el.add(d); }
  return el;
};
const collect = () => {
  const dom = toDom(R.tree);
  const count = RC.lockRunControls(dom, RC.normalizeCapabilities({ run_controls: false, platform: "win32" }));
  const locked = dom.all().filter((e) => e.hasAttribute("data-ps-locked"));
  return { count, locked: locked.map((e) => [RC.controlLabel(e), e.getAttribute("data-ps-locked"), e.getAttribute("aria-disabled")]),
           blocked: locked.every((e) => RC.blockedRunControl(e, RC.normalizeCapabilities({ run_controls: false })) === e) };
};
const gates = collect();
await openQueue();
const queue = collect();
// A 501 run_controls_unavailable answer locks the page and reads "Mac/Linux only".
RC.resetRunCapabilities();
serve(DATA, (method) => { if (method === "GET") throw apiError(501, { error: "run_controls_unavailable" }); });
R.root = null; await R.flush(); calls.length = 0; await mount();
finish({ lockedRead, gates, queue, refused: { gets: gets(), gates: live("Gates"), state: RC.runCapabilities().state } });
""")
        self.assertEqual(out["lockedRead"], {"gets": [], "gates": "Mac/Linux only", "queue": "Mac/Linux only"})
        lock = ["Mac/Linux only", "true"]
        tabs_gates, tabs_queue = "Gates (2 waiting)", "A/V review queue (1 pending)"
        self.assertEqual(out["gates"]["locked"], [[label, *lock] for label in (
            "Refresh gates", "Continue Storyboard Review for zz-run-1", "Modify Storyboard Review for zz-run-1",
            "Reject Storyboard Review for zz-run-1", "Continue Final Delivery Review for zz-run-2",
            "Modify Final Delivery Review for zz-run-2", "Reject Final Delivery Review for zz-run-2")])
        self.assertEqual(out["gates"]["count"], 7)
        self.assertEqual(out["queue"]["locked"], [[label, *lock] for label in (
            "Refresh review queue", "Play Ada 60s cut", "Approve candidate Ada 60s cut",
            "Request retake of Ada 60s cut", "Reject Ada 60s cut", "Play Ada 60s first cut")])
        self.assertEqual(out["queue"]["count"], 6)
        self.assertTrue(out["gates"]["blocked"] and out["queue"]["blocked"])
        self.assertNotIn(tabs_gates, [row[0] for row in out["gates"]["locked"]])
        self.assertNotIn(tabs_queue, [row[0] for row in out["queue"]["locked"]])
        self.assertEqual(out["refused"], {"gets": [API + "/gates", API + "/review-queue"], "gates": "Mac/Linux only", "state": "off"})

    def test_a_refused_read_shows_the_server_detail(self):
        out = self.run_ui(r"""
serve(DATA, (method, path) => {
  if (path === API + "/review-queue") throw apiError(409, { error: "review_queue_refused", detail: "review queue root is unsafe" });
});
await mount();
await openQueue();
finish({ queue: live("A/V review queue"), articles: findAll((n) => n.type === "article").length });
""")
        self.assertEqual(out, {"queue": "review queue root is unsafe", "articles": 0})

    def test_the_section_tablist_roves_with_the_keys(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
const list = () => findAll((n) => n.props.role === "tablist")[0];
const state = () => findAll((n) => n.props.role === "tab").map((n) => [n.props["data-tab"], n.props["aria-selected"], n.props.tabIndex, n.props["aria-pressed"] ?? null]);
const focused = [], seen = [];
const start = state();
for (const key of ["ArrowRight", "ArrowRight", "ArrowLeft", "Home", "End", "ArrowDown", "Enter"]) {
  let prevented = false;
  list().props.onKeyDown({ key, preventDefault() { prevented = true; }, currentTarget: { querySelector: (sel) => ({ focus() { focused.push(sel); } }) } });
  await R.flush();
  seen.push([key, prevented, state().filter((t) => t[1] === true).map((t) => t[0])[0], findAll((n) => n.props.role === "tabpanel").map((n) => n.props["aria-label"])]);
}
finish({ start, seen, focused, label: list().props["aria-label"] });
""")
        self.assertEqual(out["start"], [["gates", True, 0, None], ["queue", False, -1, None]])
        self.assertEqual(out["seen"], [
            ["ArrowRight", True, "queue", ["A/V review queue"]], ["ArrowRight", True, "gates", ["Gates"]],
            ["ArrowLeft", True, "queue", ["A/V review queue"]], ["Home", True, "gates", ["Gates"]],
            ["End", True, "queue", ["A/V review queue"]], ["ArrowDown", False, "queue", ["A/V review queue"]],
            ["Enter", False, "queue", ["A/V review queue"]]])
        self.assertEqual(out["focused"], [f'[data-tab="{t}"]' for t in ("queue", "gates", "queue", "gates", "queue")])
        self.assertEqual(out["label"], "Gates and review")


class Wiring(unittest.TestCase):
    def test_the_section_is_a_production_shell_tab_built_from_tabs_mjs(self):
        shell = (PRODUCTION / "studio.mjs").read_text(encoding="utf-8")
        self.assertIn('import GatesReviewPage from "./gates_review.mjs";', shell)
        self.assertIn('["review", "Gates & review"]', shell)
        source = (PRODUCTION / "gates_review.mjs").read_text(encoding="utf-8")
        self.assertIn('import { tabListKeyDown, tabProps } from "./tabs.mjs";', source)
        self.assertIn('import { useAppApi } from "./studio_api.mjs";', source)
        self.assertEqual(source.count("...tabProps(id, section)"), 1)
        self.assertEqual(source.count("onKeyDown: tabListKeyDown(SECTION_IDS, section, setSection)"), 1)
        self.assertNotIn("aria-pressed", source)
        # Every studio route this page calls is one of R31 Q's five; it adds none.
        self.assertEqual(sorted(set(__import__("re").findall(r'API \+ "(/[a-z/-]+)', source))),
                         ["/gates", "/gates/decide", "/review-queue", "/review-queue/decide"])
        self.assertIn('"/studio/review-queue/media?entry_id="', source)


if __name__ == "__main__":
    unittest.main()
