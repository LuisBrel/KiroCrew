"""R31 P10: the Publish drafts view, a read-only view of the engine's publish drafts.

model.mjs owns the two routes and turns GET /studio/publish/drafts answers into rows and a
draft card; studio.mjs adds the "Publishing > Publish drafts" nav entry and renders them with
the exact draft sha256 a post would have to confirm. The view only reads: it has no post
button, and it says whether upload is on. The render checks mount the real studio.mjs in node
on test_ui_assets.py's DOM stand-in with a fake api.get: no browser, no network.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ui_assets import FAKE_DOM  # noqa: E402  the DOM stand-in the Assets view tests use

APP = Path(__file__).resolve().parents[1]
DIST = APP / "ui" / "dist"
MODEL = DIST / "model.mjs"
STUDIO = DIST / "studio.mjs"
NODE = shutil.which("node")
DRAFTS = "/apps/pipeline-studio/api/studio/publish/drafts"
DRAFT_ID = "a" * 32
SHA = "b" * 64

LIST = {"drafts": [
    {"draft_id": DRAFT_ID, "run_id": "run-0001", "platform": "youtube", "title": "Landing on Fumes",
     "created_at": "2026-10-07T00:10:00+00:00", "sha256": SHA, "disclose": True, "quota_verdict": "refuse",
     "posted": False},
    {"draft_id": "c" * 32, "run_id": "run-0002", "platform": "youtube-shorts", "title": "Eagle in 60 s",
     "created_at": "2026-10-07T00:20:00+00:00", "sha256": "d" * 64, "disclose": False, "quota_verdict": "ask",
     "posted": True}],
    "count": 2, "upload_setting": "Pipeline Studio data/config.json youtube_upload_enabled (off when absent)",
    "upload_enabled": False}

ONE = {"draft_id": DRAFT_ID, "sha256": SHA, "posted": None, "upload_enabled": False, "draft": {
    "draft_id": DRAFT_ID, "run_id": "run-0001", "platform": "youtube", "title": "Landing on Fumes",
    "video": {"path": "workspace/runs/run-0001/final.mp4", "sha256": "e" * 64, "bytes": 27},
    "thumbnail": {"variant": 2, "prompt": "mission control 1969", "overlay_text": "1202 ALARM", "layer": "editorial",
                  "file": None},
    "description": "The Apollo 11 landing.\n\n00:00 Descent\n00:20 Alarm\n00:40 Contact",
    "tags": ["apollo 11", "history"], "hashtags": ["#Apollo11", "#History"],
    "chapters": [{"start_s": 0, "stamp": "00:00", "title": "Descent"}, {"start_s": 20, "stamp": "00:20", "title": "Alarm"},
                 {"start_s": 40, "stamp": "00:40", "title": "Contact"}],
    "disclosure": {"platform": "youtube", "field": "status.containsSyntheticMedia", "how": "api", "value": True,
                   "reasons": ["realistic synthetic or altered content", "AI-generated music: ace-step-1.5"],
                   "c2pa_read": True, "c2pa": "C2PA: NOT CHECKED (no signer)"},
    "rights_ledger": {"path": "workspace/publish/run-0001/rights-ledger.json", "sha256": "f" * 64,
                      "open": ["model minimax-h3: eu_ok false (risk accepted: decided 2026-10-05)"]},
    "quota": {"verdict": "refuse", "refusals": ["videos.list: the unit cost is not recorded"],
              "estimate": {"units": None, "uploads": 1, "unknown": ["videos.list"]}}}}

MOUNT = r"""
async function mountPublish(list, one) {
  const calls = [];
  const api = {get: async path => { calls.push(path); if (path in READS) return READS[path];
    if (path === BASE + '/studio/publish/drafts') { if (list instanceof Error) throw list; return list; }
    if (path.startsWith(BASE + '/studio/publish/drafts?draft_id=')) return one;
    throw Object.assign(new Error('API 404'), {status: 404, body: '{"error":"not found"}'}); }};
  const root = document.createElement('div');
  document.body.append(root);
  const handle = s.mountPipelineStudio(root, {api, hostTheme: 'light', storage: memory()});
  await flush();
  return {root, calls, handle};
}
"""


@unittest.skipIf(NODE is None, "node is needed to load the page modules")
class PublishDrafts(unittest.TestCase):
    def node(self, body: str, timeout: int = 30):
        script = ("const m = await import(process.env.PS_MODEL_URL);\n"
                  "const s = await import(process.env.PS_STUDIO_URL);\n" + FAKE_DOM + MOUNT +
                  "const out = await (async () => {\n" + body + "\n})();\n"
                  "process.stdout.write(JSON.stringify(out));\n")
        env = dict(os.environ, PS_MODEL_URL=MODEL.resolve().as_uri(), PS_STUDIO_URL=STUDIO.resolve().as_uri(),
                   PS_LIST=json.dumps(LIST), PS_ONE=json.dumps(ONE))
        try:
            proc = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True,
                                  text=True, encoding="utf-8", timeout=timeout, env=env, check=False)
        except subprocess.TimeoutExpired:
            self.fail(f"the page logic did not finish within {timeout}s")
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        return json.loads(proc.stdout)

    def test_the_routes_are_the_signed_studio_reads_the_sdk_permits(self):
        from test_ui_model import sdk_permits
        declared = json.loads((APP / "app.json").read_text(encoding="utf-8"))["permissions"]["api"]
        out = self.node(f"return [m.ROUTES.publishDrafts, m.ROUTES.publishDraft('{DRAFT_ID}')];")
        self.assertEqual(out, [DRAFTS, f"{DRAFTS}?draft_id={DRAFT_ID}"])
        for route in out:
            self.assertTrue(sdk_permits(route, declared))

    def test_the_list_becomes_one_row_per_draft(self):
        out = self.node("return m.normalizeDrafts(JSON.parse(process.env.PS_LIST));")
        self.assertEqual(out, {"uploadEnabled": False, "rows": [
            {"id": DRAFT_ID, "runId": "run-0001", "platform": "youtube", "title": "Landing on Fumes",
             "created": "2026-10-07T00:10:00+00:00", "sha256": SHA,
             "disclosure": {"text": "Disclose", "tone": "warning"},
             "quota": {"text": "Refused", "tone": "danger"}, "posted": {"text": "Not posted", "tone": "muted"}},
            {"id": "c" * 32, "runId": "run-0002", "platform": "youtube-shorts", "title": "Eagle in 60 s",
             "created": "2026-10-07T00:20:00+00:00", "sha256": "d" * 64,
             "disclosure": {"text": "Not needed", "tone": "muted"},
             "quota": {"text": "Within quota (asks)", "tone": "success"}, "posted": {"text": "Posted", "tone": "success"}},
        ]})

    def test_upload_is_off_unless_the_answer_says_exactly_true(self):
        out = self.node("return [m.normalizeDrafts({drafts: []}).uploadEnabled, "
                        "m.normalizeDrafts({drafts: [], upload_enabled: 'true'}).uploadEnabled, "
                        "m.normalizeDrafts({drafts: [], upload_enabled: 1}).uploadEnabled, "
                        "m.normalizeDrafts({drafts: [], upload_enabled: true}).uploadEnabled];")
        self.assertEqual(out, [False, False, False, True])

    def test_a_read_settles_ready_empty_or_unavailable(self):
        out = self.node(r"""
const ready = await m.settleDrafts(Promise.resolve(JSON.parse(process.env.PS_LIST)));
const empty = await m.settleDrafts(Promise.resolve({drafts: [], upload_enabled: true}));
const odd = await m.settleDrafts(Promise.resolve({items: []}));
const failed = await m.settleDrafts(Promise.reject(Object.assign(new Error('API 502: x'), {status: 502, body: '{"error":"studio publish-draft-list helper failed to complete"}'})));
return [ready.state, ready.rows.length, ready.uploadEnabled, empty.state, empty.uploadEnabled, odd.state, odd.error.detail, failed.state, failed.error.detail];
""")
        self.assertEqual(out, ["ready", 2, False, "empty", True, "unavailable",
                               'The backend answer has no "drafts" list.', "unavailable",
                               "studio publish-draft-list helper failed to complete"])

    def test_one_draft_becomes_the_card_luis_confirms(self):
        out = self.node("return m.normalizeDraft(JSON.parse(process.env.PS_ONE));")
        self.assertEqual(out, {
            "id": DRAFT_ID, "sha256": SHA, "title": "Landing on Fumes", "platform": "youtube", "runId": "run-0001",
            "video": "workspace/runs/run-0001/final.mp4", "thumbnail": "Variant 3: mission control 1969 + overlay \u201c1202 ALARM\u201d (editorial layer)",
            "description": "The Apollo 11 landing.\n\n00:00 Descent\n00:20 Alarm\n00:40 Contact",
            "tags": ["apollo 11", "history"], "hashtags": ["#Apollo11", "#History"],
            "chapters": ["00:00 Descent", "00:20 Alarm", "00:40 Contact"],
            "disclosure": {"text": "Disclose: status.containsSyntheticMedia = true", "tone": "warning",
                           "reasons": ["realistic synthetic or altered content", "AI-generated music: ace-step-1.5"],
                           "c2pa": "C2PA: NOT CHECKED (no signer)"},
            "rights": {"path": "workspace/publish/run-0001/rights-ledger.json", "sha256": "f" * 64,
                       "open": ["model minimax-h3: eu_ok false (risk accepted: decided 2026-10-05)"]},
            "quota": {"text": "Refused", "tone": "danger", "refusals": ["videos.list: the unit cost is not recorded"]},
            "posted": None, "uploadEnabled": False})

    def test_the_publishing_nav_group_holds_the_view(self):
        studio = STUDIO.read_text(encoding="utf-8")
        self.assertIn("navGroup('Publishing', [['publish', 'Publish drafts', 'external']])", studio)

    def test_the_view_reads_nothing_until_it_is_opened_then_lists_the_drafts(self):
        out = self.node(r"""
const {root, calls} = await mountPublish(JSON.parse(process.env.PS_LIST), JSON.parse(process.env.PS_ONE));
const before = calls.length;
click(byKey(root, 'nav:publish'));
await flush();
const v = view(root);
const banner = v.all().find(e => e.classList.contains('ps-banner'));
const crumb = root.all().find(e => e.tagName === 'STRONG' && e.parentNode?.classList?.contains('ps-breadcrumb'))?.textContent;
return {after: calls.slice(before), crumb, title: v.querySelector('h1')?.textContent, rows: tableRows(root),
  banner: banner ? leaves(banner) : null, buttons: v.all().filter(e => e.tagName === 'BUTTON').map(b => b.textContent),
  count: leaves(byKey(root, 'nav:publish'))};
""")
        self.assertEqual(out["after"], [DRAFTS])
        self.assertEqual((out["crumb"], out["title"]), ("Publish drafts", "Publish drafts"))
        self.assertEqual(out["rows"], [
            [["Draft"], ["Platform"], ["AI disclosure"], ["Quota"], ["Posted"], ["Draft sha256"], ["Actions"]],
            [["Landing on Fumes", "run-0001"], ["youtube"], ["Disclose"], ["Refused"], ["Not posted"], [SHA],
             ["Show draft"]],
            [["Eagle in 60 s", "run-0002"], ["youtube-shorts"], ["Not needed"], ["Within quota (asks)"], ["Posted"],
             ["d" * 64], ["Show draft"]],
        ])
        self.assertEqual(out["banner"], [
            "Posting is off.",
            "Turning it on is Luis's decision: \"youtube_upload_enabled\": true in the app's data/config.json. Each "
            "post then needs its own confirmation of the exact draft sha256 shown here. This view only reads."])
        self.assertEqual(out["buttons"], ["Show draft", "Show draft"])
        self.assertEqual(out["count"], ["Publish drafts", ",", "2"])

    def test_show_draft_reads_the_one_draft_and_shows_what_a_post_would_confirm(self):
        out = self.node(r"""
const {root, calls} = await mountPublish(JSON.parse(process.env.PS_LIST), JSON.parse(process.env.PS_ONE));
click(byKey(root, 'nav:publish'));
await flush();
const before = calls.length;
click(byKey(root, 'publish:show:' + 'a'.repeat(32)));
await flush();
const card = view(root).all().find(e => e.getAttribute('data-key') === 'publish:draft');
return {after: calls.slice(before), text: card ? leaves(card) : null};
""")
        self.assertEqual(out["after"], [f"{DRAFTS}?draft_id={DRAFT_ID}"])
        text = out["text"]
        for needle in ("Landing on Fumes", SHA, "workspace/runs/run-0001/final.mp4", "00:20 Alarm",
                       "C2PA: NOT CHECKED (no signer)", "AI-generated music: ace-step-1.5",
                       "workspace/publish/run-0001/rights-ledger.json", "f" * 64,
                       "model minimax-h3: eu_ok false (risk accepted: decided 2026-10-05)",
                       "videos.list: the unit cost is not recorded", "#Apollo11 #History",
                       "Disclose: status.containsSyntheticMedia = true"):
            self.assertIn(needle, text)

    def test_upload_on_changes_only_the_banner(self):
        out = self.node(r"""
const list = {...JSON.parse(process.env.PS_LIST), upload_enabled: true};
const {root} = await mountPublish(list, JSON.parse(process.env.PS_ONE));
click(byKey(root, 'nav:publish'));
await flush();
const v = view(root);
const banner = v.all().find(e => e.classList.contains('ps-banner'));
return {banner: leaves(banner), buttons: v.all().filter(e => e.tagName === 'BUTTON').map(b => b.textContent)};
""")
        self.assertEqual(out["banner"], [
            "Posting is on (data/config.json).",
            "Each post needs its own confirmation of the exact draft sha256 shown here. This view only reads."])
        self.assertEqual(out["buttons"], ["Show draft", "Show draft"])

    def test_an_unreadable_list_is_an_error_and_an_empty_one_says_so(self):
        out = self.node(r"""
const failing = Object.assign(new Error('API 502: x'), {status: 502, body: '{"error":"studio publish-draft-list helper failed to complete"}'});
const a = await mountPublish(failing, null);
click(byKey(a.root, 'nav:publish'));
await flush();
const err = view(a.root).all().find(e => e.classList.contains('ps-error'));
const b = await mountPublish({drafts: [], upload_enabled: false}, null);
click(byKey(b.root, 'nav:publish'));
await flush();
const empty = view(b.root).all().find(e => e.classList.contains('ps-empty'));
return {error: err ? leaves(err).slice(0, 2) : null, empty: empty ? leaves(empty) : null, table: tableRows(b.root)};
""")
        self.assertEqual(out["error"], ["Backend not running", "studio publish-draft-list helper failed to complete"])
        self.assertEqual(out["empty"], ["No publish drafts yet",
                                        "A draft appears here after the engine's publish-draft writes one under "
                                        "workspace/publish/drafts."])
        self.assertIsNone(out["table"])
