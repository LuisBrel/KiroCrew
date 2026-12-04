"""Offline regressions for Ego/Laya YouTube rows and Reddit feeds."""
from __future__ import annotations

import sys
import unittest
from unittest import mock
from types import SimpleNamespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.fetchers.reddit import _parse_rss as parse_reddit, listing_url, fetch_reddit_live  # noqa: E402
from engine.brief.fetchers.youtube import (  # noqa: E402
    _is_promo, _visible_video, extract_highlights, is_channel_id, links_from_description,
)
from engine.brief.verification import has_curated_anchor, verify_item  # noqa: E402

REDDIT_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>t3_abc123</id>
    <title>A local LLM question</title>
    <link href="https://www.reddit.com/r/LocalLLaMA/comments/abc123/x/"/>
    <updated>2026-09-13T10:00:00+00:00</updated>
    <content type="html">&lt;p&gt;Body text&lt;/p&gt;</content>
    <author><name>/u/someone</name></author>
  </entry>
</feed>
"""


class YouTubeTests(unittest.TestCase):
    def test_visible_ego_row_is_partial_and_verifies_without_second_http_request(self):
        item = _visible_video(
            {"type": "video", "title": "Big AI News",
             "url": "https://www.youtube.com/watch?v=abcdefghijk",
             "description": "Sources https://example.org/paper"},
            "UC" + "A" * 22, "2026-11-29T10:00:00+00:00",
        )
        self.assertIsNotNone(item)
        self.assertTrue(has_curated_anchor(item, set()))
        result = verify_item(item, trusted_domains=set())
        self.assertTrue(result.ok)
        self.assertEqual(result.reason, "verified_ego_visible_page")
        self.assertFalse(item.raw["complete"])
        self.assertIsNone(item.raw["published_at"])

    def test_bad_targets_are_not_accepted_as_visible_video_rows(self):
        for url in ("https://evil.example/watch?v=abcdefghijk",
                    "https://www.youtube.com/watch?v=short",
                    "http://www.youtube.com/watch?v=abcdefghijk"):
            self.assertIsNone(_visible_video({"type": "video", "title": "x", "url": url},
                                             "@example_channel", "now"))

    def test_channel_id_validation_and_description_links(self):
        self.assertTrue(is_channel_id("UC2WmuBuFq6gL08QYG-JjXKw"))
        self.assertFalse(is_channel_id("@intheworldofai"))
        links = links_from_description("see https://a.com/x, and https://a.com/x; plus https://b.org")
        self.assertEqual([url for _label, url in links], ["https://a.com/x", "https://b.org"])

    def test_local_transcript_highlights_filter_promotion(self):
        transcript = (
            "Google released a new flash model that improves reasoning benchmarks substantially. "
            "Join the Discord and subscribe for more AI news every day. "
            "The team also open sourced the evaluation harness on GitHub for anyone to run."
        )
        picks = extract_highlights(transcript, limit=5)
        joined = " ".join(picks).casefold()
        self.assertNotIn("discord", joined)
        self.assertIn("flash model", joined)
        self.assertTrue(_is_promo("Take a look at the second channel and join the Discord."))


class RedditTests(unittest.TestCase):
    def test_listing_parses_and_anchors(self) -> None:
        items = parse_reddit(REDDIT_FEED.encode(), "LocalLLaMA", listing_url("LocalLLaMA"), 10)
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.title, "A local LLM question")
        self.assertEqual(item.raw["post_id"], "t3_abc123")
        self.assertTrue(has_curated_anchor(item, set()))
        self.assertTrue(verify_item(item, trusted_domains=set()).reason == "verified_provider_feed")

    def test_listing_url_is_bounded_and_validated(self) -> None:
        url = listing_url("r/LocalLLaMA", listing="bogus", window="bogus", limit=999)
        self.assertIn("/r/LocalLLaMA/top.rss", url)
        self.assertIn("t=day", url)
        self.assertIn("limit=100", url)


class RedditLiveTests(unittest.IsolatedAsyncioTestCase):
    async def test_unavailable_feed_does_not_hide_successful_feed(self):
        responses = [SimpleNamespace(status_code=404, content=b""),
                     SimpleNamespace(status_code=200, content=REDDIT_FEED.encode())]
        class Client:
            async def __aenter__(self): return self
            async def __aexit__(self, *_args): pass
            async def get(self, _url): return responses.pop(0)
        outcomes = {}
        with mock.patch("httpx.AsyncClient", return_value=Client()), \
             mock.patch("asyncio.sleep", new_callable=mock.AsyncMock):
            items = await fetch_reddit_live(["missing", "LocalLLaMA"], on_subreddit=outcomes.__setitem__)
        self.assertEqual(outcomes, {"missing": "error:http_404", "LocalLLaMA": "ok"})
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source_type, "reddit")

    async def test_rate_limit_and_invalid_feed_are_not_reported_as_empty_successes(self):
        responses = [SimpleNamespace(status_code=429, content=b""),
            SimpleNamespace(status_code=200, content=b"<html>not a feed</html>")]
        class Client:
            async def __aenter__(self): return self
            async def __aexit__(self, *_args): pass
            async def get(self, _url): return responses.pop(0)
        outcomes = {}
        with mock.patch("httpx.AsyncClient", return_value=Client()), \
             mock.patch("asyncio.sleep", new_callable=mock.AsyncMock):
            items = await fetch_reddit_live(["limited", "invalid"], on_subreddit=outcomes.__setitem__)
        self.assertEqual(items, [])
        self.assertEqual(outcomes, {"limited": "error:http_429", "invalid": "error:invalid_feed"})


if __name__ == "__main__":
    unittest.main()
