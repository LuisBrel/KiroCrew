from __future__ import annotations

import json
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from backend.core import PanelError, lock_for  # noqa: E402
from backend.radar import Radar  # noqa: E402


class ChannelList:
    def __init__(self, path: Path):
        self.path = path

    def _read(self, write_seed=False):
        return ({"channels": []}, False)


def card(name="Ada Example", url="https://example.org/people/ada"):
    return {"name": name, "category": "applied_ai_peer",
            "mini_bio": "Researches applied machine learning.",
            "fit": "Works on production AI systems.",
            "starter": "Ask about evaluating deployed models.",
            "source_url": url, "profile_url": "https://www.linkedin.com/in/ada-example/",
            "source_note": "Public conference biography"}


class CapabilityMatrixAuditTests(unittest.TestCase):
    def test_matrix_statuses_match_current_live_evidence(self):
        matrix_path = APP / "skills/ai-radar/references/youtube-capabilities.json"
        rows = {row["id"]: row for row in json.loads(matrix_path.read_text(encoding="utf-8"))["capabilities"]}

        # These runs exercised only parts of each flow, so they cannot be marked
        # verified_live until the missing end-to-end behavior has evidence.
        self.assertEqual(rows["upload-alerts"]["status"], "fixture_tested")
        self.assertIn("idempotent detection", rows["upload-alerts"]["evidence"])
        self.assertIn("isolated copy", rows["upload-alerts"]["evidence"])
        self.assertIn("restored unchanged", rows["upload-alerts"]["evidence"])
        self.assertIn("production tracked channel is unverified", rows["upload-alerts"]["evidence"])
        self.assertIn("previous classifier", rows["upload-alerts"]["evidence"])
        self.assertIn("current age-and-overlap classifier", rows["upload-alerts"]["evidence"])
        self.assertEqual(rows["local-people-enrichment"]["status"], "fixture_tested")
        self.assertIn("Actual recommendations still need owner review", rows["local-people-enrichment"]["evidence"])
        self.assertIn("synthetic fixture passed through both real local models",
                      rows["local-people-enrichment"]["evidence"])

        # Account state is deliberately read through a signed-in Ego Lite page;
        # the matrix must not describe the retired Google API lane.
        for capability_id in ("subscription-list", "playlist-list"):
            with self.subTest(capability_id=capability_id):
                self.assertEqual(rows[capability_id]["status"], "verified_live")
                self.assertIn("Ego Lite", rows[capability_id]["route"])
                self.assertIn("2026-11-30", rows[capability_id]["evidence"])
                self.assertIn("completeness", rows[capability_id]["evidence"])
                self.assertNotIn("API", rows[capability_id]["route"])
        self.assertIn("visible cards", rows["subscription-list"]["result"])
        self.assertIn("completeness", rows["subscription-list"]["result"])


class RadarTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "skills/ai-radar/references").mkdir(parents=True)
        (self.root / "skills/ai-radar/references/youtube-capabilities.json").write_text(
            '{"capabilities": []}', encoding="utf-8")
        (self.root / "crons").mkdir()
        (self.root / "crons/personal-crew-radar.schedule.json").write_text(
            (APP / "crons/personal-crew-radar.schedule.json").read_text(encoding="utf-8"), encoding="utf-8")
        (self.root / "app.json").write_text('{"version":"0.20.1"}', encoding="utf-8")
        self.radar = Radar(self.root)

    def test_newly_tracked_channel_is_visible_and_mute_is_reversible(self):
        self.radar.tracking("UC" + "A" * 22, True, "Example channel")
        row = self.radar.youtube(ChannelList(self.root))["channels"][0]
        self.assertEqual(row["name"], "Example channel")
        self.assertTrue(row["tracked"])
        self.radar.mute("channel", row["radar_key"], row["name"], "Hide from Radar")
        self.assertTrue(self.radar.youtube(ChannelList(self.root))["channels"][0]["muted"])
        self.radar.unmute("channel", row["radar_key"])
        self.assertFalse(self.radar.youtube(ChannelList(self.root))["channels"][0]["muted"])

    def test_channel_scan_time_is_unknown_until_a_valid_committed_record_exists(self):
        channel = "UC" + "A" * 22
        self.radar.tracking(channel, True, "Example")
        self.assertIsNone(self.radar.youtube(ChannelList(self.root))["channels"][0]["last_videos_check"])
        state = self.root / "data/personal-crew-radar/youtube-upload-state.json"
        state.write_text(json.dumps({"channel_checked_at": {channel: "2026-11-29T09:00:00+00:00"},
                                     "tab_checked_at": {"shorts": {channel: "2026-11-29T12:00:00+00:00"}}}), encoding="utf-8")
        row = self.radar.youtube(ChannelList(self.root))["channels"][0]
        self.assertEqual(row["last_videos_check"], "2026-11-29T09:00:00+00:00")
        self.assertEqual(row["last_tab_checks"]["shorts"], "2026-11-29T12:00:00+00:00")
        self.assertIsNone(row["last_tab_checks"]["streams"])
        state.write_text('{"channel_checked_at":', encoding="utf-8")
        self.assertIsNone(self.radar.youtube(ChannelList(self.root))["channels"][0]["last_videos_check"])

    def test_people_view_reports_pending_queue_without_consuming_it(self):
        self.radar.tracking("@example", True, "Example")
        inbox = self.root / "data/personal-crew-radar/networking-inbox.json"
        inbox.write_text(json.dumps([card()]), encoding="utf-8")
        before = inbox.read_bytes()
        self.assertEqual(self.radar.people()["queued_proposals"], {"status": "pending", "count": 1})
        self.assertEqual(inbox.read_bytes(), before)
        inbox.write_text("not json", encoding="utf-8")
        self.assertEqual(self.radar.people()["queued_proposals"], {"status": "unavailable", "count": None})

    def test_radar_state_and_parent_directory_are_private_before_and_after_write(self):
        self.radar.tracking("UC" + "A" * 22, True, "Example channel")
        state_path = self.root / "data/personal-crew-radar/state.json"
        self.assertEqual(state_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(state_path.parent.stat().st_mode & 0o777, 0o700)

    def test_research_view_uses_one_state_snapshot_for_jobs_and_transcripts(self):
        original = self.radar._read
        calls = []

        def counted_read():
            calls.append(True)
            return original()

        self.radar._read = counted_read
        result = self.radar.research()
        self.assertEqual(len(calls), 1)
        self.assertIn("jobs", result)
        self.assertIn("transcripts", result)

    def test_grouping_a_tracked_handle_keeps_its_tracking_state_on_the_channel_id(self):
        channel_id, handle = "UC" + "A" * 22, "@examplechannel"
        aliases = self.root / "data/briefing/youtube-channels.json"
        aliases.parent.mkdir(parents=True)
        aliases.write_text(json.dumps({"channels": [{"handle": handle, "channel_id": channel_id}]}),
                           encoding="utf-8")
        self.radar.tracking(handle, True, "Example channel")
        self.radar.group(channel_id, "Applied AI")
        row = self.radar.youtube(ChannelList(self.root))["channels"][0]
        self.assertEqual(row["radar_key"], channel_id)
        self.assertTrue(row["tracked"])
        self.assertEqual(row["group"], "Applied AI")

    def test_people_are_sorted_by_utc_time_across_daylight_saving_offsets(self):
        first = card("Earlier UTC", "https://example.org/earlier")
        second = card("Later UTC", "https://example.org/later")
        self.radar.import_people([first, second])

        def set_times(doc):
            rows = {row["name"]: row for row in doc["people"]["candidates"]}
            # Lexically 03:30 looks newer, but it is 01:30 UTC; 02:45 +01 is
            # 01:45 UTC and therefore must sort first.
            rows["Earlier UTC"]["discovered_at"] = "2026-03-29T03:30:00+02:00"
            rows["Later UTC"]["discovered_at"] = "2026-03-29T02:45:00+01:00"

        self.radar._mutate(set_times)
        self.assertEqual([row["name"] for row in self.radar.people()["candidates"]],
                         ["Later UTC", "Earlier UTC"])

    def test_historical_report_reads_reject_symlinks_fifos_and_oversize_files(self):
        base = self.root / "data/ai-radar"
        base.mkdir(parents=True)
        outside = self.root / "outside.html"
        outside.write_text("<h1>outside</h1>", encoding="utf-8")
        (base / "linked.html").symlink_to(outside)
        os.mkfifo(base / "pipe.html")
        (base / "large.html").write_bytes(b"x" * 5_000_001)
        for name in ("linked.html", "pipe.html", "large.html"):
            with self.subTest(name=name), self.assertRaises(PanelError):
                self.radar.report(name)

    def test_research_index_only_lists_reports_the_reader_can_open(self):
        base = self.root / "data/ai-radar"
        base.mkdir(parents=True)
        (base / "readable-report.html").write_text("<h1>Readable</h1>", encoding="utf-8")
        (base / "newer-report.html").write_text("<h1>Newer</h1>", encoding="utf-8")
        (base / "report with spaces.html").write_text("<h1>Hidden by strict file policy</h1>", encoding="utf-8")
        os.utime(base / "readable-report.html", ns=(1_000_000_000, 1_000_000_000))
        os.utime(base / "newer-report.html", ns=(2_000_000_000, 2_000_000_000))
        listed = [row["file"] for row in self.radar.research()["reports"]]
        self.assertEqual(listed, ["newer-report.html", "readable-report.html"])
        self.assertEqual(self.radar.report("readable-report.html")["content"], "<h1>Readable</h1>")
        with self.assertRaises(PanelError):
            self.radar.report("report with spaces.html")

    def test_filter_upsert_is_stable_and_only_accepts_visible_search_fields(self):
        first = self.radar.save_filter("AI videos", {"query": "applied AI", "type": "video"})
        second = self.radar.save_filter("AI videos", {"query": "AI systems", "type": "video"})
        stored = self.radar._read()["youtube"]["filters"]
        self.assertEqual(len(stored), 1)
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(stored[0]["filters"], {"query": "AI systems", "type": "video"})
        for spec in (
            {"duration": "forever"},
            {"type": "video", "channel": "@handle"},
            {"published_after": "2026-11-02", "published_before": "2026-11-01"},
            {"query": "AI", "type": "video", "duration": "long"},
            {"query": "AI", "type": "video", "captions": "closedCaption"},
            {"query": "AI", "type": "video", "live": "live"},
            {"query": "AI", "type": "video", "order": "newest-ish"},
            {"query": "", "type": "channel"},
        ):
            with self.subTest(spec=spec), self.assertRaises(PanelError):
                self.radar.save_filter("Unsupported", spec)

    def test_saved_filter_and_discovery_can_be_removed_locally(self):
        saved = self.radar.save_filter("Remove me", {"query": "local AI", "type": "channel"})
        self.assertTrue(self.radar.delete_filter(saved["id"])["deleted"])
        channel_id = "UC" + "D" * 22
        self.radar.record_channel_discoveries([{"id": channel_id, "title": "Remove me",
            "url": f"https://www.youtube.com/channel/{channel_id}"}], "fixture")
        self.assertTrue(self.radar.dismiss_discovery(channel_id)["dismissed"])
        self.assertEqual(self.radar.youtube(ChannelList(self.root))["discoveries"], [])

    def test_public_candidate_ids_deduplicate_and_decisions_persist(self):
        candidate = card()
        candidate["topic"] = "research paper"
        first = self.radar.import_people([candidate])
        duplicate = self.radar.import_people([card()])
        self.assertEqual(len(first["added"]), 1)
        self.assertEqual(duplicate["added"], [])
        self.assertEqual(duplicate["duplicates"], first["added"])
        cid = first["added"][0]
        self.radar.person_decision(cid, "saved")
        self.assertEqual(self.radar.people()["candidates"], [])
        saved = self.radar.people()["saved"][0]
        self.assertEqual(saved["decision"], "saved")
        self.assertEqual(saved["profile_status"], "provided_unverified")
        self.assertEqual(saved["id"], cid)
        self.assertEqual(saved["topic"], "research paper")

    def test_public_github_identity_link_is_normalized_and_exposed_for_review(self):
        candidate = {**card(), "public_identity_url": "https://github.com/ada-example/"}
        imported = self.radar.import_people([candidate])
        person = self.radar.people()["candidates"][0]
        self.assertEqual(person["public_identity_url"], "https://github.com/ada-example")
        self.assertEqual(person["public_identity_status"], "provided_unverified")
        with self.assertRaises(PanelError):
            self.radar.import_people([{**card("Unsafe", "https://example.org/unsafe"),
                "public_identity_url": "https://github.com/ada-example?next=https://evil.example"}])

    def test_github_owner_handle_and_named_profile_deduplicate_without_merging_other_authors(self):
        note = "GitHub public repository search · repository owner and description"
        old = {**card("alice", "https://github.com/alice/project"), "source_note": note}
        named = {**card("Alice Example", "https://github.com/alice/another"),
                 "source_note": note, "public_identity_url": "https://github.com/alice"}
        other = {**card("Bob Example", "https://github.com/alice/project"), "source_note": note}
        self.radar.import_people([old])
        self.assertTrue(self.radar._person_dedup_keys(named) & self.radar.networking_context()["existing_keys"])
        self.assertFalse(self.radar._person_dedup_keys(other) & self.radar.networking_context()["existing_keys"])
        result = self.radar.import_people([named, other])
        self.assertEqual(result["duplicates"], [self.radar.candidate_id(named["name"], named["source_url"])])
        self.assertEqual(len(result["added"]), 1)

    def test_legacy_duplicate_cards_are_flagged_without_changing_decisions(self):
        note = "GitHub public repository search · repository owner and description"
        old = {**card("alice", "https://github.com/alice/project"), "source_note": note}
        saved_id = self.radar.import_people([old])["added"][0]
        self.radar.person_decision(saved_id, "saved")
        def add_legacy(doc):
            original = doc["people"]["candidates"][0]
            doc["people"]["candidates"].append({**original, "id": "a" * 24, "name": "Alice Example",
                "public_identity_url": "https://github.com/alice", "decision": "new"})
        self.radar._mutate(add_legacy)
        before = self.radar._read()
        data = self.radar.people()
        self.assertEqual(data["candidates"][0]["possible_duplicates"][0]["id"], saved_id)
        self.assertEqual(data["candidates"][0]["possible_duplicates"][0]["decision"], "saved")
        self.assertEqual(data["saved"][0]["possible_duplicate_count"], 1)
        self.assertEqual(self.radar._read(), before)

    def test_legacy_candidate_id_deduplicates_using_current_source_and_name(self):
        candidate = card("Researcher", "https://arxiv.org/abs/2611.28318v2")
        self.radar.import_people([candidate])
        self.radar._mutate(lambda doc: doc["people"]["candidates"][0].update(id="legacy-id"))
        result = self.radar.import_people([{**candidate, "source_url": "https://arxiv.org/abs/2611.28318v1"}])
        self.assertEqual(len(result["duplicates"]), 1)
        self.assertEqual(result["added"], [])

    def test_feedback_action_must_match_its_exact_target_kind(self):
        with self.assertRaises(PanelError):
            self.radar.review_feedback("video", "abcdefghijk", "dont_recommend_channel", True)
        with self.assertRaises(PanelError):
            self.radar.review_feedback("channel", "UC" + "A" * 22, "not_interested", True)
        self.assertEqual(self.radar.review_feedback("video", "abcdefghijk", "not_interested", True)["status"], "proposed")

    def test_candidate_import_refuses_untrusted_or_oversized_input(self):
        with self.assertRaises(PanelError):
            self.radar.import_people([card(url="http://example.org/no-https")])
        with self.assertRaises(PanelError):
            self.radar.import_people([card(url="https://127.0.0.1/person")])
        with self.assertRaises(PanelError):
            self.radar.import_people([card()] * 7)
        with self.assertRaises(PanelError):
            self.radar.import_people([{**card(), "topic": "invented label"}])

    def test_state_symlink_is_never_followed(self):
        data = self.root / "data/personal-crew-radar"
        data.mkdir(parents=True)
        other = self.root / "elsewhere.json"
        other.write_text(json.dumps({"schema": 1, "youtube": {}, "people": {}}), encoding="utf-8")
        (data / "state.json").symlink_to(other)
        with self.assertRaises(PanelError) as caught:
            self.radar.people()
        self.assertEqual(caught.exception.code, "unsafe_state")

    def test_state_fifo_is_rejected_without_blocking(self):
        state = self.root / "data/personal-crew-radar/state.json"
        state.parent.mkdir(parents=True)
        os.mkfifo(state)
        with self.assertRaises(PanelError) as caught:
            self.radar.people()
        self.assertEqual(caught.exception.code, "state_invalid")

    def test_transcript_import_is_authorized_bounded_idempotent_and_searchable(self):
        payload = {"video_id": "abcdefghijk", "title": "A talk", "language": "en",
                   "provenance": "user_supplied", "summary": "A sourced summary.",
                   "segments": [{"start_ms": 65000, "text": "Model evaluation"},
                                {"start_ms": 10000, "text": "Introduction"}]}
        first = self.radar.import_transcript(payload)
        second = self.radar.import_transcript(payload)
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(self.radar._read()["transcripts"]), 1)
        hits = self.radar.transcript_search("abcdefghijk", "evaluation")
        self.assertEqual(hits["matches"][0]["time"], "00:01:05")
        self.assertEqual(self.radar.transcript_index()[0]["segment_count"], 2)
        self.assertEqual(self.radar.transcript_index()[0]["source_coverage"], "unknown")
        with self.assertRaises(PanelError):
            self.radar.import_transcript({**payload, "provenance": "youtube_api_download"})

    def test_transcript_import_keeps_word_boundaries_across_line_breaks(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "user_supplied",
                   "segments": [{"start_ms": 0, "text": "First line.\r\nSecond line\tcontinues.\nThird line."}]}
        self.radar.import_transcript(payload)
        row = self.radar.transcript("abcdefghijk", "en")
        self.assertEqual(row["segments"][0]["text"], "First line. Second line continues. Third line.")
        self.assertTrue(self.radar.import_transcript(payload)["unchanged"])

    def test_visible_transcript_is_saved_as_partial_review_only_with_unknown_language(self):
        payload = {"video_id": "abcdefghijk", "language": "und", "provenance": "youtube_visible_review",
                   "source_coverage": "partial", "segments": [{"start_ms": 1500, "text": "A visible excerpt"}]}
        saved = self.radar.import_transcript(payload)
        row = self.radar.transcript("abcdefghijk", "und")
        self.assertEqual(row["provenance"], "youtube_visible_review")
        self.assertEqual(row["source_coverage"], "partial")
        self.assertEqual(self.radar.transcript_search("abcdefghijk", "visible", "und")["matches"][0]["start_ms"], 1500)
        self.assertTrue(self.radar.import_transcript(payload)["unchanged"])
        self.assertTrue(saved["id"])
        with self.assertRaises(PanelError):
            self.radar.import_transcript({**payload, "source_coverage": "unknown"})

    def test_transcript_coverage_is_preserved_and_legacy_defaults_to_unknown(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                   "segments": [{"start_ms": 0, "text": "A visible excerpt."}]}
        self.radar.import_transcript(payload)
        self.radar._mutate(lambda doc: doc["transcripts"][0].pop("source_coverage"))
        self.assertTrue(self.radar.import_transcript(payload)["unchanged"])
        self.assertEqual(self.radar.transcript_search("abcdefghijk", "excerpt", "en")["source_coverage"], "unknown")
        with self.assertRaises(PanelError):
            self.radar.import_transcript({**payload, "source_coverage": "complete"})
        self.radar.import_transcript({**payload, "source_coverage": "partial", "replace": True})
        self.assertEqual(self.radar.transcript_index()[0]["source_coverage"], "partial")
        self.assertEqual(self.radar.transcript_search("abcdefghijk", "excerpt", "en")["source_coverage"], "partial")

    def test_transcript_library_keeps_segments_out_of_main_state(self):
        segments = [{"start_ms": i * 1000, "text": "x" * 4000} for i in range(20)]
        for number in range(25):
            self.radar.import_transcript({"video_id": f"v{number:010d}", "language": "en",
                                          "provenance": "authorized", "segments": segments})
        state = self.root / "data/personal-crew-radar/state.json"
        storage = state.parent / "transcripts"
        self.assertLess(state.stat().st_size, 100_000)
        self.assertEqual(len(list(storage.glob("*.json"))), 25)
        self.assertGreater(sum(path.stat().st_size for path in storage.glob("*.json")), 2_000_000)
        reopened = Radar(self.root)
        self.assertEqual(reopened.transcript("v0000000000", "en")["segments"], segments)
        self.assertEqual(len(reopened.transcript_search("v0000000000", "x" * 100, "en")["matches"]), 20)
        self.assertEqual(self.radar.transcript_index()[0]["segment_count"], 20)
        self.assertTrue(self.radar.tracking("@example", True, "Example")["tracked"])

    def test_transcript_files_are_private_verified_and_removed_on_replace_or_delete(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                   "segments": [{"start_ms": 0, "text": "Original"}]}
        ident = self.radar.import_transcript(payload)["id"]
        row = self.radar._read()["transcripts"][0]
        folder = self.root / "data/personal-crew-radar/transcripts"
        original = folder / row["segments_ref"]
        self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
        self.assertEqual(original.stat().st_mode & 0o777, 0o600)
        self.radar.import_transcript({**payload, "segments": [{"start_ms": 0, "text": "Replacement"}], "replace": True})
        replacement = folder / self.radar._read()["transcripts"][0]["segments_ref"]
        self.assertFalse(original.exists())
        self.assertTrue(replacement.is_file())
        self.assertTrue(self.radar.delete_transcript(ident)["deleted"])
        self.assertFalse(replacement.exists())

    def test_transcript_corruption_and_interrupted_replace_fail_without_losing_original(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                   "segments": [{"start_ms": 0, "text": "Original"}]}
        ident = self.radar.import_transcript(payload)["id"]
        folder = self.root / "data/personal-crew-radar/transcripts"
        original = folder / self.radar._read()["transcripts"][0]["segments_ref"]
        with mock.patch.object(self.radar, "_write", side_effect=OSError("simulated interruption")):
            with self.assertRaises(OSError):
                self.radar.import_transcript({**payload, "segments": [{"start_ms": 0, "text": "New"}], "replace": True})
        self.assertEqual(self.radar.transcript("abcdefghijk", "en")["segments"], payload["segments"])
        self.assertEqual(len(list(folder.glob(ident + "-*.json"))), 2)
        self.radar.delete_transcript(ident)
        self.assertEqual(list(folder.glob(ident + "-*.json")), [])
        self.radar.import_transcript(payload)
        original.write_text("tampered", encoding="utf-8")
        with self.assertRaises(PanelError) as error:
            self.radar.transcript("abcdefghijk", "en")
        self.assertEqual(error.exception.code, "transcript_storage_unavailable")

    def test_transcript_cleanup_keeps_old_file_when_state_directory_cannot_sync(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                   "segments": [{"start_ms": 0, "text": "Original"}]}
        ident = self.radar.import_transcript(payload)["id"]
        folder = self.root / "data/personal-crew-radar/transcripts"
        old = folder / self.radar._read()["transcripts"][0]["segments_ref"]
        with mock.patch.object(self.radar, "_sync_directory", return_value=False):
            result = self.radar.import_transcript({**payload, "segments": [{"start_ms": 0, "text": "New"}], "replace": True})
        self.assertEqual(result["storage_cleanup"], "pending")
        self.assertTrue(old.exists())
        self.assertEqual(self.radar.transcript("abcdefghijk", "en")["segments"][0]["text"], "New")
        self.assertTrue(self.radar.delete_transcript(ident)["deleted"])
        self.assertEqual(list(folder.glob(ident + "-*.json")), [])

    def test_deleted_transcript_cleanup_is_durable_retryable_and_blocks_reimport(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                   "segments": [{"start_ms": 0, "text": "Private text"}]}
        ident = self.radar.import_transcript(payload)["id"]
        folder = self.root / "data/personal-crew-radar/transcripts"
        with mock.patch.object(self.radar, "_remove_transcript_files", return_value=False):
            result = self.radar.delete_transcript(ident)
        self.assertEqual(result["storage_cleanup"], "pending")
        reopened = Radar(self.root)
        self.assertEqual(reopened.research()["transcript_cleanup_pending"], [ident])
        with self.assertRaises(PanelError) as error:
            reopened.import_transcript(payload)
        self.assertEqual(error.exception.code, "transcript_cleanup_pending")
        self.assertTrue(reopened.delete_transcript(ident)["deleted"])
        self.assertEqual(reopened.research()["transcript_cleanup_pending"], [])
        self.assertEqual(list(folder.glob(ident + "-*.json")), [])
        self.assertEqual(reopened.import_transcript(payload)["id"], ident)

    def test_legacy_inline_transcript_remains_readable(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                   "segments": [{"start_ms": 1000, "text": "Legacy segment"}]}
        self.radar.import_transcript(payload)
        def make_legacy(doc):
            row = doc["transcripts"][0]
            row["segments"] = payload["segments"]
            row.pop("segments_ref")
            row.pop("segment_count")
        self.radar._mutate(make_legacy)
        self.assertEqual(self.radar.transcript_search("abcdefghijk", "legacy", "en")["matches"][0]["start_ms"], 1000)
        self.assertTrue(self.radar.import_transcript(payload)["unchanged"])
        self.assertNotIn("segments", self.radar._read()["transcripts"][0])
        self.assertEqual(self.radar.transcript("abcdefghijk", "en")["segments"], payload["segments"])

    def test_transcript_storage_refuses_symlinked_directory(self):
        data = self.root / "data/personal-crew-radar"
        data.mkdir(parents=True)
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        (data / "transcripts").symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(PanelError):
            self.radar.import_transcript({"video_id": "abcdefghijk", "language": "en", "provenance": "authorized",
                                          "segments": [{"start_ms": 0, "text": "Private"}]})
        self.assertEqual(list(elsewhere.iterdir()), [])
        self.assertEqual(self.radar._read()["transcripts"], [])

    def test_transcript_replacement_requires_explicit_confirmation(self):
        payload = {"video_id": "abcdefghijk", "language": "en", "provenance": "user_supplied",
                   "summary": "Original notes", "segments": [{"start_ms": 0, "text": "Original"}]}
        first = self.radar.import_transcript(payload)
        duplicate = self.radar.import_transcript({**payload, "language": "EN"})
        self.assertTrue(duplicate["unchanged"])
        self.assertEqual(duplicate["imported_at"], first["imported_at"])
        with self.assertRaises(PanelError) as error:
            self.radar.import_transcript({**payload, "summary": "New notes"})
        self.assertEqual(error.exception.code, "transcript_exists")
        self.assertEqual(self.radar.transcript("abcdefghijk", "en")["summary"], "Original notes")
        self.radar.import_transcript({**payload, "summary": "New notes", "replace": True})
        self.assertEqual(self.radar.transcript("abcdefghijk", "en")["summary"], "New notes")
        with self.assertRaises(PanelError):
            self.radar.import_transcript({**payload, "replace": "yes"})

    def test_transcript_languages_are_independently_retrievable_and_deletable(self):
        base = {"video_id": "abcdefghijk", "title": "A talk", "provenance": "authorized",
                "summary": "Saved notes.", "segments": [{"start_ms": 0, "text": "hello"}]}
        english = self.radar.import_transcript({**base, "language": "en"})
        spanish = self.radar.import_transcript({**base, "language": "es", "segments": [{"start_ms": 0, "text": "hola"}]})
        self.assertNotEqual(english["id"], spanish["id"])
        self.assertEqual(self.radar.transcript("abcdefghijk", "es")["language"], "es")
        self.assertEqual(self.radar.transcript_search("abcdefghijk", "hola", "es")["matches"][0]["text"], "hola")
        self.assertTrue(self.radar.delete_transcript(spanish["id"])["deleted"])
        with self.assertRaises(PanelError):
            self.radar.transcript("abcdefghijk", "es")

    def test_handoff_review_preserves_description_and_reopens_resolved_action(self):
        from backend import youtube_ego
        description = "A detailed description. " * 30 + "\nSecond line"
        proposal = youtube_ego._validate("playlist_update", {"playlist_id": "PL1234", "description": description}, True)
        self.assertEqual(proposal["description"], description)
        url = "https://www.youtube.com/playlist?list=PL1234"
        first = self.radar.record_youtube_action("playlist_update", url, proposal)
        self.assertEqual(first["proposed"]["description"], description)
        self.assertEqual(self.radar.record_youtube_action("playlist_update", url, proposal)["id"], first["id"])
        self.radar.review_youtube_action(first["id"], "owner_reported")
        second = self.radar.record_youtube_action("playlist_update", url, proposal)
        self.assertNotEqual(second["id"], first["id"])
        self.assertEqual(second["status"], "pending")
        history = self.radar._read()["youtube"]["account_actions"]
        self.assertEqual([row["status"] for row in history], ["owner_reported", "pending"])

    def test_playlist_move_review_persists_order_and_partial_changes(self):
        proposal = {"source_playlist_id": "PL1234", "destination_playlist_id": "PL5678", "video_id": "abcdefghijk"}
        item = self.radar.record_youtube_action("playlist_move", "https://www.youtube.com/playlist?list=PL1234", proposal)
        ident = item["id"]
        with self.assertRaises(PanelError):
            self.radar.review_youtube_action(ident, "owner_reported")
        with self.assertRaises(PanelError):
            self.radar.review_youtube_action(ident, "destination_reported")
        self.radar.review_youtube_action(ident, "copy_reported")
        self.radar.review_youtube_action(ident, "copy_reported")
        with self.assertRaises(PanelError):
            self.radar.review_youtube_action(ident, "owner_reported")
        self.radar.review_youtube_action(ident, "skipped")
        saved = self.radar._read()["youtube"]["account_actions"][0]
        self.assertEqual((saved["status"], saved["move_stage"], saved["proposed"]), ("skipped", "copy_reported", proposal))
        item = self.radar.record_youtube_action("playlist_move", "https://www.youtube.com/playlist?list=PL1234", proposal)
        for step in ("copy_reported", "destination_reported", "owner_reported"):
            result = self.radar.review_youtube_action(item["id"], step)
        self.assertEqual((result["status"], result["move_stage"]), ("owner_reported", "source_removal_reported"))

    def test_upload_alerts_deduplicate_and_mute_is_reversible_in_radar(self):
        video = "abcdefghijk"
        alert = {"video_id": video, "channel_id": "UC" + "A" * 22, "title": "New talk",
                 "published_at": "2026-11-29T09:00:00Z", "highlights": ["local inference"]}
        first = self.radar.record_upload_alerts([alert])
        second = self.radar.record_upload_alerts([alert])
        self.assertEqual(first["added"], 1)
        self.assertEqual(second["added"], 0)
        self.assertEqual(first["alertable_ids"], [video])
        self.assertEqual(second["alertable_ids"], [video])
        self.assertEqual([row["video_id"] for row in self.radar.pending_upload_alerts()], [video])
        self.radar.mark_upload_alerts_notified([video])
        self.assertEqual(self.radar.pending_upload_alerts(), [])
        self.assertEqual(self.radar.record_upload_alerts([alert])["alertable_ids"], [])
        self.radar.review_upload_alert(video, "muted")
        data = self.radar.youtube(ChannelList(self.root))
        self.assertEqual(data["upload_alerts"][0]["status"], "muted")
        self.assertTrue(self.radar._is_muted(self.radar._read()["youtube"], "video", video))
        self.radar.review_upload_alert(video, "new")
        self.assertFalse(self.radar._is_muted(self.radar._read()["youtube"], "video", video))

    def test_interrupted_notification_is_not_retried_without_owner_review(self):
        video = "abcdefghijk"
        alert = {"video_id": video, "channel_id": "UC" + "A" * 22, "title": "New talk"}
        self.radar.record_upload_alerts([alert])
        reserved = self.radar.reserve_upload_notifications([video])
        self.assertEqual([row["video_id"] for row in reserved["items"]], [video])
        self.assertEqual(self.radar.pending_upload_alerts(), [])
        self.radar.record_upload_alerts([alert])  # A later scan must preserve uncertainty.
        self.assertEqual(self.radar.youtube(ChannelList(self.root))["upload_alerts"][0]["notification_status"], "uncertain")
        self.assertEqual(self.radar.reserve_upload_notifications([video])["items"], [])
        self.assertEqual(self.radar.review_upload_alert(video, "notification_retry")["notification_status"], "pending")
        retry = self.radar.reserve_upload_notifications([video])
        self.assertNotEqual(reserved["attempt"], retry["attempt"])
        self.assertEqual(self.radar.mark_upload_alerts_notified([video], attempt=reserved["attempt"])["notified"], [])
        self.assertEqual(self.radar.mark_upload_alerts_notified([video], attempt=retry["attempt"])["notified"], [video])
        with self.assertRaises(PanelError):
            self.radar.review_upload_alert(video, "notification_retry")

    def test_uncertain_upload_requires_owner_to_queue_notification(self):
        video = 'abcdefghijk'
        self.radar.record_upload_alerts([{'video_id': video, 'title': 'Uncertain',
            'observed_age': '1 hour ago'}], initial_status='candidate')
        self.assertEqual(self.radar.pending_upload_alerts(), [])
        row = self.radar.youtube(ChannelList(self.root))['upload_alerts'][0]
        self.assertEqual((row['status'], row['notification_status'], row['observed_age']),
                         ('candidate', 'suppressed', '1 hour ago'))
        self.radar.review_upload_alert(video, 'new')
        self.assertEqual([x['video_id'] for x in self.radar.pending_upload_alerts()], [video])

    def test_scanner_cannot_promote_an_owner_reviewed_candidate(self):
        item = {'video_id': 'abcdefghijk', 'title': 'Uncertain', 'reference_checked_at': '2026-12-01T10:00:00+00:00',
                'before_anchor': True, 'comparison_tab': 'videos'}
        self.radar.record_upload_alerts([item], initial_status='candidate')
        self.radar.review_upload_alert(item['video_id'], 'reviewed')
        self.radar.record_upload_alerts([{**item, 'promote_candidate': True}], initial_status='new')
        self.assertEqual(self.radar.pending_upload_alerts(), [])
        self.assertEqual(self.radar.youtube(ChannelList(self.root))['upload_alerts'][0]['status'], 'reviewed')

    def test_reservation_rechecks_channel_mute_and_owner_can_confirm_delivery(self):
        channel = "UC" + "A" * 22
        self.radar.record_upload_alerts([{"video_id": "abcdefghijk", "channel_id": channel, "title": "One"},
                                         {"video_id": "lmnopqrstuv", "title": "Two"}])
        self.radar.mute("channel", channel, "Muted channel")
        reserved = self.radar.reserve_upload_notifications(["abcdefghijk", "lmnopqrstuv"])
        self.assertEqual([row["video_id"] for row in reserved["items"]], ["lmnopqrstuv"])
        self.assertEqual(self.radar.review_upload_alert("lmnopqrstuv", "notification_confirmed")["notification_status"], "sent")
        self.assertEqual(self.radar.pending_upload_alerts(), [])

    def test_upload_alerts_sort_mixed_timezone_offsets_by_instant(self):
        older = {"video_id": "abcdefghijk", "published_at": "2026-11-29T10:00:00+02:00"}
        newer = {"video_id": "lmnopqrstuv", "published_at": "2026-11-29T08:30:00Z"}
        self.radar.record_upload_alerts([older, newer], initial_status="reviewed")
        self.assertEqual([row["video_id"] for row in self.radar.youtube(ChannelList(self.root))["upload_alerts"]],
                         ["lmnopqrstuv", "abcdefghijk"])

    def test_pending_upload_alerts_are_suppressed_when_channel_is_muted(self):
        channel_id, video_id = "UC" + "M" * 22, "klmnopqrst_"
        self.radar.record_upload_alerts([{"video_id": video_id, "channel_id": channel_id, "title": "New"}])
        self.radar.mute("channel", channel_id, "Muted channel", "Do not notify")
        self.assertEqual(self.radar.pending_upload_alerts(), [])
        row = self.radar.youtube(ChannelList(self.root))["upload_alerts"][0]
        self.assertEqual(row["status"], "muted")
        self.assertEqual(row["notification_status"], "suppressed")

    def test_upload_from_muted_channel_is_saved_but_not_alertable(self):
        channel_id = "UC" + "M" * 22
        video = "klmnopqrst_"
        self.radar.mute("channel", channel_id, "Muted channel", "Do not surface uploads")
        result = self.radar.record_upload_alerts([{"video_id": video, "channel_id": channel_id,
            "title": "Muted upload"}])
        self.assertEqual(result["added"], 1)
        self.assertEqual(result["alertable_ids"], [])
        row = self.radar.youtube(ChannelList(self.root))["upload_alerts"][0]
        self.assertEqual(row["status"], "muted")

    def test_schedule_definitions_are_staged_and_last_success_is_recorded(self):
        jobs = self.radar.jobs()
        self.assertEqual({j["id"] for j in jobs}, {"research", "youtube_uploads", "channel_discovery", "networking"})
        self.assertTrue(all(j.get("entrypoint", "").startswith("crons/personal_crew_radar.py:") for j in jobs))
        self.assertTrue(all(j["timezone"] == "Europe/Madrid" for j in jobs))
        self.assertTrue(all(not j["enabled"] and j["manual_review_required"] for j in jobs))
        self.radar.record_job_run("research", "success", "Manual run reviewed")
        research = next(j for j in self.radar.jobs() if j["id"] == "research")
        self.assertIsNotNone(research["last_successful_run"])

    def test_manual_run_artifact_must_match_and_approve_before_review_passes(self):
        rel = "data/personal-crew-radar/runs/research-run.json"
        path = self.root / rel
        path.parent.mkdir(parents=True)
        artifact = {"schema_version": 1, "lane": "research", "run_id": "run-123", "status": "success",
                    "result": {"note": "Fixture research complete"}}
        artifact["app_version"] = self.radar.app_version()
        artifact["review_fingerprint"] = self.radar.review_fingerprint("research")
        raw = (json.dumps(artifact, sort_keys=True) + "\n").encode()
        path.write_bytes(raw)
        self.radar.record_job_run("research", "success", "Fixture research complete", run_id="run-123",
            review_artifact=rel, review_sha256=hashlib.sha256(raw).hexdigest(),
            review_fingerprint=artifact["review_fingerprint"], review_app_version=artifact["app_version"],
            manual_review=True)
        self.assertEqual(next(job for job in self.radar.jobs() if job["id"] == "research")["status"], "awaiting_manual_review")
        self.assertEqual(self.radar.job_artifact("research", "run-123")["result"]["note"], "Fixture research complete")
        approved = self.radar.approve_lane("research", "run-123", "Reviewed fixture")
        self.assertTrue(approved["manual_review_approved"])
        job = next(job for job in self.radar.jobs() if job["id"] == "research")
        self.assertEqual(job["status"], "approved_ready")
        self.assertFalse(job["enabled"])

    def _write_successful_review_artifact(self, lane="research", run_id="run-race"):
        rel = f"data/personal-crew-radar/runs/{lane}-{run_id}.json"
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        artifact = {"schema_version": 1, "lane": lane, "run_id": run_id, "status": "success",
                    "app_version": self.radar.app_version(),
                    "review_fingerprint": self.radar.review_fingerprint(lane)}
        raw = (json.dumps(artifact, sort_keys=True) + "\n").encode()
        path.write_bytes(raw)
        self.radar.record_job_run(lane, "success", "Fixture complete", run_id=run_id,
            review_artifact=rel, review_sha256=hashlib.sha256(raw).hexdigest(),
            review_fingerprint=artifact["review_fingerprint"],
            review_app_version=artifact["app_version"], manual_review=True)
        return artifact

    def test_approval_rechecks_config_inside_the_state_lock(self):
        artifact = self._write_successful_review_artifact()
        with mock.patch.object(self.radar, "review_fingerprint",
                               side_effect=[artifact["review_fingerprint"], "changed"]):
            with self.assertRaises(PanelError) as caught:
                self.radar.approve_lane("research", artifact["run_id"])
        self.assertEqual(caught.exception.code, "review_stale")
        self.assertFalse(self.radar._read()["jobs"]["research"].get("manual_review_approved", False))

    def test_unknown_app_version_cannot_approve_a_lane(self):
        artifact = self._write_successful_review_artifact()
        (self.root / "app.json").write_text("not json", encoding="utf-8")
        with self.assertRaises(PanelError) as caught:
            self.radar.approve_lane("research", artifact["run_id"])
        self.assertEqual(caught.exception.code, "review_version_unavailable")

    def test_unknown_app_version_marks_existing_review_stale(self):
        self._write_successful_review_artifact()
        (self.root / "app.json").write_text("not json", encoding="utf-8")
        research = next(job for job in self.radar.jobs() if job["id"] == "research")
        self.assertEqual(research["status"], "stale_manual_review")

    def test_unapproved_artifact_is_stale_after_configuration_drift(self):
        self._write_successful_review_artifact()
        (self.root / "app.json").write_text('{"version":"0.20.5"}', encoding="utf-8")
        research = next(job for job in self.radar.jobs() if job["id"] == "research")
        self.assertEqual(research["status"], "stale_manual_review")
        self.assertFalse(research["manual_review_approved"])

    def test_review_fingerprint_changes_when_code_changes_without_version_bump(self):
        script = self.root / "crons" / "personal_crew_radar.py"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text("print('first')\n", encoding="utf-8")
        before = self.radar.review_fingerprint("networking", app_version="0.21.0")
        script.write_text("print('changed')\n", encoding="utf-8")
        after = self.radar.review_fingerprint("networking", app_version="0.21.0")
        self.assertNotEqual(before, after)
        script.unlink()
        self.assertNotEqual(after, self.radar.review_fingerprint("networking", app_version="0.21.0"))

    def test_research_review_fingerprint_tracks_collector_fixtures(self):
        before = self.radar.review_fingerprint("research")
        fixture_dir = self.root / "skills/briefing/tests/fixtures/live"
        fixture_dir.mkdir(parents=True)
        empty = self.radar.review_fingerprint("research")
        self.assertNotEqual(before, empty)
        fixture = fixture_dir / "candidate.json"
        fixture.write_text("{}", encoding="utf-8")
        added = self.radar.review_fingerprint("research")
        self.assertNotEqual(empty, added)
        fixture.write_text('{"changed":true}', encoding="utf-8")
        self.assertNotEqual(added, self.radar.review_fingerprint("research"))
        fixture.unlink()
        self.assertEqual(empty, self.radar.review_fingerprint("research"))

    def test_youtube_review_fingerprint_tracks_handle_aliases(self):
        handle = "@examplechannel"
        channel_id = "UC" + "A" * 22
        self.radar._mutate(lambda doc: doc["youtube"]["tracked"].update({handle: {"tracked": True}}))
        before = self.radar.review_fingerprint("youtube_uploads")
        self.assertEqual(self.radar.tracked_channel_targets(), [handle])
        aliases = self.root / "data/briefing/youtube-channels.json"
        aliases.parent.mkdir(parents=True)
        aliases.write_text(json.dumps({"channels": [{"handle": handle, "channel_id": channel_id}]}), encoding="utf-8")
        after = self.radar.review_fingerprint("youtube_uploads")
        self.assertNotEqual(before, after)
        self.assertEqual(self.radar.tracked_channel_targets(), [channel_id])

    def test_mutated_manual_run_artifact_cannot_be_opened_or_approved(self):
        rel = "data/personal-crew-radar/runs/research-run.json"
        path = self.root / rel
        path.parent.mkdir(parents=True)
        artifact = {"lane": "research", "run_id": "run-123", "status": "success"}
        raw = json.dumps(artifact).encode()
        path.write_bytes(raw)
        self.radar.record_job_run("research", "success", "ok", run_id="run-123", review_artifact=rel,
            review_sha256=hashlib.sha256(raw).hexdigest(), manual_review=True)
        path.write_text(json.dumps({**artifact, "result": "tampered"}), encoding="utf-8")
        with self.assertRaises(PanelError) as caught:
            self.radar.approve_lane("research", "run-123")
        self.assertEqual(caught.exception.code, "run_changed")

    def test_manual_run_id_cannot_be_rebound_to_different_review_evidence(self):
        rel = "data/personal-crew-radar/runs/research-run.json"
        path = self.root / rel
        path.parent.mkdir(parents=True)
        raw = b'{"lane":"research","run_id":"same-run","status":"success"}'
        path.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        self.radar.record_job_run("research", "success", "ok", run_id="same-run", review_artifact=rel,
            review_sha256=digest, review_fingerprint="config-a", review_app_version="0.20.1", manual_review=True)
        with self.assertRaises(PanelError) as caught:
            self.radar.record_job_run("research", "success", "changed", run_id="same-run",
                review_artifact="data/personal-crew-radar/runs/other.json", review_sha256="b" * 64,
                review_fingerprint="config-b", review_app_version="0.20.1", manual_review=True)
        self.assertEqual(caught.exception.code, "run_id_collision")
        self.assertEqual(self.radar._read()["jobs"]["research"]["review_artifact"], rel)

    def test_people_archive_is_private_resolved_only_and_retry_safe(self):
        imported = self.radar.import_people([card()])
        candidate_id = imported["added"][0]
        self.radar.person_decision(candidate_id, "skipped")
        archive_path = self.root / "data/personal-crew-radar/people-archive.json"

        # Simulate a crash after writing the archive but before state cleanup.
        current = self.radar._read()["people"]["candidates"][0]
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_text(json.dumps({"schema": 1, "candidates": [current]}), encoding="utf-8")
        result = self.radar.archive_people([candidate_id])
        self.assertEqual(result["already_archived"], [candidate_id])
        self.assertEqual(self.radar.people()["resolved"], [])
        archived = json.loads(archive_path.read_text(encoding="utf-8"))["candidates"]
        self.assertEqual([row["id"] for row in archived], [candidate_id])
        self.assertEqual(archive_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(archive_path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.radar.import_people([card()])["duplicates"], [candidate_id])
        repeated = self.radar.archive_people([candidate_id])
        self.assertEqual(repeated["already_archived"], [candidate_id])
        self.assertEqual(repeated["archive_count"], 1)

    def test_weekly_limit_deduplicates_archive_crash_window_by_candidate_id(self):
        imported = self.radar.import_people([card()])
        duplicate_id = imported["added"][0]
        archived = self.radar._read()["people"]["candidates"][0]
        archive = self.root / "data/personal-crew-radar/people-archive.json"
        archive.parent.mkdir(parents=True, exist_ok=True)
        archive.write_text(json.dumps({"schema": 1, "candidates": [archived]}), encoding="utf-8")
        candidates = [card(f"Person {i}", f"https://example.org/person-{i}") for i in range(1, 6)]
        candidates += [card("Ada Example", "https://example.org/people/ada")]
        result = self.radar.import_people(candidates)
        self.assertEqual(len(result["added"]), 5)
        self.assertEqual(result["duplicates"], [duplicate_id])
        self.assertEqual(result["deferred"], [])
        context = self.radar.networking_context()
        self.assertEqual(context["weekly_count"], 6)
        self.assertEqual(context["remaining"], 0)

    def test_nonregular_people_archive_is_an_error_not_an_empty_archive(self):
        archive = self.root / "data/personal-crew-radar/people-archive.json"
        archive.parent.mkdir(parents=True)
        archive.mkdir()
        with self.assertRaises(PanelError) as caught:
            self.radar._people_archive_rows()
        self.assertEqual(caught.exception.code, "archive_invalid")

    def test_lock_for_canonicalizes_symlinked_parent_without_following_leaf(self):
        target = self.root / "real"
        target.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(target, target_is_directory=True)
        self.assertIs(lock_for(target / "state.json"), lock_for(alias / "state.json"))
        leaf = target / "leaf"
        outside = self.root / "outside"
        outside.write_text("x", encoding="utf-8")
        leaf.symlink_to(outside)
        self.assertIsNot(lock_for(leaf), lock_for(outside))

    def test_people_capacity_counts_only_weekly_eligible_candidates(self):
        today = __import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("Europe/Madrid"))
        week = (today.date().fromordinal(today.date().toordinal() - today.weekday())).isoformat()
        existing = [{"id": f"{i:024x}", "decision": "new",
                     "week": week if i < 5 else "prior-week"} for i in range(299)]
        self.radar._mutate(lambda doc: doc["people"].update(candidates=existing))
        incoming = [card(name=f"Candidate {i}", url=f"https://example.org/person-{i}") for i in range(6)]
        result = self.radar.import_people(incoming)
        self.assertEqual(len(result["added"]), 1)
        self.assertEqual(len(result["deferred"]), 5)
        self.assertEqual(len(self.radar._read()["people"]["candidates"]), 300)

    def test_channel_discovery_is_private_deduplicated_and_marks_partial_search(self):
        channel_id = "UC" + "A" * 22
        item = {"id": channel_id, "title": "Example creator", "description": "Public channel",
                "url": f"https://www.youtube.com/channel/{channel_id}", "incomplete": True}
        first = self.radar.record_channel_discoveries([item], "Applied AI")
        second = self.radar.record_channel_discoveries([item], "Applied AI")
        saved = self.radar.youtube(ChannelList(self.root))["discoveries"]
        self.assertEqual(first["new"], 1)
        self.assertEqual(second["new"], 0)
        self.assertEqual(saved[0]["id"], channel_id)
        self.assertTrue(saved[0]["incomplete"])

    def test_channel_discovery_view_returns_newest_100(self):
        discoveries = [{"id": "UC" + format(i, "022x"), "key": "UC" + format(i, "022x"),
                        "name": f"Channel {i}", "url": f"https://www.youtube.com/channel/UC{format(i, '022x')}",
                        "discovered_at": f"2026-11-{(i % 28) + 1:02}T00:00:00+00:00"} for i in range(120)]
        self.radar._mutate(lambda doc: doc["youtube"].update(discoveries=sorted(
            discoveries, key=lambda row: row["discovered_at"], reverse=True)))
        result = self.radar.youtube(ChannelList(self.root))["discoveries"]
        self.assertEqual(len(result), 100)
        expected = sorted(discoveries, key=lambda row: row["discovered_at"], reverse=True)[:100]
        self.assertEqual([row["id"] for row in result], [row["id"] for row in expected])


class YouTubeEgoBridgeTests(unittest.TestCase):
    def test_read_preflight_reports_safe_actionable_failures(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        for code, text in (("ego_router_conflict", "unmanaged browser skill links"),
                           ("ego_not_connected", "connection check"),
                           ("ego_preflight_unavailable", "safety preflight")):
            receipt = {"ok": False, "error": code, "message": "private raw detail"}
            with self.subTest(code=code), mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                    returncode=78, stdout=json.dumps(receipt))):
                with self.assertRaises(PanelError) as error:
                    youtube_ego._run_laya("Review", "https://www.youtube.com/@example/videos", apply=False, root=APP)
                self.assertEqual(error.exception.code, code)
                self.assertIn(text, error.exception.message)
                self.assertNotIn("private raw detail", error.exception.message)
                with self.assertRaises(PanelError) as write_error:
                    youtube_ego._run_laya("Review", "https://www.youtube.com/@example/videos", apply=True, root=APP)
                self.assertEqual(write_error.exception.code, "ego_handoff_uncertain")

    def test_channel_advice_is_review_only_and_requires_a_handoff(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        args = {"target": "@NASAJPL", "goal": "Find December skywatching"}
        receipt = {"ok": False, "handoff_attempted": True, "handed_off": True,
                   "suggestion": {"label": "December skywatching", "unverified": True}}
        with mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                returncode=2, stdout=json.dumps(receipt))) as run:
            with self.assertRaises(PanelError) as error:
                youtube_ego.run("channel_advice", args, root=APP)
        self.assertEqual(error.exception.code, "ego_handoff_required")
        self.assertIn("Unverified Inkling suggestion", error.exception.message)
        self.assertIn("--advisory-only", run.call_args.args[0])
        with self.assertRaises(PanelError):
            youtube_ego.run("channel_advice", args, apply=True, root=APP)
        with self.assertRaises(PanelError):
            youtube_ego.run("channel_advice", {"target": "https://bad.example", "goal": "Find a guide"}, root=APP)
        with mock.patch.object(youtube_ego, "_run_laya", return_value={"ok": True}):
            with self.assertRaises(PanelError) as no_handoff:
                youtube_ego.run("channel_advice", args, root=APP)
        self.assertEqual(no_handoff.exception.code, "ego_advisory_unavailable")

    def test_handoff_advice_is_unverified_and_does_not_change_the_stop(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        receipt = {"ok": False, "handoff_attempted": True, "handed_off": True,
                   "suggestion": {"label": "Research", "unverified": True}}
        with mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                returncode=2, stdout=json.dumps(receipt))):
            with self.assertRaises(PanelError) as error:
                youtube_ego._run_laya("Find a source", "https://www.youtube.com/", apply=False, root=APP)
        self.assertEqual(error.exception.code, "ego_handoff_required")
        self.assertIn("Unverified Inkling suggestion", error.exception.message)
        self.assertIn("Verify it yourself", error.exception.message)

    def test_read_requires_explicit_verification_in_launcher_receipt(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        url = "https://www.youtube.com/@example/videos"
        for receipt in ({"ok": True}, {"ok": True, "verified": False}):
            with self.subTest(receipt=receipt), mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                    returncode=0, stdout=json.dumps(receipt))):
                with self.assertRaises(PanelError) as error:
                    youtube_ego._run_laya("Review", url, apply=False, root=APP)
                self.assertEqual(error.exception.code, "ego_read_unverified")
        receipt = {"ok": True, "verified": True}
        with mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(receipt))):
            self.assertEqual(youtube_ego._run_laya("Review", url, apply=False, root=APP), receipt)

    def test_write_handoff_requires_verified_receipt_and_handles_timeout(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        url = "https://www.youtube.com/@example/videos"
        for receipt in ({"ok": True}, {"ok": True, "verified": True, "handed_off": False}):
            with self.subTest(receipt=receipt), mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                    returncode=0, stdout=json.dumps(receipt))):
                with self.assertRaises(PanelError) as error:
                    youtube_ego._run_laya("Review", url, apply=True, root=APP)
                self.assertEqual(error.exception.code, "ego_handoff_uncertain")
        with mock.patch.object(youtube_ego.subprocess, "run", side_effect=subprocess.TimeoutExpired("fixture", 180)):
            with self.assertRaises(PanelError) as error:
                youtube_ego._run_laya("Review", url, apply=True, root=APP)
        self.assertEqual(error.exception.code, "ego_handoff_uncertain")

    def test_write_handoff_missing_receipt_is_uncertain(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        url = "https://www.youtube.com/@example/videos"
        for stdout in ("", "not json", "[]", json.dumps({"ok": False, "error": "RuntimeError"})):
            with self.subTest(stdout=stdout), mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                    returncode=1, stdout=stdout)):
                with self.assertRaises(PanelError) as error:
                    youtube_ego._run_laya("Review", url, apply=True, root=APP)
                self.assertEqual(error.exception.code, "ego_handoff_uncertain")
        with mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                returncode=1, stdout=json.dumps({"ok": False, "handoff_attempted": False, "error": "navigation_failed"}))):
            with self.assertRaises(PanelError) as error:
                youtube_ego._run_laya("Review", url, apply=True, root=APP)
        self.assertEqual(error.exception.code, "ego_page_unavailable")

    def test_read_stop_reports_handoff_and_uncertain_handoff(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        for handed_off, code in ((True, "ego_handoff_required"), (False, "ego_handoff_uncertain")):
            receipt = {"ok": False, "reason": "safety_stop", "handoff_attempted": True, "handed_off": handed_off}
            with self.subTest(handed_off=handed_off), \
                    mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                        returncode=2, stdout=json.dumps(receipt))):
                with self.assertRaises(PanelError) as error:
                    youtube_ego._run_laya("Review the page", "https://www.youtube.com/feed/playlists", apply=False, root=APP)
            self.assertEqual(error.exception.code, code)
            self.assertIn("Check the open space", error.exception.message)

    def test_outstanding_handoff_is_reported_without_starting_another_youtube_step(self):
        from backend import youtube_ego
        from types import SimpleNamespace
        for reason, code in (("youtube_handoff_pending", "ego_handoff_pending"),
                             ("handoff_state_unavailable", "ego_handoff_state_unavailable"),
                             ("youtube_channel_tab_unavailable", "ego_channel_tab_unavailable")):
            with self.subTest(reason=reason), mock.patch.object(youtube_ego.subprocess, "run", return_value=SimpleNamespace(
                    returncode=2, stdout=json.dumps({"ok": False, "reason": reason}))):
                with self.assertRaises(PanelError) as error:
                    youtube_ego._run_laya("Read page", "https://www.youtube.com/@example/videos", apply=False, root=APP)
                self.assertEqual(error.exception.code, code)

    def test_visible_search_uses_ego_laya_and_marks_partial_results(self):
        from backend import youtube_ego
        receipt = {"ok": True, "route": {"site_pack": "youtube"},
                   "url": "https://www.youtube.com/results?search_query=robot+learning",
                   "summary": "Visible search results were reviewed.",
                   "youtube_rows": [{"kind": "video", "title": "Visible video",
                                     "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
        with mock.patch.object(youtube_ego, "_run_laya", return_value=receipt) as run:
            result = youtube_ego.run("search", {"query": "robot learning", "max": 10}, root=APP)
        run.assert_called_once()
        self.assertFalse(run.call_args.kwargs["apply"])
        self.assertEqual(result["source"], "Ego Lite visible page via Laya")
        self.assertTrue(result["incomplete"])
        self.assertFalse(result["summary_verified"])
        self.assertEqual(result["summary_provenance"], "local_model_draft")
        self.assertEqual(result["results"][0]["id"], "abcdefghijk")

    def test_channel_format_tabs_select_exact_page_and_reject_other_tabs(self):
        from backend import youtube_ego
        for target in ("@example", "UC" + "A" * 22):
            for tab in ("videos", "shorts", "streams"):
                receipt = {"ok": True, "summary": "Visible page", "youtube_rows": [
                    {"kind": "video", "title": "Visible video", "url": "https://www.youtube.com/shorts/abcdefghijk"}]}
                with mock.patch.object(youtube_ego, "_run_laya", return_value=receipt) as read:
                    result = youtube_ego.run("channel_videos", {"target": target, "tab": tab}, root=APP)
                self.assertTrue(read.call_args.args[1].endswith("/" + tab))
                self.assertEqual(result["source_tab"], tab)
                self.assertEqual(result["results"][0]["id"], "abcdefghijk")
                self.assertTrue(result["incomplete"])
        with self.assertRaises(Exception) as failure:
            youtube_ego.run("channel_videos", {"target": "@example", "tab": "community"}, root=APP)
        self.assertEqual(failure.exception.code, "bad_input")

    def test_visible_rows_keep_unavailable_summary_label(self):
        from backend import youtube_ego
        receipt = {"ok": True, "summary": "", "summary_provenance": "unavailable",
                   "youtube_rows": [{"kind": "video", "title": "Visible video",
                                     "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
        with mock.patch.object(youtube_ego, "_run_laya", return_value=receipt):
            result = youtube_ego.run("channel_videos", {"target": "@example"}, root=APP)
        self.assertEqual(result["results"][0]["id"], "abcdefghijk")
        self.assertEqual(result["summary_provenance"], "unavailable")

    def test_search_filters_visible_rows_by_requested_type_and_limit(self):
        from backend import youtube_ego
        receipt = {"ok": True, "youtube_rows": [
            {"kind": "video", "title": "Video", "url": "https://www.youtube.com/watch?v=abcdefghijk"},
            {"kind": "channel", "title": "First", "url": "https://www.youtube.com/@firstchannel"},
            {"kind": "channel", "title": "Second", "url": "https://www.youtube.com/@secondchannel"},
        ]}
        with mock.patch.object(youtube_ego, "_run_laya", return_value=receipt):
            result = youtube_ego.run("search", {"query": "AI", "type": "channel", "max": 1}, root=APP)
        self.assertEqual([row["title"] for row in result["results"]], ["First"])
        self.assertEqual(result["count"], 1)
        self.assertTrue(result["incomplete"])

    def test_playlist_item_does_not_invent_item_id_or_position(self):
        from backend import youtube_ego
        receipt = {"ok": True, "youtube_rows": [{"kind": "video", "title": "Video", "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
        with mock.patch.object(youtube_ego, "_run_laya", return_value=receipt):
            result = youtube_ego.run("playlist_items", {"playlist_id": "PL1234"}, root=APP)
        self.assertEqual(result["items"][0]["videoId"], "abcdefghijk")
        self.assertIsNone(result["items"][0]["itemId"])
        self.assertIsNone(result["items"][0]["position"])

    def test_library_reads_filter_and_limit_visible_results(self):
        from backend import youtube_ego
        receipt = {"ok": True, "youtube_rows": [
            {"kind": "channel", "title": "Channel", "url": "https://www.youtube.com/@example"},
            {"kind": "video", "title": "One", "url": "https://www.youtube.com/watch?v=abcdefghijk"},
            {"kind": "video", "title": "Two", "url": "https://www.youtube.com/watch?v=lmnopqrstuv"},
            {"kind": "playlist", "title": "List", "url": "https://www.youtube.com/playlist?list=PL1234"},
        ]}
        with mock.patch.object(youtube_ego, "_run_laya", return_value=receipt):
            for action, args, title in (("subscriptions", {"max": 1}, "Channel"),
                                        ("playlists", {"max": 1}, "List"),
                                        ("playlist_items", {"playlist_id": "PL1234", "max": 1}, "One")):
                with self.subTest(action=action):
                    result = youtube_ego.run(action, args, root=APP)
                    self.assertEqual([row["title"] for row in result["results"]], [title])
                    self.assertEqual(result["count"], 1)
                    self.assertTrue(result["incomplete"])
        for action in ("subscriptions", "playlists", "playlist_items"):
            for value in (True, 0, 51, "1"):
                with self.subTest(action=action, value=value), self.assertRaises(PanelError):
                    youtube_ego._validate(action, {"max": value}, False)
        with self.assertRaises(PanelError) as err:
            youtube_ego._validate("playlists", {"all": True}, False)
        self.assertEqual(err.exception.code, "ego_filter_unavailable")

    def test_account_write_is_only_an_exact_page_handoff(self):
        from backend import youtube_ego
        receipt = {"ok": True, "title": "Example channel", "url": "https://www.youtube.com/@example_channel/videos"}
        with mock.patch.object(youtube_ego, "_run_laya", return_value=receipt) as run:
            result = youtube_ego.run("subscribe", {"channel": "@example_channel"}, apply=True, root=APP)
        run.assert_called_once()
        self.assertTrue(run.call_args.kwargs["apply"])
        self.assertEqual(result["mode"], "awaiting_user")
        self.assertTrue(result["handed_off"])
        self.assertIn("click the final YouTube control yourself", result["note"])

    def test_unsupported_filters_and_untyped_arguments_fail_closed(self):
        from backend import youtube_ego
        with self.assertRaises(PanelError) as error:
            youtube_ego._validate("search", {"query": "AI", "duration": "long"}, False)
        self.assertEqual(error.exception.code, "ego_filter_unavailable")
        with self.assertRaises(PanelError):
            youtube_ego._validate("search", {"query": "AI", "google_api": True}, False)
        with self.assertRaises(PanelError):
            youtube_ego._validate("video", {"video_id": "short"}, False)

    def test_invalid_saved_playlist_and_incomplete_proposals_are_rejected(self):
        from backend import youtube_ego
        for url in ("https://www.youtube.com/playlist", "https://www.youtube.com/playlist?list=../../evil",
                    "https://www.youtube.com:bad/watch?v=abcdefghijk",
                    "https://www.youtube.com/watch?v=abcdefghijk&v=lmnopqrstuv",
                    "https://www.youtube.com/playlist?list=PL1234&list=PL5678"):
            with self.subTest(url=url), self.assertRaises(PanelError):
                youtube_ego._route("open_saved_target", {"target_url": url}, APP)
        for action, args in (
            ("playlist_update", {"playlist_id": "PL1234"}),
            ("playlist_remove", {"playlist_id": "PL1234"}),
            ("playlist_reorder", {"playlist_id": "PL1234", "position": 0}),
            ("playlist_move", {"source_playlist_id": "PL1234", "destination_playlist_id": "PL5678"}),
            ("playlist_move", {"source_playlist_id": "PL1234", "destination_playlist_id": "PL1234", "video_id": "abcdefghijk"}),
            ("playlist_copy", {"source_playlist_id": "PL1234", "destination_playlist_id": "PL1234", "video_id": "abcdefghijk"}),
            ("playlist_remove", {"playlist_id": "PL1234", "item_id": ["bad"]}),
        ):
            with self.subTest(action=action), self.assertRaises(PanelError):
                youtube_ego._validate(action, args, False)

    def test_handoff_describes_actual_playlist_proposal(self):
        from backend import youtube_ego
        args = youtube_ego._validate("playlist_create", {"title": "Talks", "privacy": "public"}, True)
        _, goal = youtube_ego._route("playlist_create", args, APP)
        self.assertIn("public playlist: Talks", goal)
        args = youtube_ego._validate("playlist_move", {"source_playlist_id": "PL1234", "destination_playlist_id": "PL5678", "video_id": "abcdefghijk"}, True)
        _, goal = youtube_ego._route("playlist_move", args, APP)
        self.assertIn("PL5678", goal)
        with mock.patch.object(youtube_ego, "_run_laya", return_value={"ok": True, "youtube_rows": []}):
            preview = youtube_ego.run("playlist_move", args, root=APP)
        self.assertIn("verify it appears in the destination before removing", preview["warning"])

    def test_non_channel_paths_do_not_become_channel_handles(self):
        from backend import youtube_ego
        row = youtube_ego._record({"kind": "video", "title": "Short", "url": "https://www.youtube.com/shorts/abcdefghijk"}, "now")
        self.assertEqual(row["id"], "abcdefghijk")
        self.assertEqual(row["url"], "https://www.youtube.com/watch?v=abcdefghijk")
        self.assertEqual(row["native_url"], "https://www.youtube.com/shorts/abcdefghijk")
        for url in (row["native_url"], "https://www.youtube.com/@example/shorts", "https://www.youtube.com/@example/streams"):
            self.assertEqual(youtube_ego._route("open_saved_target", {"target_url": url}, APP)[0], url)
        for url in ("https://www.youtube.com/watch?v=short", "https://www.youtube.com/watch?v=abcdefghijk&v=lmnopqrstuv", "https://user@www.youtube.com/watch?v=abcdefghijk", "https://www.youtube.com:bad/watch?v=abcdefghijk"):
            self.assertIsNone(youtube_ego._record({"kind": "video", "title": "Bad", "url": url}, "now"))
        row = youtube_ego._record({"kind": "channel", "title": "Channel", "url": "https://www.youtube.com/@example"}, "now")
        self.assertEqual(row["id"], "@example")

    def test_cli_authored_google_youtube_api_bridge_is_gone(self):
        self.assertFalse((APP / "backend" / "youtube_api.py").exists())
        from backend import youtube_ego
        self.assertTrue(callable(youtube_ego.run))


if __name__ == "__main__":
    unittest.main()
