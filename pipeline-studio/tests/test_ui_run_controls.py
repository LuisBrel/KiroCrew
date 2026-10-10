"""Run controls (2.0): ui/dist/production/run_controls.mjs under node, no browser, no network.

The backend's GET /capabilities answer decides whether this PC may start, save, edit or retake.
These checks cover both states, a failed read (treated as run_controls false), and a gated write
the backend refuses with 501 {"error": "run_controls_unavailable"}: each locked case refuses the
gated route before it is sent and shows "Mac/Linux only". PS_RUN_CONTROLS points the same checks
at another module (the red runs in the R30 evidence used deliberately broken copies).
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
PRODUCTION = APP / "ui" / "dist" / "production"
MODULE = Path(os.environ.get("PS_RUN_CONTROLS") or PRODUCTION / "run_controls.mjs")
NODE = shutil.which("node")
STUDIO = "/apps/pipeline-studio/api/studio"

# A DOM stand-in: just what lockRunControls/blockedRunControl touch.
FAKE_DOM = r"""
class El {
  constructor(tag, text, attrs = {}) { this.tagName = tag.toUpperCase(); this.textContent = text; this.attrs = {...attrs}; this.parent = null; this.kids = []; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  hasAttribute(k) { return k in this.attrs; }
  removeAttribute(k) { delete this.attrs[k]; }
  add(...kids) { for (const k of kids) { k.parent = this; this.kids.push(k); } return this; }
  all() { return this.kids.flatMap(k => [k, ...k.all()]); }
  querySelectorAll() { return this.all().filter(e => ['BUTTON', 'INPUT'].includes(e.tagName) || e.hasAttribute('data-run-control')); }
  closest(sel) { for (let e = this; e; e = e.parent) if (sel === '[data-ps-locked]' && e.hasAttribute('data-ps-locked')) return e; return null; }
}
const tree = () => {
  const root = new El('div', '');
  const els = {
    save: new El('button', 'Save draft', {'data-run-control': ''}),
    validate: new El('button', 'Validate 2 edits'),
    launch: new El('button', 'Launch saved draft', {title: 'Start saved draft', 'data-run-control': ''}),
    pick: new El('button', 'Pick', {'aria-label': 'Pick take t44 for frame f02', 'data-run-control': ''}),
    take: new El('input', '', {'aria-label': 'Use this take: minimax-h3', 'data-run-control': ''}),
    stop: new El('button', 'Stop animatic'),
    quote: new El('button', 'Get quote'),
    cut: new El('button', 'Cut', {'data-run-control': ''}),
    tab: new El('button', 'Storyboard'),
    marked: new El('div', 'custom', {'data-run-control': 'x'}),
    unmarked: new El('button', 'Save draft'),
  };
  const label = new El('span', 'Save');
  els.save.add(label);
  root.add(...Object.values(els));
  return {root, els, label};
};
const marks = (els) => Object.fromEntries(Object.entries(els).map(([k, e]) =>
  [k, [e.getAttribute('aria-disabled'), e.getAttribute('data-ps-locked'), e.getAttribute('title')]]));
"""


@unittest.skipIf(NODE is None, "node is needed to load the page modules")
class RunControls(unittest.TestCase):
    def node(self, body: str, timeout: int = 20):
        script = ("const m = await import(process.env.PS_RC_URL);\n" + FAKE_DOM +
                  "const out = await (async () => {\n" + body + "\n})();\n"
                  "process.stdout.write(JSON.stringify(out));\n")
        env = dict(os.environ, PS_RC_URL=MODULE.resolve().as_uri())
        try:
            proc = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True,
                                  text=True, encoding="utf-8", timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            self.fail(f"the run-controls logic did not finish within {timeout}s")
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        return json.loads(proc.stdout)

    def test_the_capabilities_read_decides_the_state(self):
        out = self.node(r"""
const seen = [];
const answer = (value) => ({get: async (path, options) => { seen.push([path, options]); return value; }});
const failing = {get: async (path) => { seen.push([path]); throw Object.assign(new Error('HTTP 503'), {status: 503}); }};
const on = await m.loadRunCapabilities(answer({run_controls: true, platform: 'darwin', reason: null, missing: []}));
const off = await m.loadRunCapabilities(answer({run_controls: false, platform: 'win32', reason: 'Mac/Linux only', missing: ['fcntl', 'os.killpg']}));
const odd = await m.loadRunCapabilities(answer({run_controls: 'yes'}));
const failed = await m.loadRunCapabilities(failing);
m.resetRunCapabilities();
return {seen, on, off, odd, failed, start: m.runCapabilities(), locked: [on, off, odd, failed].map(c => m.isLocked(c))};
""")
        route = "/apps/pipeline-studio/api/capabilities"
        self.assertEqual(out["seen"], [[route, {"redirect": "error"}]] * 3 + [[route]])
        self.assertEqual(out["on"], {"run_controls": True, "platform": "darwin", "reason": None, "missing": [], "state": "on"})
        self.assertEqual(out["off"], {"run_controls": False, "platform": "win32", "reason": "Mac/Linux only",
                                      "missing": ["fcntl", "os.killpg"], "state": "off"})
        self.assertEqual(out["odd"], {"run_controls": False, "platform": "", "reason": "Mac/Linux only", "missing": [], "state": "off"})
        self.assertEqual(out["failed"], {"run_controls": False, "platform": "", "reason": "Mac/Linux only", "missing": [], "state": "unreadable"})
        self.assertEqual(out["start"], {"run_controls": False, "platform": "", "reason": None, "missing": [], "state": "checking"})
        self.assertEqual(out["locked"], [False, True, True, True])

    def test_a_locked_page_refuses_gated_routes_before_sending_them(self):
        out = self.node(r"""
const sent = [];
const host = {get: async (p) => { sent.push(['GET', p]); return {ok: true}; }, post: async (p, b) => { sent.push(['POST', p]); return {ok: true}; }};
const result = {};
for (const caps of [{run_controls: false, platform: 'win32'}, null, {run_controls: true, platform: 'darwin'}, 'checking']) {
  if (caps === null) m.setRunCapabilities(m.unreadableCapabilities());
  else if (caps === 'checking') m.resetRunCapabilities();
  else m.setRunCapabilities(caps);
  const api = m.gateApi(host);
  const tries = {};
  for (const [method, path] of [['POST', '/start'], ['POST', '/storyboard/edit'], ['GET', '/history/catalog'],
                                ['POST', '/validate'], ['GET', '/snapshot'], ['POST', '/video-quote']]) {
    const url = '%STUDIO%' + path;
    try { await (method === 'GET' ? api.get(url) : api.post(url, {})); tries[method + ' ' + path] = 'sent'; }
    catch (e) { tries[method + ' ' + path] = [e.message, e.status, e.body]; }
  }
  result[m.runCapabilities().state] = tries;
}
return {result, sent: sent.length};
""".replace("%STUDIO%", STUDIO))
        refused = ["Mac/Linux only", 501, '{"error":"run_controls_unavailable"}']
        locked = {"POST /start": refused, "POST /storyboard/edit": refused, "GET /history/catalog": refused,
                  "POST /validate": "sent", "GET /snapshot": "sent", "POST /video-quote": "sent"}
        self.assertEqual(out["result"]["off"], locked)
        self.assertEqual(out["result"]["unreadable"], locked)
        everything = {k: "sent" for k in locked}
        self.assertEqual(out["result"]["on"], everything)
        self.assertEqual(out["result"]["checking"], everything)  # the backend decides until it has answered
        self.assertEqual(out["sent"], 3 + 3 + 6 + 6)

    def test_a_501_run_controls_answer_locks_the_page_and_reads_mac_linux_only(self):
        out = self.node(r"""
const refuse = (status, payload) => Object.assign(new Error('HTTP ' + status), {name: 'ApiError', status, body: JSON.stringify(payload)});
let answer = refuse(501, {error: 'run_controls_unavailable'});
const host = {get: async () => ({}), post: async () => { throw answer; }};
m.setRunCapabilities({run_controls: true, platform: 'linux'});
const api = m.gateApi(host);
const first = await api.post('%STUDIO%/save', {}).then(() => 'resolved', e => [e.message, e.status, m.isRunControlsError(e)]);
const after = m.runCapabilities();
m.setRunCapabilities({run_controls: true, platform: 'linux'});
answer = refuse(501, {error: 'not_implemented'});
const other = await api.post('%STUDIO%/save', {}).then(() => 'resolved', e => [e.message, e.status, m.isRunControlsError(e)]);
const still = m.runCapabilities().state;
m.resetRunCapabilities();
return {first, after, other, still};
""".replace("%STUDIO%", STUDIO))
        self.assertEqual(out["first"], ["Mac/Linux only", 501, True])
        self.assertEqual(out["after"], {"run_controls": False, "platform": "linux", "reason": "Mac/Linux only", "missing": [], "state": "off"})
        self.assertEqual(out["other"], ["HTTP 501", 501, False])
        self.assertEqual(out["still"], "on")

    def test_locked_run_controls_are_aria_disabled_with_the_visible_reason(self):
        out = self.node(r"""
const {root, els} = tree();
m.setRunCapabilities({run_controls: false, platform: 'win32'});
const lockedCount = m.lockRunControls(root);
const locked = marks(els);
const blocked = [m.blockedRunControl(els.save.kids[0]) === els.save, m.blockedRunControl(els.validate)];
const again = m.lockRunControls(root);
m.setRunCapabilities({run_controls: true, platform: 'darwin'});
const onCount = m.lockRunControls(root);
const unlocked = marks(els);
const free = m.blockedRunControl(els.save);
m.resetRunCapabilities();
const checking = m.lockRunControls(tree().root);
return {lockedCount, locked, blocked, again, onCount, unlocked, free, checking};
""")
        reason = ["true", "Mac/Linux only", "Mac/Linux only"]
        none = [None, None, None]
        self.assertEqual(out["lockedCount"], 6)
        self.assertEqual(out["locked"], {
            "save": reason, "validate": none, "launch": reason, "pick": reason, "take": reason,
            "stop": none, "quote": none, "cut": reason, "tab": none, "marked": reason, "unmarked": none})
        self.assertEqual(out["blocked"], [True, None])
        self.assertEqual(out["again"], 6)
        self.assertEqual(out["onCount"], 0)
        self.assertEqual(out["unlocked"], {
            "save": none, "validate": none, "launch": [None, None, "Start saved draft"], "pick": none, "take": none,
            "stop": none, "quote": none, "cut": none, "tab": none, "marked": none, "unmarked": none})
        self.assertIsNone(out["free"])
        self.assertEqual(out["checking"], 0)

    def test_the_chrome_words_for_each_state(self):
        out = self.node(r"""
const r = [];
m.resetRunCapabilities(); r.push(m.runControlsLabel());
m.setRunCapabilities({run_controls: true, platform: 'darwin'}); r.push(m.runControlsLabel());
m.setRunCapabilities({run_controls: false, platform: 'win32'}); r.push(m.runControlsLabel());
m.setRunCapabilities(m.unreadableCapabilities()); r.push(m.runControlsLabel());
m.resetRunCapabilities();
return r;
""")
        self.assertEqual(out, [
            {"tone": "neutral", "text": "Run controls: checking", "detail": "Asking the backend whether this PC can run the pipeline."},
            {"tone": "success", "text": "Run controls on", "detail": "This PC can run the pipeline (darwin)."},
            {"tone": "warning", "text": "Run controls: Mac/Linux only",
             "detail": "Run controls need macOS or Linux: this PC (win32) cannot start, save, edit or retake. Views still work."},
            {"tone": "warning", "text": "Run controls: Mac/Linux only",
             "detail": "The backend did not say whether this PC can run the pipeline, so start, save, edit and retake are off. Views still work."},
        ])

    def test_the_gated_route_list_is_exact(self):
        out = self.node("return [m.GATED_ROUTES, m.STUDIO_API, m.CAPABILITIES_ROUTE, m.RUN_CONTROLS_REASON, m.RUN_CONTROLS_ERROR];")
        self.assertEqual(out, [[
            "GET /history/catalog", "GET /history/run",
            "POST /ai-propose", "POST /save", "POST /start", "POST /recover", "POST /retake",
            "POST /storyboard/create", "POST /storyboard/edit", "POST /storyboard/generate", "POST /storyboard/retake",
            "POST /storyboard/shot-asset",
            "POST /compare/plan", "POST /compare/start", "POST /compare/use",
            "POST /history/plan", "POST /history/check", "POST /history/save", "POST /history/start",
            "GET /gates", "POST /gates/decide", "GET /review-queue", "POST /review-queue/decide", "GET /review-queue/media",
            "POST /packaging/build", "POST /publish/draft", "POST /publish/confirm", "POST /publish/upload",
            "POST /analytics/normalize",  # R31 L11: the analytics export write
            "POST /assets/create", "POST /assets/reuse",  # R33: gated by the backend since R31 P10
        ], STUDIO, "/apps/pipeline-studio/api/capabilities", "Mac/Linux only", "run_controls_unavailable"])

    def test_the_page_gates_exactly_the_routes_the_backend_gates(self):
        # R33: the page's copy of the list may not drift from backend/studio_bridge.py's GATED.
        spec = importlib.util.spec_from_file_location("ps_bridge_gated", APP / "backend" / "studio_bridge.py")
        bridge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bridge)
        backend = sorted(f"{method} {path[len('/studio'):]}" for method, path in bridge.GATED)
        self.assertEqual(len(backend), 31)
        self.assertEqual(sorted(self.node("return m.GATED_ROUTES;")), backend)

    def test_the_raw_door_is_gated_and_reads_a_501_as_mac_linux_only(self):
        # R31 G: the A/V candidate's bytes come back raw (GET /review-queue/media streams them), so
        # gateApi passes raw() through the same lock as get() and post().
        out = self.node(r"""
const sent = [];
const respond = (status, payload) => ({status, ok: status < 300, clone() { return this; }, json: async () => payload});
let answer = respond(200, {});
const host = {get: async () => ({}), post: async () => ({}), raw: async (p, o) => { sent.push([p, o]); return answer; }};
const media = '%STUDIO%/review-queue/media?entry_id=zz-entry-v1';
const tryRaw = async (api, path, options) => api.raw(path, options).then(r => ['response', r.status], e => [e.message, e.status, m.isRunControlsError(e)]);
m.setRunCapabilities({run_controls: false, platform: 'win32'});
const locked = await tryRaw(m.gateApi(host), media, {method: 'GET'});
const lockedSent = sent.length;
m.setRunCapabilities({run_controls: true, platform: 'darwin'});
const open = await tryRaw(m.gateApi(host), media, {method: 'GET', cache: 'no-store'});
answer = respond(501, {error: 'not_implemented'});
const other = await tryRaw(m.gateApi(host), media);
answer = respond(501, {error: 'run_controls_unavailable'});
const refused = await tryRaw(m.gateApi(host), media);
const after = m.runCapabilities().state;
m.setRunCapabilities({run_controls: true, platform: 'darwin'});
const missing = await tryRaw(m.gateApi({get: host.get, post: host.post}), media);
m.resetRunCapabilities();
return {locked, lockedSent, open, other, refused, after, missing, sent, error: m.NO_RAW_CLIENT};
""".replace("%STUDIO%", STUDIO))
        media = STUDIO + "/review-queue/media?entry_id=zz-entry-v1"
        self.assertEqual(out["locked"], ["Mac/Linux only", 501, True])
        self.assertEqual(out["lockedSent"], 0)
        self.assertEqual(out["open"], ["response", 200])
        self.assertEqual(out["other"], ["response", 501])
        self.assertEqual(out["refused"], ["Mac/Linux only", 501, True])
        self.assertEqual(out["after"], "off")
        self.assertEqual(out["error"], "This KiroCrew build has no raw client, so the candidate cannot be read here.")
        self.assertEqual(out["missing"], [out["error"], None, False])
        self.assertEqual(out["sent"], [[media, {"method": "GET", "cache": "no-store"}], [media, None], [media, None]])

    def test_every_run_control_label_is_one_its_module_renders(self):
        # R31 U: page, compare and history mark their run controls with data-run-control; R31 T6:
        # storyboard.mjs does too (tests/test_studio_storyboard_controls.py), so no module is matched by label.
        labels = self.node("return m.RUN_CONTROL_LABELS;")
        self.assertEqual(sorted(labels), [])
        self.assertEqual(sum(len(v) for v in labels.values()), 0)
        for module, entries in labels.items():
            source = (PRODUCTION / module).read_text(encoding="utf-8")
            for label in entries:
                with self.subTest(module=module, label=label):
                    # A string literal that is the label or starts with it ("Lock " + label, "Use this take: " + name).
                    self.assertRegex(source, r'"' + re.escape(label) + r'(?:"|[ :])')

    def test_the_moved_tabs_mark_every_run_control_with_the_attribute(self):
        # One attribute at each call site that renders a run control; the label rows are the
        # 16 former RUN_CONTROL_LABELS entries of these modules plus History's two gated reads.
        attribute = '"data-run-control": ""'
        sites = {name: (PRODUCTION / name).read_text(encoding="utf-8").count(attribute)
                 for name in ("page.mjs", "compare.mjs", "history.mjs", "studio.mjs")}
        self.assertEqual(sites, {"page.mjs": 6, "compare.mjs": 3, "history.mjs": 1, "studio.mjs": 0})
        for module, entries in MARKED.items():
            lines = (PRODUCTION / module).read_text(encoding="utf-8").splitlines()
            for label in entries:
                with self.subTest(module=module, label=label):
                    rendered = re.compile(r'"' + re.escape(label) + r'(?:"|[ :])')
                    hits = [line for line in lines if rendered.search(line) and attribute in line]
                    self.assertTrue(hits, f"no marked control renders {label!r}")
        history = (PRODUCTION / "history.mjs").read_text(encoding="utf-8")
        self.assertEqual(sorted(re.findall(r'\brunButton\("([^"]+)"', history)), sorted(GATED_HISTORY))
        self.assertEqual(sorted(re.findall(r'(?<![\w.])button\("([^"]+)"', history)), [
            "Clear unused speech budget", "Download receipt-bound video", "Inspect exact output",
            "Prepare this failed run for recovery", "Use this completed run for a retake"])


GATED_HISTORY = ["Validate configuration", "Save immutable draft", "Check exact saved launch",
                 "Launch checked candidate", "Refresh run evidence", "Refresh workflow/run catalog"]
MARKED = {
    "page.mjs": ["Save draft", "Launch saved draft", "Retake shot", "Retake voice", "Rebuild edit",
                 "Replace local shot", "Recover", "Apply as draft", "Suggest edits"],
    "compare.mjs": ["Plan compare", "Start compare", "Use this take"],
}


if __name__ == "__main__":
    unittest.main()
