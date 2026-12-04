"""Offline tests for Discover mode (scripts/discover_sources.py)."""

from __future__ import annotations

import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

import discover_sources as ds  # noqa: E402

TODAY = date(2026, 10, 1)
CANDIDATES = [
    {"name": "Robot Learning Lab blog", "url": "https://robots.example.org/feed/",
     "snippet": "robot learning and manipulation research", "last_post": "2026-09-28"},
    {"name": "Robot learning forum", "url": "https://www.reddit.com/r/robotlearning/",
     "snippet": "robot learning discussion", "fetch": "page"},
    {"name": "Members-only robot learning digest", "url": "https://digest.example.com/robot-learning",
     "snippet": "robot learning", "fetch": "ego-browser"},
    {"name": "Already known", "url": "https://huggingface.co/blog/feed.xml", "snippet": "robot learning"},
    {"name": "Cooking blog", "url": "https://cook.example.net/rss", "snippet": "pasta"},
    {"name": "Plain http", "url": "http://insecure.example.org/feed"},
    "not a dict",
]


def _registry() -> dict:
    return ds.load_registry()


class ScoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rows = {r["name"]: r for r in ds.score_candidates("robot learning", CANDIDATES, _registry(), today=TODAY)}

    def test_relevant_fresh_feed_is_proposed_first(self) -> None:
        ordered = ds.score_candidates("robot learning", CANDIDATES, _registry(), today=TODAY)
        self.assertEqual(ordered[0]["name"], "Robot Learning Lab blog")
        self.assertTrue(ordered[0]["propose"])
        self.assertEqual(ordered[0]["fetch"], "rss")

    def test_feeds_beat_pages_and_login_pages(self) -> None:
        feed = self.rows["Robot Learning Lab blog"]["score"]
        self.assertGreater(feed, self.rows["Robot learning forum"]["score"])
        self.assertGreater(feed, self.rows["Members-only robot learning digest"]["score"])
        self.assertFalse(self.rows["Members-only robot learning digest"]["propose"])

    def test_known_irrelevant_and_insecure_sources_are_not_proposed(self) -> None:
        self.assertIn("already in the registry as huggingface-blog", self.rows["Already known"]["reasons"][0])
        self.assertFalse(self.rows["Cooking blog"]["propose"])
        self.assertIn("not a public https URL", self.rows["Plain http"]["reasons"][0])
        self.assertEqual(len(self.rows), 6)  # the non-dict row is ignored

    def test_table_says_nothing_is_added_without_a_yes(self) -> None:
        table = ds.render_table("robot learning", list(self.rows.values()))
        self.assertIn("Nothing is added until Luis says yes", table)

    def test_fetch_is_inferred(self) -> None:
        self.assertEqual(ds.infer_fetch({"url": "https://www.youtube.com/@x"}), "ego-browser")
        self.assertEqual(ds.infer_fetch({"url": "https://github.com/o/r"}), "atom")
        self.assertEqual(ds.infer_fetch({"url": "https://ex.org/api/v1/items"}), "api")
        self.assertEqual(ds.infer_fetch({"url": "https://ex.org/about"}), "page")


class AddGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.registry = self.tmp / "source-registry.yaml"
        shutil.copy2(SKILL / "config" / "source-registry.yaml", self.registry)
        self.candidates = self.tmp / "found.json"
        self.candidates.write_text(json.dumps([c for c in CANDIDATES if isinstance(c, dict)]), encoding="utf-8")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _add(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ds.main(["--registry", str(self.registry), "add", "--candidates", str(self.candidates),
                            "--url", "https://robots.example.org/feed/", "--category", "research", *extra])
        return code, out.getvalue(), err.getvalue()

    def test_add_without_luis_yes_is_refused_and_changes_nothing(self) -> None:
        before = self.registry.read_bytes()
        code, _out, err = self._add()
        self.assertEqual(code, 1)
        self.assertIn("no recorded yes from Luis", err)
        self.assertEqual(self.registry.read_bytes(), before)

    def test_add_with_yes_appends_a_parseable_entry_and_prints_the_config_step(self) -> None:
        code, out, _err = self._add("--approved", "yes add the robot lab feed")
        self.assertEqual(code, 0)
        data = ds.load_registry(self.registry)
        entry = data["sources"][-1]
        self.assertEqual(entry["url"], "https://robots.example.org/feed/")
        self.assertEqual(entry["status"], "enabled")
        self.assertIs(entry["verified"], False)
        self.assertEqual(entry["approved"]["words"], "yes add the robot lab feed")
        self.assertIn("feeds.rss:", out)
        self.assertNotIn(b"\r\n", self.registry.read_bytes())

    def test_duplicate_and_unknown_category_are_refused(self) -> None:
        self.assertEqual(self._add("--approved", "yes")[0], 0)
        code, _out, err = self._add("--approved", "yes again")
        self.assertEqual(code, 1)
        self.assertIn("already", err)
        out, err2 = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err2):
            code = ds.main(["--registry", str(self.registry), "add", "--candidates", str(self.candidates),
                            "--url", "https://robots.example.org/feed/", "--category", "nope", "--approved", "yes"])
        self.assertEqual(code, 1)
        self.assertIn("unknown category", err2.getvalue())


if __name__ == "__main__":
    unittest.main()
