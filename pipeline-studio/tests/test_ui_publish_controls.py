"""R31 P10 fix round 1: the Production studio's Publish tab, the post controls that ask.

production/publish.mjs builds a run's packaging (POST /studio/packaging/build), writes a
publish draft (POST /studio/publish/draft), lists the drafts and shows one draft's full card
(GET /studio/publish/drafts), and posts one draft only after a yes to THAT post: Post opens a
confirmation repeating the draft's title, privacy and sha256, and its yes calls
POST /studio/publish/confirm then POST /studio/publish/upload. While upload_enabled is not
exactly true, Confirm this draft and Post are disabled with the exact off text. The real
module runs under node on the React stand-in of tests/test_studio_storyboard_ui.py (read
from that file, not imported) and the DOM stand-in of tests/test_ui_run_controls.py. Every
route is a scripted fake: no browser, no network, nothing posted.
"""
from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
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
const M = await import(process.env.UI_DIR + "/publish.mjs");
const calls = [];
const clone = (value) => JSON.parse(JSON.stringify(value));
function apiError(status, payload) {
  const error = new Error(String(payload.error || "HTTP " + status));
  error.name = "ApiError"; error.status = status; error.body = JSON.stringify(payload);
  return error;
}
let route = () => { throw apiError(404, { error: "not_found" }); };
const host = {
  get: async (path) => { calls.push({ method: "GET", path }); return clone(route("GET", path, null)); },
  post: async (path, body) => { const copy = clone(body); calls.push({ method: "POST", path, body: copy }); return clone(route("POST", path, copy)); },
};
globalThis.__api = RC.gateApi(host);
function walk(node, fn) { if (!node || typeof node !== "object") return; fn(node); for (const child of node.children || []) walk(child, fn); }
function findAll(predicate) { const out = []; walk(R.tree, (node) => { if (node.props && predicate(node)) out.push(node); }); return out; }
function text(node) { if (typeof node === "string") return node; if (!node) return ""; return (node.children || []).map(text).join(""); }
const label = (node) => node.props["aria-label"] || text(node);
const button = (name) => { const list = findAll((n) => n.type === "button" && label(n) === name); if (list.length !== 1) throw new Error("expected one button " + name + ", found " + list.length); return list[0]; };
const field = (name) => { const list = findAll((n) => (n.type === "input" || n.type === "textarea") && n.props["aria-label"] === name); if (list.length !== 1) throw new Error("expected one field " + name); return list[0]; };
const fakeEvent = (node) => ({ preventDefault() {}, stopPropagation() {}, target: node, currentTarget: node });
async function click(name) { await button(name).props.onClick(fakeEvent(button(name))); return R.flush(); }
async function type(name, value) { await field(name).props.onChange({ target: { value } }); return R.flush(); }
const posts = () => calls.filter((c) => c.method === "POST").map((c) => [c.path.slice(API.length), c.body]);
const gets = () => calls.filter((c) => c.method === "GET").map((c) => c.path);
const status = (name) => text(findAll((n) => n.props["aria-label"] === name + " status")[0]);
const alerts = () => findAll((n) => n.props.role === "alert").map(text);
const buttons = () => findAll((n) => n.type === "button").map((n) => [label(n), n.props["data-run-control"] === undefined ? null : n.props["data-run-control"]]);
const dialogs = () => findAll((n) => n.props.role === "dialog").map((n) => n.children.map(text));
const offTexts = () => findAll((n) => n.props.className === "vpb-off").map(text);
const facts = () => [findAll((n) => n.type === "dt").map(text), findAll((n) => n.type === "dd").map(text)];
function finish(value) { fs.writeFileSync(process.env.OUT_FILE, JSON.stringify(value)); process.exit(0); }
let tokens = 0;
function serve(data, extra) {
  route = (method, path, body) => {
    if (extra) { const value = extra(method, path, body); if (value !== undefined) return value; }
    if (method === "GET" && path === API + "/publish/drafts") return data.list;
    if (method === "GET" && path === API + "/publish/drafts?draft_id=" + data.one.draft_id) return data.one;
    if (method === "POST" && path === API + "/publish/confirm") {
      tokens += 1;
      return { draft_id: body.draft_id, draft_sha256: body.draft_sha256, confirmation: String(tokens).repeat(32), expires_in_s: 300,
        message: "Confirmed this exact draft for one post. Post it within 5 minutes, or confirm again." };
    }
    if (method === "POST" && path === API + "/publish/upload") return { draft_id: body.draft_id, video_id: "zzprobe000" + tokens, watch_url: "https://www.youtube.com/watch?v=zzprobe000" + tokens, privacy_status: "private" };
    if (method === "POST" && path === API + "/packaging/build") throw apiError(409, { error: "no_local_writer", detail: data.noWriter });
    throw apiError(404, { error: "not_found" });
  };
}
async function mount() { R.root = h(M.default, {}); return R.flush(); }
async function openDraft() { await mount(); await click("Open Landing on Fumes"); }
"""

DRAFT_ID = "a" * 32
SHA = "b" * 64
NO_WRITER = ("no local packaging writer is bound: configs/publishing/packaging-writer.json has writer null. On the "
             "Mac, once LM Studio has the model loaded (M04), set writer to {\"provider\": \"lm_studio\", "
             "\"model_id\": \"<the loaded model>\"}")
OFF_TEXT = "YouTube upload is off (Luis turns it on in data/config.json)"
REFUSAL = ("videos.list: the unit cost is not recorded in configs/publishing/youtube-quota.json; the quota cannot be "
           "checked")
OPEN_ROW = "model minimax-h3: eu_ok false (risk accepted: decided 2026-10-05)"
DRAFT = {
    "run_id": "run-0001", "platform": "youtube", "title": "Landing on Fumes", "title_variant": 1,
    "privacy_status": "private", "video": {"path": "workspace/runs/run-0001/final.mp4", "sha256": "d" * 64},
    "thumbnail": {"variant": 2, "prompt": "mission control 1969", "overlay_text": "1202 ALARM", "layer": "editorial",
                  "file": {"path": "workspace/runs/run-0001/thumb.png", "sha256": "e" * 64}},
    "description": "The Apollo 11 landing.\n\n00:00 Descent\n00:20 Alarm\n00:40 Contact",
    "tags": ["apollo 11", "history"], "hashtags": ["#Apollo11", "#History"],
    "chapters": [{"start_s": 0, "stamp": "00:00", "title": "Descent"}, {"start_s": 20, "stamp": "00:20", "title": "Alarm"},
                 {"start_s": 40, "stamp": "00:40", "title": "Contact"}],
    "packaging": {"path": "workspace/publish/run-0001/youtube/packaging.json", "sha256": "c" * 64},
    "disclosure": {"field": "status.containsSyntheticMedia", "how": "api", "value": True,
                   "reasons": ["realistic synthetic or altered content", "AI-generated music: ace-step-1.5"],
                   "c2pa": "C2PA: NOT CHECKED (no signer)"},
    "rights_ledger": {"path": "workspace/publish/run-0001/rights-ledger.json", "sha256": "f" * 64, "open": [OPEN_ROW]},
    "quota": {"verdict": "refuse", "refusals": [REFUSAL]},
}
ROW = {"draft_id": DRAFT_ID, "run_id": "run-0001", "platform": "youtube", "title": "Landing on Fumes",
       "created_at": "2026-10-07T01:00:00+00:00", "sha256": SHA, "disclose": True, "quota_verdict": "refuse",
       "posted": False}


def data(upload=None):
    flag = {} if upload is None else {"upload_enabled": upload}
    return {"list": {"drafts": [ROW], "count": 1, **flag},
            "one": {"draft_id": DRAFT_ID, "sha256": SHA, "draft": DRAFT, "posted": None, **flag},
            "noWriter": NO_WRITER}


@unittest.skipIf(NODE is None, "node is needed to load the page modules")
class PublishControls(unittest.TestCase):
    def run_ui(self, scenario: str, value=None, capabilities=True):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, body in (("react", REACT_STUB), (os.path.join("@kirocrew", "app-sdk"), SDK_STUB)):
                folder = root / "node_modules" / name
                folder.mkdir(parents=True)
                (folder / "package.json").write_text(json.dumps({"name": folder.name, "type": "module", "main": "index.js"}),
                                                     encoding="utf-8")
                (folder / "index.js").write_text(body, encoding="utf-8")
            ui = root / "ui"
            ui.mkdir()
            for module in PRODUCTION.glob("*.mjs"):
                shutil.copyfile(module, ui / module.name)
            out = root / "out.json"
            caps = ("RC.setRunCapabilities({run_controls: true, platform: 'darwin'});\n" if capabilities
                    else "RC.setRunCapabilities({run_controls: false, platform: 'win32'});\n")
            script = ("const DATA = " + json.dumps(value or data(True)) + ";\n" + FAKE_DOM + COMMON + caps + "\ntry {\n"
                      + scenario + "\n} catch (error) { finish({ __error: String((error && error.stack) || error) }); }\n")
            (root / "run.mjs").write_text(script, encoding="utf-8")
            env = {**os.environ, "OUT_FILE": str(out), "UI_DIR": "./ui"}
            proc = subprocess.run([NODE, "run.mjs"], cwd=root, env=env, capture_output=True, text=True,
                                  encoding="utf-8", timeout=90)
            if not out.exists():
                raise AssertionError(proc.stdout[-2000:] + proc.stderr[-2000:])
            result = json.loads(out.read_text(encoding="utf-8"))
        self.assertNotIn("__error", result, result.get("__error"))
        return result

    def test_the_tab_lists_the_drafts_and_opens_one_draft_card_with_every_field(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
const first = { gets: gets(), cells: findAll((n) => n.type === "td").map(text) };
await click("Open Landing on Fumes");
finish({ first, gets: gets(), facts: facts(), buttons: buttons(), posts: posts() });
""", data(False))
        self.assertEqual(out["first"]["gets"], [API + "/publish/drafts"])
        self.assertEqual(out["first"]["cells"], ["Landing on Fumes", "run-0001", "youtube", "2026-10-07T01:00:00+00:00",
                                                 SHA, "Disclose", "Refused", "Not posted", "Open"])
        self.assertEqual(out["gets"], [API + "/publish/drafts", API + "/publish/drafts?draft_id=" + DRAFT_ID])
        self.assertEqual(out["facts"], [
            ["Draft sha256 (what a post confirms)", "Privacy", "Platform · run", "Video", "Thumbnail", "Description",
             "Tags", "Hashtags", "Chapters", "AI disclosure", "Rights ledger", "YouTube quota", "Packaging", "Posted"],
            [SHA, "private", "youtube · run-0001", "workspace/runs/run-0001/final.mp4",
             "Variant 3: mission control 1969 + overlay \u201c1202 ALARM\u201d (editorial layer)"
             "workspace/runs/run-0001/thumb.png",
             "The Apollo 11 landing.\n\n00:00 Descent\n00:20 Alarm\n00:40 Contact", "apollo 11, history",
             "#Apollo11 #History", "00:00 Descent00:20 Alarm00:40 Contact",
             "Disclose: status.containsSyntheticMedia = truerealistic synthetic or altered content"
             "AI-generated music: ace-step-1.5C2PA: NOT CHECKED (no signer)",
             "workspace/publish/run-0001/rights-ledger.json" + "f" * 64 + OPEN_ROW,
             "Refused" + REFUSAL, "workspace/publish/run-0001/youtube/packaging.json" + "c" * 64, "Not posted"]])
        self.assertEqual(out["buttons"], [["Build packaging", ""], ["Create draft", ""], ["Refresh drafts", None],
                                          ["Open Landing on Fumes", None], ["Confirm this draft", ""], ["Post", ""]])
        self.assertEqual(out["posts"], [])

    def test_while_upload_is_not_exactly_true_confirm_and_post_are_disabled_with_the_exact_text(self):
        for upload in (None, False, "true", 1):
            with self.subTest(upload_enabled=upload):
                out = self.run_ui(r"""
serve(DATA);
await openDraft();
const shown = { off: offTexts(), confirm: [button("Confirm this draft").props.disabled, button("Confirm this draft").props.title],
  post: [button("Post").props.disabled, button("Post").props.title] };
await button("Confirm this draft").props.onClick(fakeEvent(null)); await R.flush();
await button("Post").props.onClick(fakeEvent(null)); await R.flush();
finish({ shown, posts: posts(), dialogs: dialogs() });
""", data(upload))
                self.assertEqual(out["shown"], {"off": [OFF_TEXT, OFF_TEXT], "confirm": [True, OFF_TEXT],
                                                "post": [True, OFF_TEXT]})
                self.assertEqual((out["posts"], out["dialogs"]), ([], []))

    def test_post_asks_for_this_post_then_confirms_then_uploads(self):
        out = self.run_ui(r"""
serve(DATA);
await openDraft();
const enabled = [button("Confirm this draft").props.disabled, button("Post").props.disabled, offTexts()];
await click("Post");
const asked = { dialogs: dialogs(), posts: posts(), yes: button("Yes, post this draft").props["data-run-control"] };
await click("Yes, post this draft");
finish({ enabled, asked, posts: posts(), dialogs: dialogs(), status: status("Post"), gets: gets() });
""")
        self.assertEqual(out["enabled"], [False, False, []])
        self.assertEqual(out["asked"], {"dialogs": [["Post this draft to YouTube?", "Title: Landing on Fumes",
                                                     "Privacy: private", "Draft sha256: " + SHA,
                                                     "Yes posts this exact draft once. Another post needs Post and a new yes.",
                                                     "Yes, post this draftCancel"]],
                                        "posts": [], "yes": ""})
        body = {"draft_id": DRAFT_ID, "draft_sha256": SHA}
        self.assertEqual(out["posts"], [["/publish/confirm", body],
                                        ["/publish/upload", {**body, "confirmation": "1" * 32}]])
        self.assertEqual(out["dialogs"], [])
        self.assertEqual(out["status"], "Posted Landing on Fumes: video zzprobe0001 · https://www.youtube.com/watch?v=zzprobe0001.")
        self.assertEqual(out["gets"][-2:], [API + "/publish/drafts", API + "/publish/drafts?draft_id=" + DRAFT_ID])

    def test_a_second_post_needs_a_new_yes(self):
        out = self.run_ui(r"""
serve(DATA);
await openDraft();
await click("Post");
await click("Yes, post this draft");
const after = { posts: posts().length, yes: findAll((n) => n.type === "button" && label(n) === "Yes, post this draft").length };
await click("Post");
await click("Cancel");
const cancelled = { posts: posts().length, dialogs: dialogs() };
await click("Post");
const pending = posts().length;
await click("Yes, post this draft");
finish({ after, cancelled, pending, posts: posts() });
""")
        self.assertEqual(out["after"], {"posts": 2, "yes": 0})
        self.assertEqual(out["cancelled"], {"posts": 2, "dialogs": []})
        self.assertEqual(out["pending"], 2)
        body = {"draft_id": DRAFT_ID, "draft_sha256": SHA}
        self.assertEqual(out["posts"], [["/publish/confirm", body], ["/publish/upload", {**body, "confirmation": "1" * 32}],
                                        ["/publish/confirm", body], ["/publish/upload", {**body, "confirmation": "2" * 32}]])

    def test_confirm_this_draft_mints_one_confirmation_for_the_exact_sha(self):
        out = self.run_ui(r"""
serve(DATA);
await openDraft();
await click("Confirm this draft");
finish({ posts: posts(), status: status("Post"), dialogs: dialogs() });
""")
        self.assertEqual(out["posts"], [["/publish/confirm", {"draft_id": DRAFT_ID, "draft_sha256": SHA}]])
        self.assertEqual(out["status"], "Confirmed this exact draft for one post. Post it within 5 minutes, or confirm again.")
        self.assertEqual(out["dialogs"], [])

    def test_build_packaging_sends_its_exact_body_and_shows_the_engines_refusal(self):
        out = self.run_ui(r"""
serve(DATA);
await mount();
await type("Run id", " run-0002 ");
await type("Topic", "Apollo 11");
await click("Build packaging");
const missing = { alerts: alerts(), posts: posts() };
await type("Summary", "A history short.");
await type("Chapter timeline path (optional)", "workspace/runs/run-0002/chapter-timeline.json");
await click("Build packaging");
const pair = { alerts: alerts(), posts: posts() };
await type("Chapter timeline path (optional)", "");
await click("Build packaging");
const refused = { alerts: alerts(), posts: posts() };
route = ((inner) => (method, path, body) => path === API + "/packaging/build"
  ? { run_id: "run-0002", platform: "youtube", path: "workspace/publish/run-0002/youtube/packaging.json", sha256: "9".repeat(64) }
  : inner(method, path, body))(route);
await type("Chapter timeline path (optional)", "workspace/runs/run-0002/chapter-timeline.json");
await type("Chapter timeline sha256 (optional)", "8".repeat(64));
await click("Build packaging");
finish({ missing, pair, refused, built: { alerts: alerts(), status: status("Build packaging"), posts: posts() } });
""")
        self.assertEqual(out["missing"], {"alerts": ["Build packaging needs a run id, a platform, a topic and a summary."],
                                          "posts": []})
        self.assertEqual(out["pair"], {"alerts": ["Give the chapter timeline's path and its sha256 (64 lowercase hex), or "
                                                  "neither."], "posts": []})
        body = {"run_id": "run-0002", "platform": "youtube", "brief": {"topic": "Apollo 11", "summary": "A history short."},
                "timeline": None}
        self.assertEqual(out["refused"], {"alerts": [NO_WRITER], "posts": [["/packaging/build", body]]})
        timeline = {"path": "workspace/runs/run-0002/chapter-timeline.json", "sha256": "8" * 64}
        self.assertEqual(out["built"], {
            "alerts": [], "status": "Packaging written: workspace/publish/run-0002/youtube/packaging.json · sha256 " + "9" * 64,
            "posts": [["/packaging/build", body], ["/packaging/build", {**body, "timeline": timeline}]]})

    def test_create_draft_checks_its_json_then_posts_it_and_opens_the_new_draft(self):
        request = {"run_id": "run-0001", "platform": "youtube", "title": 1, "thumbnail": 2,
                   "video": {"path": "workspace/runs/run-0001/final.mp4", "sha256": "d" * 64}, "thumbnail_file": None,
                   "captions": [], "facts": {}, "editorial": {}, "template": "r3-documentary-history", "voice": None,
                   "rights": {"models": [], "music": [], "assets": [], "stock": []}, "completion": None}
        out = self.run_ui(r"""
serve(DATA, (method, path) => path === API + "/publish/draft"
  ? { draft_id: DATA.one.draft_id, path: "workspace/publish/drafts/" + DATA.one.draft_id + ".json", sha256: DATA.one.sha256 }
  : undefined);
await mount();
const template = JSON.parse(field("Draft request (JSON)").props.value);
await type("Draft request (JSON)", "{\"run_id\": \"run-0001\"}");
await click("Create draft");
const partial = { alerts: alerts(), posts: posts() };
await type("Draft request (JSON)", "not json");
await click("Create draft");
const broken = { alerts: alerts(), posts: posts() };
await type("Draft request (JSON)", JSON.stringify(REQUEST));
await click("Create draft");
finish({ template: Object.keys(template), partial, broken, posts: posts(), status: status("Create draft"), gets: gets(),
  card: findAll((n) => n.type === "article").map((n) => n.props["aria-label"]) });
""".replace("REQUEST", json.dumps(request)))
        keys = ["run_id", "platform", "title", "thumbnail", "video", "thumbnail_file", "captions", "facts", "editorial",
                "template", "voice", "rights", "completion"]
        self.assertEqual(out["template"], keys)
        message = "The draft request must be one JSON object with exactly: " + ", ".join(keys) + "."
        self.assertEqual(out["partial"], {"alerts": [message], "posts": []})
        self.assertEqual(out["broken"], {"alerts": [message], "posts": []})
        self.assertEqual(out["posts"], [["/publish/draft", request]])
        self.assertEqual(out["status"], f"Draft written: workspace/publish/drafts/{DRAFT_ID}.json · sha256 {SHA}")
        self.assertEqual(out["gets"], [API + "/publish/drafts", API + "/publish/drafts",
                                       API + "/publish/drafts?draft_id=" + DRAFT_ID])
        self.assertEqual(out["card"], ["Draft Landing on Fumes"])

    def test_without_run_controls_every_publish_write_is_refused_before_it_is_sent(self):
        out = self.run_ui(r"""
serve(DATA);
await openDraft();
await type("Run id", "run-0002"); await type("Topic", "Apollo 11"); await type("Summary", "A history short.");
await click("Build packaging");
const build = alerts();
await click("Create draft");
const draft = alerts();
await click("Confirm this draft");
const confirm = alerts();
await click("Post");
await click("Yes, post this draft");
finish({ build, draft, confirm, post: alerts(), posts: posts(), gets: gets(),
  gated: ["/packaging/build", "/publish/draft", "/publish/confirm", "/publish/upload"].map((p) => RC.isGatedRoute("POST", API + p)),
  drafts: RC.isGatedRoute("GET", API + "/publish/drafts") });
""", capabilities=False)
        only = "Mac/Linux only"
        self.assertEqual(out["build"], [only])
        self.assertEqual(out["draft"], [only, only])
        self.assertEqual(out["confirm"], [only, only, only])
        self.assertEqual(out["post"], [only, only, only])
        self.assertEqual(out["posts"], [])
        self.assertEqual(out["gets"], [API + "/publish/drafts", API + "/publish/drafts?draft_id=" + DRAFT_ID])
        self.assertEqual((out["gated"], out["drafts"]), ([True, True, True, True], False))


if __name__ == "__main__":
    unittest.main()
