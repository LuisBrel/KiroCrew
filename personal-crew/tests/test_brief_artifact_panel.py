"""The panel's last-brief preview still reads the brief file the 0.3.0 artifact is built from.

The Overview card and the Health view show the newest data/briefs/<date>-<slot>.json
(backend/status.py). This puts the briefing skill's sample brief there, in a throwaway
app tree, and checks the panel still finds and parses it. The renderer side (the same
file through ``_latest_brief`` into the page) is in
skills/briefing/tests/test_brief_artifact_redesign.py, so this process never imports
the briefing scripts. Offline: no route, no fetch.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SAMPLE = APP / "skills" / "briefing" / "assets" / "fixtures" / "sample-brief.json"
sys.path.insert(0, str(APP))

from backend import status as S  # noqa: E402


class PanelBriefPreviewTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        briefs = self.root / "data" / "briefs"
        briefs.mkdir(parents=True)
        shutil.copyfile(SAMPLE, briefs / "2026-10-04-morning.json")
        (briefs / "2026-10-03-night.json").write_text(
            json.dumps({"brief": {}, "generated_at": "2026-10-03T22:00:00+02:00"}), encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_overview_and_health_find_and_parse_the_newest_brief(self) -> None:
        lb = S.last_brief(self.root)
        self.assertEqual((lb["slot"], lb["file"]), ("morning", "data/briefs/2026-10-04-morning.json"))
        health = S.health(self.root)
        self.assertEqual(health["last_brief"]["slot"], "morning")
        self.assertNotIn("the brief file is not valid JSON", [w["text"] for w in health["warnings"]])
        self.assertIsInstance(json.loads((self.root / lb["file"]).read_text(encoding="utf-8"))["brief"], dict)

    def test_health_shows_the_warnings_run_brief_writes_under_brief(self) -> None:
        # run_brief.py writes {"brief": {"warnings": [...]}}; the sample has one there and none at the top level
        sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.assertNotIn("warnings", sample)
        expected = [str(w) for w in sample["brief"]["warnings"]]
        self.assertTrue(expected)
        health = S.health(self.root)
        self.assertEqual([w["text"] for w in health["warnings"]], expected)
        self.assertEqual({w["file"] for w in health["warnings"]}, {"data/briefs/2026-10-04-morning.json"})

    def test_latest_brief_projection_is_structured_bounded_and_text_only(self) -> None:
        detail = S.brief_detail(self.root)
        self.assertTrue(detail["available"])
        self.assertEqual((detail["slot"], detail["date"]), ("morning", "2026-10-04"))
        self.assertEqual(detail["stats"]["stories"], 9)
        self.assertEqual(detail["stories"][0]["title"], "Kernel patch")
        self.assertEqual(detail["stories"][0]["verification"], "verified_primary_source")
        self.assertEqual(detail["verification"]["verified"], 9)
        self.assertEqual(detail["weather"][0]["city"], "Barcelona")
        self.assertEqual(detail["recommendations"], [])
        updated = next(row for row in detail["stories"] if row["title"].startswith("Eval-contamination"))
        self.assertIn("three mixes", updated["summary"])
        self.assertNotIn("<span", updated["summary"])
        self.assertEqual(len(detail["briefs"]), 2)
        self.assertEqual(detail["briefs"][0]["file"], "data/briefs/2026-10-04-morning.json")

    def test_brief_history_selection_refuses_unknown_and_oversized_files(self) -> None:
        older = S.brief_detail(self.root, "data/briefs/2026-10-03-night.json")
        self.assertEqual((older["slot"], older["stories"]), ("night", []))
        (self.root / "data/briefs/2026-10-01-night.json").write_text(
            json.dumps({"warnings": ["older warning"]}), encoding="utf-8")
        legacy = S.brief_detail(self.root, "data/briefs/2026-10-01-night.json")
        self.assertEqual(legacy["warnings"], ["older warning"])
        with self.assertRaises(S.BriefError):
            S.brief_detail(self.root, "../../app.json")
        oversized = self.root / "data/briefs/2026-10-05-morning.json"
        oversized.write_bytes(b"x" * (S.MAX_BRIEF_BYTES + 1))
        with self.assertRaises(S.BriefError):
            S.brief_detail(self.root, "data/briefs/2026-10-05-morning.json")


if __name__ == "__main__":
    unittest.main()
