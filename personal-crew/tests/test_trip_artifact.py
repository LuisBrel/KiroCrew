"""The artifact: self-contained, cited, labelled — and readable offline."""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class ArtifactTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        from render_trip_artifact import render

        self.result = render(SLUG)
        self.html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_it_writes_the_page_and_reports_counts(self) -> None:
        self.assertEqual(self.result["slug"], SLUG)
        # The reported path is relative to the app root and must never be absolute.
        self.assertFalse(Path(self.result["artifact"]).is_absolute())
        self.assertTrue((self.root / self.result["artifact"]).is_file())
        self.assertEqual(self.result["days"], 4)
        self.assertGreater(self.result["bytes"], 2000)
        self.assertTrue(self.result["blocked"])

    def test_it_carries_no_remote_asset_and_no_script(self) -> None:
        for forbidden in ("<script", "<link ", 'src="http', "@import", "url(http", "<iframe"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.html)

    def test_it_reads_without_css_support(self) -> None:
        stripped = html.unescape(re.sub(r"<[^>]+>", " ", self.html))
        for phrase in ("Tokyo", "Kyoto", "Sources & evidence", "Budget"):
            self.assertIn(phrase, stripped)

    def test_every_option_and_item_shows_its_source_and_date(self) -> None:
        self.assertIn("example.org/flight", self.html)
        self.assertIn("example.org/rail", self.html)
        self.assertIn("example.org/venue", self.html)
        self.assertIn("as of", self.html)

    def test_owner_read_is_visibly_separate_from_fetched(self) -> None:
        self.assertIn("Read by the owner in their own browser", self.html)
        self.assertIn("Read while planning", self.html)
        owner_section = self.html.split("Read by the owner in their own browser", 1)[1]
        self.assertIn("example.org/owner-looked-here", owner_section)

    def test_a_blocked_source_is_shown_as_blocked_not_as_an_empty_row(self) -> None:
        self.assertIn("blocked", self.html)
        self.assertIn("example.org/blocked", self.html)

    def test_the_unverified_label_appears_inline(self) -> None:
        self.assertIn("⚠ unverified — call first", self.html)
        self.assertGreaterEqual(self.result["unverified_items"], 1)

    def test_the_unknown_spend_line_is_printed(self) -> None:
        self.assertIn("Not knowable from here", self.html)
        self.assertIn("card FX spread", self.html)

    def test_the_route_diagram_is_inline_svg(self) -> None:
        self.assertIn("<svg", self.html)
        self.assertIn("nights only, not geography", self.html)

    def test_the_pitch_cites_evidence(self) -> None:
        self.assertIn("Why this plan", self.html)
        self.assertIn("src_0001", self.html)

    def test_the_cli_renders_the_same_page(self) -> None:
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["days"], 4)
        self.assertTrue((self.root / payload["artifact"]).is_file())
        self.assertFalse(Path(payload["artifact"]).is_absolute())


if __name__ == "__main__":
    unittest.main(verbosity=2)
