"""Offline tests for output hygiene (no markup leaks) and the render budget."""

from __future__ import annotations

import importlib.util
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.curate import LocalCurator  # noqa: E402
from engine.brief.fetchers.rss import _parse_feed  # noqa: E402
from engine.brief.textutil import strip_html  # noqa: E402

# The briefing interpreter needs feedparser (app.json); a host without it skips
# only the RSS parse, with that reason, instead of failing the whole file.
FEEDPARSER = importlib.util.find_spec("feedparser") is not None


class StripHtmlTests(unittest.TestCase):
    def test_strips_styled_span_keeps_text_and_accents(self) -> None:
        raw = '<span style="font-weight: 400;">L\u2019oposici\u00f3 obt&#233; un 51,3% dels vots</span>'
        self.assertEqual(strip_html(raw), "L\u2019oposici\u00f3 obt\u00e9 un 51,3% dels vots")

    def test_drops_script_and_style_bodies(self) -> None:
        self.assertEqual(
            strip_html("<style>a{color:red}</style>Real text<script>x()</script>"),
            "Real text",
        )

    def test_plain_text_and_empty_pass_through(self) -> None:
        self.assertEqual(strip_html("plain headline"), "plain headline")
        self.assertEqual(strip_html(None), "")


@unittest.skipUnless(FEEDPARSER, "feedparser not installed on this host (needed by the briefing interpreter)")
class RssHygieneTests(unittest.TestCase):
    def test_feed_markup_is_stripped_from_title_and_summary(self) -> None:
        xml = (
            '<rss version="2.0"><channel><title>t</title>'
            "<item><title>Election &lt;b&gt;result&lt;/b&gt;</title>"
            "<link>https://example.com/a</link>"
            '<description>&lt;span style="font-weight:400"&gt;Vots 51,3%&lt;/span&gt;</description>'
            "</item></channel></rss>"
        )
        items = _parse_feed(xml, "label", 10)
        self.assertEqual(len(items), 1)
        self.assertNotIn("<", items[0].title)
        self.assertNotIn("<", items[0].text)
        self.assertIn("Election", items[0].title)
        self.assertIn("51,3%", items[0].text)


class BudgetTests(unittest.TestCase):
    def test_expired_curator_returns_immediately_without_network(self) -> None:
        c = LocalCurator(base_url="http://127.0.0.1:1", model="m", api_key="k", timeout=30)
        c.set_budget(1)
        time.sleep(1.05)
        self.assertTrue(c.expired())
        start = time.monotonic()
        self.assertIsNone(c._ask("s", "u", max_tokens=10))
        self.assertLess(time.monotonic() - start, 0.5)

    def test_no_budget_never_expires(self) -> None:
        c = LocalCurator(base_url="http://x", model="m", api_key="k")
        c.set_budget(None)
        self.assertFalse(c.expired())


if __name__ == "__main__":
    unittest.main()
