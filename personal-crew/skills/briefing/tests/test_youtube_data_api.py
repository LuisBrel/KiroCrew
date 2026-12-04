"""YouTube brief reads use only bounded Ego Lite pages through local Laya."""
from __future__ import annotations

import asyncio
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.fetchers import youtube  # noqa: E402
from engine.brief.verification import verify_item  # noqa: E402

CHANNEL_ID = "UC" + "A" * 22


class _Ego:
    def __init__(self, rows=None, *, fail=None):
        self.rows = rows or []
        self.fail = fail
        self.calls = []

    def run(self, action, args, *, apply, root):
        self.calls.append((action, args, apply, root))
        if self.fail:
            raise RuntimeError(self.fail)
        return {"verified": True, "access_status": "visible_page_partial",
                "checked_at": "2026-11-29T10:00:00+00:00", "results": self.rows}


class EgoOnlyTests(unittest.TestCase):
    def setUp(self):
        self.ego = _Ego([
            {"type": "video", "title": "Visible model release",
             "url": "https://www.youtube.com/watch?v=abcdefghijk",
             "channel": "Example", "metadata": "10K views", "description": "Paper https://example.org/paper"},
            {"type": "video", "title": "Wrong-host row", "url": "https://evil.example/watch?v=abcdefghijk"},
            {"type": "video", "title": "Malformed ID", "url": "https://www.youtube.com/watch?v=short"},
        ])
        self.root = Path("/source/personal-crew")

    def test_channel_scan_routes_through_ego_laya_and_keeps_partial_evidence(self):
        outcomes = []
        with mock.patch.object(youtube, "_youtube_ego", return_value=(self.root, self.ego)):
            rows = asyncio.run(youtube.fetch_youtube_live(
                [CHANNEL_ID, "@example_channel"], max_items=50,
                on_channel=lambda target, cid, status: outcomes.append((target, cid, status)),
            ))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].source_ref, "https://www.youtube.com/watch?v=abcdefghijk")
        self.assertEqual(rows[0].raw["via"], "ego_lite_laya_visible_page")
        self.assertIsNone(rows[0].raw["published_at"])
        self.assertFalse(rows[0].raw["complete"])
        self.assertTrue(verify_item(rows[0], trusted_domains=set()).reason == "verified_ego_visible_page")
        self.assertEqual(self.ego.calls[0], ("channel_videos", {"target": CHANNEL_ID, "limit": 25}, False, self.root))
        self.assertEqual(self.ego.calls[1][0:3], ("channel_videos", {"target": "@example_channel", "limit": 25}, False))
        self.assertEqual(outcomes[0], (CHANNEL_ID, CHANNEL_ID, "ok"))
        self.assertEqual(outcomes[1], ("@example_channel", None, "ok"))

    def test_failure_is_isolated_per_channel_and_reported(self):
        class OneFails:
            def __init__(self):
                self.calls = []

            def run(self, _action, args, **_kwargs):
                self.calls.append(args["target"])
                if args["target"] == "@bad_channel":
                    raise RuntimeError("page unavailable")
                return {"verified": True, "access_status": "visible_page_partial",
                        "checked_at": "now", "results": []}

        ego = OneFails()
        outcomes = []
        with mock.patch.object(youtube, "_youtube_ego", return_value=(self.root, ego)):
            result = asyncio.run(youtube.fetch_youtube_live(
                ["@bad_channel", CHANNEL_ID],
                on_channel=lambda target, _cid, status: outcomes.append((target, status)),
            ))
        self.assertEqual(result, [])
        self.assertEqual(ego.calls, ["@bad_channel", CHANNEL_ID])
        self.assertEqual(outcomes[0], ("@bad_channel", "error:RuntimeError"))
        self.assertEqual(outcomes[1], (CHANNEL_ID, "ok"))

    def test_unverified_receipt_cannot_contribute_rows(self):
        ego = mock.Mock()
        ego.run.return_value = {"verified": False, "access_status": "visible_page_partial", "results": self.ego.rows}
        outcomes = []
        with mock.patch.object(youtube, "_youtube_ego", return_value=(self.root, ego)):
            result = asyncio.run(youtube.fetch_youtube_live([CHANNEL_ID], on_channel=lambda *args: outcomes.append(args)))
        self.assertEqual(result, [])
        self.assertTrue(outcomes[0][2].startswith("error:"))

    def test_channel_id_resolution_and_transcripts_do_not_make_network_calls(self):
        self.assertEqual(youtube.resolve_channel_id(CHANNEL_ID), CHANNEL_ID)
        self.assertIsNone(youtube.resolve_channel_id("@example_channel"))
        self.assertFalse(youtube.transcripts_available())
        self.assertIsNone(youtube.fetch_transcript("abcdefghijk"))

    def test_fetcher_has_no_google_feed_scraper_or_downloader_route(self):
        source = Path(youtube.__file__).read_text(encoding="utf-8")
        for forbidden in ("youtube.googleapis.com", "feeds/videos.xml", "yt-dlp",
                          "import httpx", "import subprocess"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
