"""Offline tests for the YouTube Data API read path and its Atom fallback.

YouTube's public Atom feed (``feeds/videos.xml``) began answering 404 to every
channel on 2026-10-13, so the fetcher reads the Data API through ``gapi``
first and keeps the feed as the fallback. These tests pin both routes and the
fallback between them, with no network, no CLI and no credentials.
"""

from __future__ import annotations

import asyncio
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.fetchers import youtube  # noqa: E402

CHANNEL_ID = "UC" + "A" * 22

PLAYLIST_PAYLOAD = {
    "items": [
        {
            "snippet": {
                "title": "Fresh Model Release &amp; Benchmarks",
                "description": "Notes and a paper link https://example.org/paper",
                "publishedAt": "2026-10-13T19:09:25Z",
                "videoOwnerChannelTitle": "Example Channel",
                "resourceId": {"videoId": "vid00000001"},
            },
            "contentDetails": {
                "videoId": "vid00000001",
                "videoPublishedAt": "2026-10-13T19:09:25Z",
            },
        },
        {"snippet": {}, "contentDetails": {}},  # malformed entry: skipped
    ]
}

FEED_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"
      xmlns:media="http://search.yahoo.com/mrss/">
  <title>Feed Channel</title>
  <entry>
    <title>From the feed</title>
    <link href="https://www.youtube.com/watch?v=vidFEED00001"/>
    <yt:videoId>vidFEED00001</yt:videoId>
    <published>2026-10-13T10:00:00Z</published>
    <media:group><media:description>Feed description</media:description></media:group>
  </entry>
</feed>
"""


class _Resp:
    def __init__(self, content: bytes, status: int = 200) -> None:
        self.content = content
        self.status_code = status

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _Client:
    """Stands in for httpx.AsyncClient: the feed answer is canned."""

    def __init__(self, *, status: int = 200, **_: object) -> None:
        self._status = status
        self.calls: list[str] = []

    async def __aenter__(self) -> "_Client":
        return self

    async def __aexit__(self, *_: object) -> bool:
        return False

    async def get(self, url: str, **_k: object) -> _Resp:
        self.calls.append(url)
        return _Resp(FEED_XML, status=self._status)


class DataApiTests(unittest.TestCase):
    def test_uploads_map_to_the_feed_item_shape(self) -> None:
        with mock.patch.object(youtube, "_gapi_json", lambda *a, **k: PLAYLIST_PAYLOAD):
            items = youtube.uploads_from_data_api(CHANNEL_ID, "Example Channel", max_items=5)
        self.assertEqual(len(items), 1)  # the malformed entry is skipped
        item = items[0]
        self.assertEqual(item.title, "Fresh Model Release & Benchmarks")
        self.assertEqual(item.source_ref, "https://www.youtube.com/watch?v=vid00000001")
        raw = item.raw or {}
        self.assertEqual(raw.get("video_id"), "vid00000001")
        self.assertEqual(raw.get("channel_id"), CHANNEL_ID)
        self.assertEqual(raw.get("channel_name"), "Example Channel")
        self.assertTrue(str(raw.get("published_at")).startswith("2026-10-13"))
        self.assertTrue(raw.get("feed_verified"))
        self.assertTrue(any(url == "https://example.org/paper" for _label, url in item.links))

    def test_no_gapi_returns_empty_and_never_raises(self) -> None:
        with mock.patch.object(youtube, "_gapi_exe", lambda: None):
            self.assertEqual(youtube.uploads_from_data_api(CHANNEL_ID, "x"), [])
        with mock.patch.object(youtube, "_gapi_json", mock.Mock(side_effect=RuntimeError)):
            try:
                result = youtube.uploads_from_data_api(CHANNEL_ID, "x")
            except RuntimeError:  # pragma: no cover - would be a real defect
                self.fail("uploads_from_data_api must not raise; the feed is the fallback")
            self.assertEqual(result, [])

    def test_non_channel_reference_returns_empty(self) -> None:
        self.assertEqual(youtube.uploads_from_data_api("not-an-id", "x"), [])

    def test_fetch_prefers_the_data_api(self) -> None:
        canned = [youtube.FetchedItem(
            source_type="youtube",
            source_ref="https://www.youtube.com/watch?v=vid00000001",
            title="From the API",
            raw={"channel_id": CHANNEL_ID, "video_id": "vid00000001"},
        )]
        seen: dict[str, str] = {}

        def fake(target: str, channel_id: str | None, outcome: str) -> None:
            seen[target] = outcome

        with mock.patch.object(youtube, "uploads_from_data_api", lambda *a, **k: canned), \
                mock.patch("httpx.AsyncClient", lambda **kw: _Client(**kw)):
            items = asyncio.run(youtube.fetch_youtube_live([CHANNEL_ID], on_channel=fake))
        self.assertEqual([i.title for i in items], ["From the API"])
        self.assertEqual(seen.get(CHANNEL_ID), "ok")

    def test_falls_back_to_the_feed_when_the_api_is_empty(self) -> None:
        client = _Client()
        seen: dict[str, str] = {}

        def fake(target: str, channel_id: str | None, outcome: str) -> None:
            seen[target] = outcome

        with mock.patch.object(youtube, "uploads_from_data_api", lambda *a, **k: []), \
                mock.patch("httpx.AsyncClient", lambda **kw: client):
            items = asyncio.run(youtube.fetch_youtube_live([CHANNEL_ID], on_channel=fake))
        self.assertEqual([i.title for i in items], ["From the feed"])
        self.assertTrue(any("feeds/videos.xml" in url for url in client.calls))
        self.assertEqual(seen.get(CHANNEL_ID), "ok")


class RateLimitTests(unittest.TestCase):
    """A 429 burst must stop the run, not be mistaken for "no captions"."""

    def test_429_with_retry_marks_the_host_limited(self) -> None:
        calls: list[tuple] = []

        class Done:
            returncode = 1
            stdout = ""
            stderr = ("ERROR: Unable to download video subtitles for 'en': "
                      "HTTP Error 429: Too Many Requests")

        def fake_run(*a, **k):
            calls.append(a)
            return Done()

        with mock.patch.object(shutil, "which", lambda name: "/fake/yt-dlp"), \
                mock.patch.object(youtube.subprocess, "run", fake_run), \
                mock.patch.object(youtube.time, "sleep", lambda *_: None), \
                mock.patch.object(youtube, "_RATE_LIMITED", False):
            self.assertIsNone(youtube.fetch_transcript("vidX"))
            self.assertTrue(youtube.rate_limited())
            self.assertEqual(len(calls), 2)  # one attempt + the paced retry
            self.assertIsNone(youtube.fetch_transcript("vidY"))
            self.assertEqual(len(calls), 2)  # limited: no further attempt


if __name__ == "__main__":
    unittest.main()
