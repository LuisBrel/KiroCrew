"""R31 L11 (R30 A bullet): the Assets view says when used-in counts are short.

The engine reads at most 500 run folders per run root; its asset-list answer carries
``used_in_scan`` and ``complete: false`` when a root held more. The view then shows one warning
line naming the root and the counts, so a short used-in list is never read as the whole story.
A complete scan shows nothing new. Runs the real model.mjs and studio.mjs in node.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ui_assets as base  # noqa: E402

SHORT = {"complete": False, "roots": [{"root": "workspace/runs", "runs": 612, "read": 500},
                                       {"root": "workspace/runs/studio-control/runs", "runs": 3, "read": 3}]}


@unittest.skipIf(base.NODE is None, "node is needed to load the page modules")
class AssetScan(unittest.TestCase):
    node = base.Assets.node

    def test_an_incomplete_scan_becomes_one_note(self):
        out = self.node("""
const short = JSON.parse(process.env.PS_ANSWER);
short.used_in_scan = %s;
const whole = JSON.parse(process.env.PS_ANSWER);
whole.used_in_scan = {complete: true, roots: [{root: 'workspace/runs', runs: 2, read: 2}]};
return [m.normalizeAssets(short).scanNote, 'scanNote' in m.normalizeAssets(whole),
        'scanNote' in m.normalizeAssets(JSON.parse(process.env.PS_ANSWER)),
        (await m.settleAssets(Promise.resolve(short))).scanNote];
""" % __import__("json").dumps(SHORT))
        note = ("Used-in lists read the first 500 of 612 run folders in workspace/runs; "
                "older runs are not counted.")
        self.assertEqual(out, [note, False, False, note])

    def test_the_view_shows_the_note_as_a_warning(self):
        out = self.node("""
const answer = JSON.parse(process.env.PS_ANSWER);
answer.used_in_scan = %s;
const {root} = await mount(answer);
click(byKey(root, 'nav:assets'));
await flush();
const banners = view(root).all().filter(e => e.classList.contains('ps-banner')).map(b => leaves(b).join(''));
return banners;
""" % __import__("json").dumps(SHORT))
        self.assertIn("Used-in lists read the first 500 of 612 run folders in workspace/runs; older runs are not "
                      "counted.", out)
