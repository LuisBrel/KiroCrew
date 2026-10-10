"""Offline tests for per-feed categories feeding the Local/Economy panels.

The category declared on a configured feed must survive the whole path: the RSS
fetcher writes it onto the raw record, the pipeline copies it onto the published
item, and the renderer prefers it over the domain/title guess -- which is what
makes the Local panel fill at all.
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from engine.brief.fetchers.rss import fetch_rss_from_xml  # noqa: E402
from render_brief_artifact import _category, _category_feeds, _group_highlights  # noqa: E402

FEEDPARSER = importlib.util.find_spec("feedparser") is not None

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>t</title>
  <item><title>Barcelona opens a new metro line</title>
  <link>https://example.org/a</link><description>body</description></item>
</channel></rss>"""


@unittest.skipUnless(FEEDPARSER, "feedparser not installed on this host (needed by the briefing interpreter)")
class RssCategoryTests(unittest.TestCase):
    def test_category_is_carried_on_the_raw_record(self):
        items = fetch_rss_from_xml(FEED, "VilaWeb", category="local")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].raw["category"], "local")

    def test_category_defaults_to_none(self):
        items = fetch_rss_from_xml(FEED, "Ars Technica")
        self.assertIsNone(items[0].raw["category"])


class RendererCategoryTests(unittest.TestCase):
    def test_declared_category_beats_the_domain_guess(self):
        # bbci.co.uk normally maps to "world"; a declared category must win.
        row = {"url": "https://www.bbc.co.uk/news/articles/x", "title": "Rates hold",
               "category_hint": "economy"}
        self.assertEqual(_category(row), "economy")

    def test_unknown_declared_category_falls_back_to_the_guess(self):
        row = {"url": "https://arstechnica.com/x", "title": "CVE-2026-1 patch",
               "category_hint": "not-a-category"}
        self.assertEqual(_category(row), "security")

    def test_category_feeds_groups_the_configured_local_feeds(self):
        feeds = _category_feeds()
        self.assertIn("local", feeds)
        self.assertTrue(all(url.startswith("https://") for _label, url in feeds["local"]))


class TakeawaySectionTests(unittest.TestCase):
    def test_bullets_are_grouped_into_labelled_sections(self):
        rows = _group_highlights([
            "Kimi K2.8 released with a 1M token context window.",
            "The model scores 62.4% on SWE-bench, beating the previous leader.",
            "DeepMind research describes a recursive self-improvement checkpoint.",
        ])
        names = [r["name"] for r in rows]
        self.assertIn("Models & releases", names)
        self.assertIn("Benchmarks & capability", names)
        self.assertIn("Research & DeepMind", names)
        bucket = {r["name"]: r["bullets"] for r in rows}
        self.assertEqual(len(bucket["Models & releases"]), 1)

    def test_unmatched_bullets_fall_back_to_other_signals(self):
        rows = _group_highlights(["The host thanked the viewers."])
        self.assertEqual([r["name"] for r in rows], ["Other signals"])

    def test_sections_keep_the_declared_order(self):
        rows = _group_highlights([
            "A safety policy change was announced.",
            "A new version was released.",
        ])
        self.assertEqual([r["name"] for r in rows], ["Models & releases", "Safety & policy"])


if __name__ == "__main__":
    unittest.main()
