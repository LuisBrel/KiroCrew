"""Offline tests for the YouTube and Reddit brief fetchers.

No network: every payload is a recorded/fixture-shaped string, matching the
convention used by the other fetchers' fixture paths.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.fetchers.reddit import _parse_rss as parse_reddit, listing_url  # noqa: E402
from engine.brief.fetchers.youtube import (  # noqa: E402
    _extract_channel_id,
    _is_promo,
    _vtt_to_text,
    extract_highlights,
    fetch_youtube_from_xml,
    is_channel_id,
    links_from_description,
)
from engine.brief.verification import has_curated_anchor, verify_item  # noqa: E402

YT_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"
      xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">
  <title>WorldofAI</title>
  <yt:channelId>UC2WmuBuFq6gL08QYG-JjXKw</yt:channelId>
  <entry>
    <id>yt:video:VID123</id>
    <yt:videoId>VID123</yt:videoId>
    <title>Big AI News</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=VID123"/>
    <published>2026-09-13T06:15:12+00:00</published>
    <media:group>
      <media:description>Sources: https://example.com/paper and https://github.com/x/y</media:description>
    </media:group>
  </entry>
</feed>
"""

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

CHANNEL_PAGE = """
<html><head>
<link rel="canonical" href="https://www.youtube.com/channel/UC2WmuBuFq6gL08QYG-JjXKw">
</head><body>
"channelId":"UCYwLV1gDwzGbg7jXQ52bVnQ"
</body></html>
"""


class YouTubeTests(unittest.TestCase):
    def test_feed_parses_title_links_and_anchor(self) -> None:
        items = fetch_youtube_from_xml(YT_FEED.encode(), "yt", 10)
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.source_type, "youtube")
        self.assertEqual(item.title, "Big AI News")
        self.assertEqual(item.source_ref, "https://www.youtube.com/watch?v=VID123")
        self.assertEqual(len(item.links), 2)
        self.assertTrue(has_curated_anchor(item, set()))
        self.assertEqual(item.raw["channel_id"], "UC2WmuBuFq6gL08QYG-JjXKw")

    def test_provider_feed_verification_label(self) -> None:
        item = fetch_youtube_from_xml(YT_FEED.encode(), "yt", 10)[0]
        result = verify_item(item, trusted_domains=set())
        self.assertTrue(result.ok)
        self.assertEqual(result.reason, "verified_provider_feed")

    def test_channel_id_extraction_prefers_canonical_over_recommended(self) -> None:
        # the page embeds a *different* (recommended) channel first; canonical wins
        self.assertEqual(_extract_channel_id(CHANNEL_PAGE), "UC2WmuBuFq6gL08QYG-JjXKw")

    def test_is_channel_id(self) -> None:
        self.assertTrue(is_channel_id("UC2WmuBuFq6gL08QYG-JjXKw"))
        self.assertFalse(is_channel_id("@intheworldofai"))

    def test_description_links_deduped_and_trimmed(self) -> None:
        links = links_from_description("see https://a.com/x, and https://a.com/x; plus https://b.org")
        urls = [u for _l, u in links]
        self.assertEqual(urls, ["https://a.com/x", "https://b.org"])

    def test_vtt_to_text_and_highlights(self) -> None:
        vtt = "WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nHello world\n\n00:00:02.000 --> 00:00:04.000\nHello world\n"
        text = _vtt_to_text(vtt)
        self.assertEqual(text, "Hello world")
        long_a = "This is a reasonably long sentence about a new model release coming soon."
        long_b = "Another longer sentence that mentions a benchmark result for the new model."
        picks = extract_highlights(f"{long_a} {long_b}", keywords=["model"], limit=2)
        self.assertEqual(len(picks), 2)

    def test_promo_lines_are_filtered_from_takeaways(self) -> None:
        # channel housekeeping must not crowd out the signal
        self.assertTrue(_is_promo("Take a look at the second channel, join the newsletter, join the Discord."))
        self.assertTrue(_is_promo("Check out the link in the description for the free trial."))
        self.assertFalse(_is_promo("Google released a new flash model that improves reasoning benchmarks."))
        transcript = (
            "Google released a new flash model that improves reasoning benchmarks substantially. "
            "Join the Discord and subscribe for more AI news every day. "
            "The team also open sourced the evaluation harness on GitHub for anyone to run."
        )
        picks = extract_highlights(transcript, limit=5)
        joined = " ".join(picks).casefold()
        self.assertNotIn("discord", joined)
        self.assertIn("flash model", joined)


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


if __name__ == "__main__":
    unittest.main()
