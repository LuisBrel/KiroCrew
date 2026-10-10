"""The Assets view (R30 A): a read-only 1.2 view of configs/assets in ui/dist/studio.mjs.

model.mjs owns the route and turns the backend's asset-list answer into table rows; studio.mjs
adds the "The library > Assets" nav entry and renders the table with the 1.2 classes, which
carry the --ps-* tokens. The render checks mount the real studio.mjs in node on a small DOM
stand-in with a fake api.get: no browser, no network.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DIST = APP / "ui" / "dist"
MODEL = Path(os.environ.get("PS_UI_MODEL") or DIST / "model.mjs")
STUDIO = Path(os.environ.get("PS_UI_STUDIO") or DIST / "studio.mjs")
NODE = shutil.which("node")
ASSETS = "/apps/pipeline-studio/api/studio/assets"

ANSWER = {
    "assets": [
        {"id": "ada", "kind": "character", "name": "Ada", "agents_may_reuse": True, "files": 1, "guidelines": "",
         "consent": {"required": True, "status": "recorded", "basis": "fictional"},
         "licence": {"required": True, "status": "recorded", "id": "own-work"},
         "used_in": {"recipes": ["recipe:ada-closeup"], "runs": ["run:run-a", "studio:s1"]}},
        {"id": "station", "kind": "location", "name": "Blue-hour station", "agents_may_reuse": False, "files": 2,
         "guidelines": "", "consent": {"required": False, "status": "not_recorded", "basis": None},
         "licence": {"required": False, "status": "not_recorded", "id": None},
         "used_in": {"recipes": [], "runs": []}},
    ],
    "invalid": [{"file": "narrator.json", "error": "AssetConsentMissing",
                 "detail": "narrator.json: a voice asset needs consent"}],
    "counts": {"assets": 2, "invalid": 1, "by_kind": {"character": 1, "voice": 0, "location": 1, "prop": 0,
                                                      "style": 0, "music": 0, "other": 0}},
    "production_approved": False,
}

# A DOM stand-in: just what studio.mjs touches while it mounts and renders a view.
FAKE_DOM = r"""
class Node {}
class Text extends Node { constructor(d) { super(); this.data = String(d); this.parentNode = null; } get textContent() { return this.data; } }
const listeners = new WeakMap();
class Element extends Node {
  constructor(tag) { super(); this.tagName = String(tag).toUpperCase(); this.attrs = {}; this.childNodes = []; this.parentNode = null; this.style = {}; this.open = false;
    const self = this;
    this.dataset = new Proxy({}, {get: (_t, k) => self.attrs['data-' + String(k).replace(/[A-Z]/g, c => '-' + c.toLowerCase())],
      set: (_t, k, v) => { self.attrs['data-' + String(k).replace(/[A-Z]/g, c => '-' + c.toLowerCase())] = String(v); return true; }});
    this.classList = {add: (...c) => this._cls(c, true), remove: (...c) => this._cls(c, false),
      toggle: (c, on) => { const has = this._classes().includes(c); this._cls([c], on === undefined ? !has : !!on); },
      contains: c => this._classes().includes(c)}; }
  _classes() { return (this.attrs.class || '').split(/\s+/).filter(Boolean); }
  _cls(names, on) { const set = new Set(this._classes()); for (const n of names) on ? set.add(n) : set.delete(n); this.attrs.class = [...set].join(' '); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  hasAttribute(k) { return k in this.attrs; }
  removeAttribute(k) { delete this.attrs[k]; }
  get hidden() { return 'hidden' in this.attrs; } set hidden(v) { if (v) this.attrs.hidden = ''; else delete this.attrs.hidden; }
  get title() { return this.attrs.title || ''; } set title(v) { this.attrs.title = String(v); }
  get className() { return this.attrs.class || ''; } set className(v) { this.attrs.class = String(v); }
  get children() { return this.childNodes.filter(n => n instanceof Element); }
  get parentElement() { return this.parentNode; }
  get isConnected() { for (let e = this; e; e = e.parentNode) if (e === document.body) return true; return false; }
  get textContent() { return this.childNodes.map(n => n.textContent).join(''); }
  set textContent(v) { this.replaceChildren(); if (v !== '' && v != null) this.append(String(v)); }
  append(...kids) { for (const k of kids) { const n = k instanceof Node ? k : new Text(k); if (n.parentNode) n.parentNode.childNodes.splice(n.parentNode.childNodes.indexOf(n), 1); n.parentNode = this; this.childNodes.push(n); } }
  appendChild(n) { this.append(n); return n; }
  replaceChildren(...kids) { for (const n of this.childNodes) n.parentNode = null; this.childNodes = []; this.append(...kids); }
  remove() { if (this.parentNode) { this.parentNode.childNodes.splice(this.parentNode.childNodes.indexOf(this), 1); this.parentNode = null; } }
  contains(n) { for (let e = n; e; e = e.parentNode) if (e === this) return true; return false; }
  all() { return this.children.flatMap(c => [c, ...c.all()]); }
  _match(sel) { if (sel.startsWith('#')) return this.attrs.id === sel.slice(1);
    if (sel === '[data-key]') return 'data-key' in this.attrs; return sel.split(',').some(t => this.tagName === t.trim().toUpperCase()); }
  querySelector(sel) { return this.all().find(e => e._match(sel)) || null; }
  querySelectorAll(sel) { return this.all().filter(e => e._match(sel)); }
  closest(sel) { for (let e = this; e instanceof Element; e = e.parentNode) if (e._match(sel)) return e; return null; }
  addEventListener(type, fn) { const m = listeners.get(this) || {}; (m[type] ||= []).push(fn); listeners.set(this, m); }
  removeEventListener(type, fn) { const m = listeners.get(this) || {}; m[type] = (m[type] || []).filter(f => f !== fn); }
  focus() { document.activeElement = this; }
  close() { this.open = false; } showModal() { this.open = true; }
  getBoundingClientRect() { return {left: 0, right: 0, top: 0, bottom: 0}; }
}
globalThis.Node = Node;
globalThis.document = {createElement: t => new Element(t), createElementNS: (_ns, t) => new Element(t),
  createTextNode: d => new Text(d), activeElement: null, body: new Element('body'), head: new Element('head')};
const click = el => { for (const fn of (listeners.get(el) || {}).click || []) fn({type: 'click', target: el, currentTarget: el, preventDefault() {}, stopPropagation() {}}); };
const flush = async () => { for (let i = 0; i < 6; i++) await new Promise(r => setTimeout(r, 0)); };
const leaves = el => el instanceof Text ? (el.data.trim() ? [el.data.trim()] : []) : el.childNodes.flatMap(leaves);
const memory = () => { const m = {}; return {getItem: k => m[k] ?? null, setItem: (k, v) => { m[k] = String(v); }}; };
const BASE = '/apps/pipeline-studio/api';
const READS = {[BASE + '/status']: {status: 'active', tranche_total: 0, tranche_done: 0},
  [BASE + '/workflows']: {workflows: []}, [BASE + '/source-work']: {source_work: []}, [BASE + '/canaries']: {canaries: []}};
async function mount(assets) {
  const calls = [];
  const api = {get: async path => { calls.push(path); if (path in READS) return READS[path];
    if (path === BASE + '/studio/assets') { const a = typeof assets === 'function' ? assets() : assets; if (a instanceof Error) throw a; return a; }
    throw Object.assign(new Error('API 404'), {status: 404, body: '{"error":"not found"}'}); }};
  const root = document.createElement('div');
  document.body.append(root);
  const handle = s.mountPipelineStudio(root, {api, hostTheme: 'light', storage: memory()});
  await flush();
  return {root, calls, handle};
}
const byKey = (root, key) => root.all().find(e => e.getAttribute('data-key') === key);
const view = root => root.all().find(e => e.hasAttribute('class') && e.classList.contains('ps-view'));
const tableRows = root => { const t = view(root).all().find(e => e.tagName === 'TABLE');
  return t ? t.all().filter(e => e.tagName === 'TR').map(tr => tr.children.map(c => leaves(c))) : null; };
"""


@unittest.skipIf(NODE is None, "node is needed to load the page modules")
class Assets(unittest.TestCase):
    def node(self, body: str, timeout: int = 30):
        script = ("const m = await import(process.env.PS_MODEL_URL);\n"
                  "const s = await import(process.env.PS_STUDIO_URL);\n" + FAKE_DOM +
                  "const out = await (async () => {\n" + body + "\n})();\n"
                  "process.stdout.write(JSON.stringify(out));\n")
        env = dict(os.environ, PS_MODEL_URL=MODEL.resolve().as_uri(), PS_STUDIO_URL=STUDIO.resolve().as_uri(),
                   PS_ANSWER=json.dumps(ANSWER))
        try:
            proc = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True,
                                  text=True, encoding="utf-8", timeout=timeout, env=env, check=False)
        except subprocess.TimeoutExpired:
            self.fail(f"the page logic did not finish within {timeout}s")
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        return json.loads(proc.stdout)

    # ---------------------------------------------------------------- model.mjs

    def test_the_assets_route_is_the_signed_studio_read_the_sdk_permits(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_ui_model import sdk_permits
        declared = json.loads((APP / "app.json").read_text(encoding="utf-8"))["permissions"]["api"]
        route = self.node("return m.ROUTES.assets;")
        self.assertEqual(route, ASSETS)
        self.assertTrue(sdk_permits(route, declared))

    def test_the_answer_becomes_one_row_per_asset(self):
        out = self.node("return m.normalizeAssets(JSON.parse(process.env.PS_ANSWER));")
        self.assertEqual(out, {
            "rows": [
                {"id": "ada", "name": "Ada", "kind": "character", "kindLabel": "Character", "files": 1,
                 "consent": {"text": "Recorded \u00b7 fictional", "tone": "success"},
                 "licence": {"text": "Recorded \u00b7 own-work", "tone": "success"},
                 "reuse": {"text": "Yes", "tone": "success"},
                 "usedIn": {"text": "1 recipe \u00b7 2 runs", "ids": ["recipe:ada-closeup", "run:run-a", "studio:s1"]}},
                {"id": "station", "name": "Blue-hour station", "kind": "location", "kindLabel": "Location", "files": 2,
                 "consent": {"text": "Not required", "tone": "muted"},
                 "licence": {"text": "Not required", "tone": "muted"},
                 "reuse": {"text": "No", "tone": "muted"},
                 "usedIn": {"text": "0 recipes \u00b7 0 runs", "ids": []}},
            ],
            "invalid": [{"file": "narrator.json", "error": "AssetConsentMissing",
                         "detail": "narrator.json: a voice asset needs consent"}],
        })

    def test_a_required_record_the_answer_lacks_shows_as_missing(self):
        out = self.node("return m.normalizeAssets({assets: [{id: 'v', kind: 'voice', name: 'V', agents_may_reuse: 'yes',"
                        " consent: {required: true, status: 'not_recorded', basis: null}, licence: {required: true},"
                        " used_in: {}}]}).rows[0];")
        self.assertEqual((out["consent"], out["licence"], out["reuse"], out["usedIn"]), (
            {"text": "Missing", "tone": "danger"}, {"text": "Missing", "tone": "danger"},
            {"text": "No", "tone": "muted"}, {"text": "0 recipes \u00b7 0 runs", "ids": []}))

    def test_a_read_settles_ready_empty_or_unavailable(self):
        out = self.node(r"""
const ready = await m.settleAssets(Promise.resolve(JSON.parse(process.env.PS_ANSWER)));
const empty = await m.settleAssets(Promise.resolve({assets: [], invalid: []}));
const odd = await m.settleAssets(Promise.resolve({items: []}));
const failed = await m.settleAssets(Promise.reject(Object.assign(new Error('API 502: x'), {status: 502, body: '{"error":"studio helper failed"}'})));
return [ready.state, ready.rows.length, ready.invalid.length, empty.state, odd.state, odd.error.detail, failed.state, failed.error.title, failed.error.detail];
""")
        self.assertEqual(out, ["ready", 2, 1, "empty", "unavailable", 'The backend answer has no "assets" list.',
                               "unavailable", "Backend not running", "studio helper failed"])

    # ---------------------------------------------------------------- studio.mjs

    def test_the_library_nav_group_holds_the_assets_view(self):
        studio = STUDIO.read_text(encoding="utf-8")
        self.assertIn("navGroup('The library', [['assets', 'Assets', 'image']])", studio)

    def test_the_assets_view_is_read_only_until_it_is_opened(self):
        out = self.node(r"""
const answer = JSON.parse(process.env.PS_ANSWER);
const {root, calls} = await mount(answer);
const before = [...calls];
const crumbBefore = root.all().find(e => e.tagName === 'STRONG' && e.parentNode?.classList?.contains('ps-breadcrumb'))?.textContent;
click(byKey(root, 'nav:assets'));
await flush();
const crumb = root.all().find(e => e.tagName === 'STRONG' && e.parentNode?.classList?.contains('ps-breadcrumb'))?.textContent;
return {before, after: calls.slice(before.length), crumbBefore, crumb,
  current: byKey(root, 'nav:assets').getAttribute('aria-current'), count: leaves(byKey(root, 'nav:assets'))};
""")
        base = "/apps/pipeline-studio/api"
        self.assertEqual(sorted(out["before"]), sorted([base + "/status", base + "/workflows",
                                                        base + "/source-work", base + "/canaries"]))
        self.assertEqual(out["after"], [ASSETS])
        self.assertEqual((out["crumbBefore"], out["crumb"], out["current"]), ("Overview", "Assets", "page"))
        self.assertEqual(out["count"], ["Assets", ",", "2"])

    def test_the_assets_table_lists_kind_consent_licence_reuse_and_used_in(self):
        out = self.node(r"""
const {root} = await mount(JSON.parse(process.env.PS_ANSWER));
click(byKey(root, 'nav:assets'));
await flush();
const v = view(root);
const banner = v.all().find(e => e.classList.contains('ps-banner'));
return {title: v.querySelector('h1')?.textContent, rows: tableRows(root), banner: banner ? leaves(banner) : null,
  tones: v.all().filter(e => e.tagName === 'TD').flatMap(td => td.all().filter(b => b.classList.contains('ps-badge')).map(b => b.className))};
""")
        self.assertEqual(out["title"], "Assets")
        self.assertEqual(out["rows"], [
            [["Asset"], ["Kind"], ["Consent"], ["Licence"], ["Agents may reuse"], ["Used in"]],
            [["Ada", "ada"], ["Character"], ["Recorded \u00b7 fictional"], ["Recorded \u00b7 own-work"], ["Yes"],
             ["1 recipe \u00b7 2 runs", "recipe:ada-closeup", "run:run-a", "studio:s1"]],
            [["Blue-hour station", "station"], ["Location"], ["Not required"], ["Not required"], ["No"],
             ["0 recipes \u00b7 0 runs"]],
        ])
        self.assertEqual(out["banner"], ["1 asset file could not be read",
                                         "AssetConsentMissing: narrator.json: a voice asset needs consent"])
        self.assertEqual(out["tones"], [
            "ps-badge ps-tone-success", "ps-badge ps-tone-success", "ps-badge ps-tone-success",
            "ps-badge ps-tone-muted", "ps-badge ps-tone-muted", "ps-badge ps-tone-muted"])

    def test_an_unreadable_library_is_an_error_not_an_empty_table(self):
        out = self.node(r"""
const failing = Object.assign(new Error('API 502: x'), {status: 502, body: '{"error":"studio asset-list helper failed to complete"}'});
const {root} = await mount(failing);
click(byKey(root, 'nav:assets'));
await flush();
const v = view(root);
const banner = v.all().find(e => e.classList.contains('ps-error'));
return {table: tableRows(root), banner: banner ? leaves(banner) : null, count: leaves(byKey(root, 'nav:assets'))};
""")
        self.assertIsNone(out["table"])
        self.assertEqual(out["banner"][:2], ["Backend not running", "studio asset-list helper failed to complete"])
        self.assertEqual(out["banner"][-1], "Try again")
        self.assertEqual(out["count"], ["Assets", "!", "unavailable"])

    def test_an_empty_library_says_so(self):
        out = self.node(r"""
const {root} = await mount({assets: [], invalid: [], counts: {assets: 0, invalid: 0}});
click(byKey(root, 'nav:assets'));
await flush();
const empty = view(root).all().find(e => e.classList.contains('ps-empty'));
return {table: tableRows(root), empty: empty ? leaves(empty) : null};
""")
        self.assertIsNone(out["table"])
        self.assertEqual(out["empty"], ["No assets yet",
                                        "configs/assets holds no asset files in the configured checkout."])

    def test_refresh_on_the_assets_view_reads_the_library_again(self):
        out = self.node(r"""
let n = 0;
const answer = JSON.parse(process.env.PS_ANSWER);
const {root, calls, handle} = await mount(() => { n += 1; return n === 1 ? answer : {...answer, assets: answer.assets.slice(0, 1), invalid: []}; });
click(byKey(root, 'nav:assets'));
await flush();
const first = tableRows(root).length;
await handle.refresh();
await flush();
return {reads: calls.filter(p => p.endsWith('/studio/assets')).length, first, second: tableRows(root).length};
""")
        self.assertEqual(out, {"reads": 2, "first": 3, "second": 2})

    def test_the_view_adds_no_colour_literal(self):
        studio = STUDIO.read_text(encoding="utf-8")
        start = studio.index("function viewAssets(")
        end = studio.index("\n  }\n", start)
        self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", studio[start:end]), [])


if __name__ == "__main__":
    unittest.main()
