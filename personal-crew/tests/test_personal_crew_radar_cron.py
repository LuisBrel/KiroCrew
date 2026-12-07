from __future__ import annotations

import importlib.util
import asyncio
import datetime as dt
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from unittest.mock import AsyncMock

APP = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("personal_crew_radar_cron", APP / "crons/personal_crew_radar.py")
CRON = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CRON)
SCAN_SPEC = importlib.util.spec_from_file_location("youtube_scan_fixture", APP / "skills/briefing/scripts/youtube_scan.py")
SCAN = importlib.util.module_from_spec(SCAN_SPEC)
SCAN_SPEC.loader.exec_module(SCAN)


class FakeRadar:
    def __init__(self, root, *, state=None):
        self.root = root
        self.state = state or {"youtube": {"tracked": {}, "mutes": [], "filters": []}}
        self.runs = []
        self.discoveries = []
        self.upload_calls = []
        self.upload_rows = {}

    def _read(self):
        return self.state

    def record_job_run(self, lane, status, note):
        self.runs.append((lane, status, note))
        return {}

    def record_channel_discoveries(self, rows, filter_name, topic=""):
        self.discoveries.append((rows, filter_name, topic))
        return {"new": len(rows)}

    def import_people(self, candidates):
        return {"added": [CRON._candidate_id(row) for row in candidates], "duplicates": [], "deferred": []}

    def validate_people_candidates(self, candidates, *, maximum=6):
        from backend.radar import Radar
        return Radar(self.root).validate_people_candidates(candidates, maximum=maximum)

    def record_upload_alerts(self, items, *, initial_status="new"):
        self.initial_upload_status = initial_status
        self.upload_calls.append((items, initial_status))
        muted = {row.get("key") for row in self.state.get("youtube", {}).get("mutes", [])
                 if isinstance(row, dict) and row.get("kind") == "video" and row.get("active") is True}
        muted_channels = {row.get("key") for row in self.state.get("youtube", {}).get("mutes", [])
                          if isinstance(row, dict) and row.get("kind") == "channel" and row.get("active") is True}
        added_ids, alertable_ids = [], []
        for item in items:
            video_id = item.get("video_id")
            old = self.upload_rows.get(video_id)
            status = old.get("status", initial_status) if old else initial_status
            notification_status = old.get("notification_status") if old else ("pending" if status == "new" else "suppressed")
            row = {**item, "status": status, "notification_status": notification_status}
            if video_id in muted or item.get("channel_id") in muted_channels:
                row.update(status="muted", notification_status="suppressed")
            if old is None:
                added_ids.append(video_id)
            if row["status"] == "new" and row["notification_status"] == "pending":
                alertable_ids.append(video_id)
            self.upload_rows[video_id] = row
        return {"added": len(items), "added_ids": added_ids,
                "alertable_ids": list(dict.fromkeys(alertable_ids)), "total": len(self.upload_rows)}

    def pending_upload_alerts(self):
        return [dict(row) for row in self.upload_rows.values()
                if row.get("status") == "new" and row.get("notification_status") == "pending"]

    def reserve_upload_notifications(self, video_ids):
        items = []
        for video_id in video_ids:
            row = self.upload_rows.get(video_id)
            if row and row.get("status") == "new" and row.get("notification_status") == "pending":
                row.update(notification_status="uncertain", notification_attempt="fixture-attempt")
                items.append(dict(row))
        return {"items": items, "attempt": "fixture-attempt"}

    def mark_upload_alerts_notified(self, video_ids, *, attempt=None):
        changed = []
        for video_id in video_ids:
            row = self.upload_rows.get(video_id)
            if row and ((attempt is None and row.get("notification_status") == "pending") or
                        (attempt == row.get("notification_attempt") and row.get("notification_status") == "uncertain")):
                row["notification_status"] = "sent"
                changed.append(video_id)
        return {"notified": changed}

    def review_upload_alert(self, video_id, status):
        return {"video_id": video_id, "status": status}

    def networking_context(self):
        return {"existing_ids": set(), "existing_names": set(), "remaining": 6, "weekly_count": 0}


class RadarCronTests(unittest.TestCase):
    def test_scheduled_cli_runs_one_lane_without_a_manual_review_artifact(self):
        output = io.StringIO()
        result = {"lane": "research", "status": "success", "ok": True, "count": 2}
        with mock.patch.object(CRON, "_scheduled_run", return_value=result) as scheduled_run:
            with mock.patch.object(CRON, "_app_root", return_value=Path("/fixture")):
                with contextlib.redirect_stdout(output):
                    code = CRON.main(["--lane", "research", "--scheduled"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue()), {"schema_version": 1, **result})
        scheduled_run.assert_called_once_with("research", Path("/fixture"))

    def test_scheduled_cli_returns_nonzero_for_lane_failure(self):
        with mock.patch.object(CRON, "_scheduled_run", return_value={"lane": "research", "status": "failed"}):
            with mock.patch.object(CRON, "_app_root", return_value=Path("/fixture")):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(CRON.main(["--lane", "research", "--scheduled"]), 2)

    def test_scheduled_cli_does_not_report_a_paused_lane_as_success(self):
        result = {"lane": "youtube_uploads", "status": "paused", "ok": False, "error": "manual_review_required"}
        with mock.patch.object(CRON, "_scheduled_run", return_value=result), \
                mock.patch.object(CRON, "_app_root", return_value=Path("/fixture")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(CRON.main(["--lane", "youtube_uploads", "--scheduled"]), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "paused")

    def test_scheduled_run_fails_closed_until_successful_manual_artifact_is_approved(self):
        class ReviewRadar:
            def __init__(self, _root):
                pass

            def _read(self):
                return {"jobs": {"research": {"manual_review_approved": False, "last_run_id": "run-1"}}}

        with mock.patch.object(CRON, "_load_backend", return_value=(ReviewRadar, None)):
            with mock.patch.object(CRON, "run_lane") as run_lane:
                result = CRON._scheduled_run("research", Path("/fixture"))
        self.assertEqual(result["error"], "manual_review_required")
        self.assertEqual(result["status"], "paused")
        run_lane.assert_not_called()

    def test_scheduled_run_requires_the_review_artifact_to_remain_valid(self):
        instances = []

        class ReviewRadar:
            def __init__(self, _root):
                instances.append(self)

            def _read(self):
                return {"jobs": {"research": {"manual_review_approved": True, "last_run_id": "run-1",
                    "review_app_version": "0.20.1", "review_fingerprint": "fp"}}}

            def app_version(self):
                return "0.20.1"

            def review_fingerprint(self, lane, *, state=None, app_version=None):
                return "fp"

            def invalidate_lane_approval(self, lane, note):
                self.invalidated = (lane, note)

            def job_artifact(self, lane, run_id, *, state=None):
                self.asserted = (lane, run_id)
                return {"lane": lane, "run_id": run_id, "status": "failed",
                        "app_version": "0.20.1", "review_fingerprint": "fp"}

        with mock.patch.object(CRON, "_load_backend", return_value=(ReviewRadar, None)):
            with mock.patch.object(CRON, "run_lane") as run_lane:
                result = CRON._scheduled_run("research", Path("/fixture"))
        self.assertEqual(result["error"], "manual_review_not_successful")
        self.assertEqual(instances[0].invalidated[0], "research")
        run_lane.assert_not_called()

    def test_unknown_installed_version_invalidates_scheduled_lane_approval(self):
        instances = []

        class ReviewRadar:
            def __init__(self, _root):
                self.invalidated = []
                instances.append(self)

            def _read(self):
                return {"jobs": {"research": {"manual_review_approved": True, "last_run_id": "run-1"}}}

            def app_version(self):
                return "unknown"

            def invalidate_lane_approval(self, lane, note):
                self.invalidated.append((lane, note))

        with mock.patch.object(CRON, "_load_backend", return_value=(ReviewRadar, None)):
            with mock.patch.object(CRON, "run_lane") as run_lane:
                result = CRON._scheduled_run("research", Path("/fixture"))
        self.assertEqual(result["error"], "manual_review_stale")
        self.assertEqual(instances[0].invalidated[0][0], "research")
        run_lane.assert_not_called()

    def test_scheduled_run_executes_only_after_approved_artifact_verifies(self):
        class ReviewRadar:
            def __init__(self, _root):
                pass

            def _read(self):
                return {"jobs": {"research": {"manual_review_approved": True, "last_run_id": "run-1",
                    "review_app_version": "0.20.1", "review_fingerprint": "fp"}}}

            def app_version(self):
                return "0.20.1"

            def review_fingerprint(self, lane, *, state=None, app_version=None):
                return "fp"

            def job_artifact(self, lane, run_id, *, state=None):
                return {"lane": lane, "run_id": run_id, "status": "success",
                        "app_version": "0.20.1", "review_fingerprint": "fp"}

        expected = {"lane": "research", "status": "success", "ok": True}
        with mock.patch.object(CRON, "_load_backend", return_value=(ReviewRadar, None)):
            with mock.patch.object(CRON, "run_lane", return_value=expected) as run_lane:
                result = CRON._scheduled_run("research", Path("/fixture"))
        self.assertEqual(result, expected)
        run_lane.assert_called_once_with("research", None, root=Path("/fixture"))

    def test_approved_upload_schedule_requires_a_host_notification_context(self):
        class ReviewRadar:
            def __init__(self, _root): pass
            def _read(self):
                return {"jobs": {"youtube_uploads": {"manual_review_approved": True, "last_run_id": "run-1",
                    "review_app_version": "0.20.1", "review_fingerprint": "fp"}}}
            def app_version(self): return "0.20.1"
            def review_fingerprint(self, lane, *, state=None, app_version=None): return "fp"
            def job_artifact(self, lane, run_id, *, state=None):
                return {"lane": lane, "run_id": run_id, "status": "success",
                        "app_version": "0.20.1", "review_fingerprint": "fp"}
        with mock.patch.object(CRON, "_load_backend", return_value=(ReviewRadar, None)), \
                mock.patch.object(CRON, "run_lane", return_value={"ok": True}) as run_lane:
            missing = CRON._scheduled_run("youtube_uploads", Path("/fixture"))
            self.assertEqual(missing["error"], "notification_context_missing")
            run_lane.assert_not_called()
            ctx = SimpleNamespace(notify=lambda _message: {"ok": True})
            self.assertEqual(CRON._scheduled_run("youtube_uploads", Path("/fixture"), ctx), {"ok": True})
            run_lane.assert_called_once_with("youtube_uploads", ctx, root=Path("/fixture"))

    def test_notification_receipt_must_not_indicate_failure(self):
        for receipt in ({"ok": False}, {"error": "not delivered"}, {}, None, False):
            self.assertFalse(CRON._notify(SimpleNamespace(notify=lambda _msg, result=receipt: result), "test"))
        self.assertTrue(CRON._notify(SimpleNamespace(notify=lambda _msg: {"ok": True}), "test"))

    def test_manual_review_artifact_approval_and_scheduled_lane_round_trip(self):
        sys.path.insert(0, str(APP))
        from backend.radar import Radar

        for lane in sorted(CRON.LANES):
            with self.subTest(lane=lane), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "crons").mkdir()
                (root / "crons/personal-crew-radar.schedule.json").write_text(
                    (APP / "crons/personal-crew-radar.schedule.json").read_text(encoding="utf-8"), encoding="utf-8")
                (root / "app.json").write_text('{"version":"0.20.1"}', encoding="utf-8")
                with mock.patch.object(CRON, "_load_backend", return_value=(Radar, object())), \
                        mock.patch.object(CRON, "run_lane", return_value={
                            "lane": lane, "status": "success", "ok": True,
                            "count": 1, "note": "Fixture lane report"}) as run_lane:
                    before_review = CRON._scheduled_run(lane, root)
                    artifact = CRON._manual_review_run(lane, root)
                    radar = Radar(root)
                    self.assertEqual(radar.job_artifact(lane, artifact["run_id"])["status"], "success")
                    approved = radar.approve_lane(lane, artifact["run_id"], "Reviewed E2E fixture")
                    ctx = SimpleNamespace(notify=lambda _message: {"ok": True}) if lane == "youtube_uploads" else None
                    after_review = CRON._scheduled_run(lane, root, ctx)

                self.assertEqual(before_review["error"], "manual_review_required")
                self.assertFalse(artifact["approved"])
                self.assertTrue(approved["manual_review_approved"])
                self.assertEqual(after_review["status"], "success")
                self.assertEqual(run_lane.call_count, 2)  # one manual run, then one approved scheduled run

    def test_manual_review_records_the_completed_run_once_after_saving_its_artifact(self):
        from backend.radar import Radar

        calls = []

        class CountingRadar(Radar):
            def record_job_run(self, *args, **kwargs):
                calls.append((args, kwargs))
                return super().record_job_run(*args, **kwargs)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "crons").mkdir()
            (root / "crons/personal-crew-radar.schedule.json").write_text(
                (APP / "crons/personal-crew-radar.schedule.json").read_text(encoding="utf-8"), encoding="utf-8")
            (root / "app.json").write_text('{"version":"0.20.5"}', encoding="utf-8")
            with mock.patch.object(CRON, "_load_backend", return_value=(CountingRadar, object())), \
                    mock.patch.object(CRON, "_run_research", return_value={"ok": True, "note": "Fixture report"}):
                artifact = CRON._manual_review_run("research", root)
            self.assertEqual(len(calls), 1)
            self.assertTrue(calls[0][1]["manual_review"])
            self.assertEqual(calls[0][1]["run_id"], artifact["run_id"])
            self.assertEqual(CountingRadar(root).job_artifact("research", artifact["run_id"])["status"], "success")

    def test_manual_review_rechecks_app_version_after_lane_run(self):
        from backend.radar import Radar

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "crons").mkdir()
            (root / "crons/personal-crew-radar.schedule.json").write_text(
                (APP / "crons/personal-crew-radar.schedule.json").read_text(encoding="utf-8"), encoding="utf-8")
            manifest = root / "app.json"
            manifest.write_text('{"version":"0.20.2"}', encoding="utf-8")
            def drift(*_args, **_kwargs):
                manifest.write_text('{"version":"0.20.5"}', encoding="utf-8")
                return {"lane": "research", "status": "success", "ok": True, "note": "Fixture"}
            with mock.patch.object(CRON, "_load_backend", return_value=(Radar, object())), \
                    mock.patch.object(CRON, "run_lane", side_effect=drift):
                artifact = CRON._manual_review_run("research", root)
            self.assertEqual(artifact["status"], "paused")
            self.assertEqual(artifact["result"]["error"], "lane_configuration_changed_during_manual_review")

    def test_weekly_networking_cap_is_successful_noop_and_keeps_approval(self):
        from backend.radar import Radar

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.json").write_text('{"version":"0.20.2"}', encoding="utf-8")
            data = root / "data/personal-crew-radar"
            data.mkdir(parents=True)
            candidate = {"name": "Queued", "category": "applied_ai_peer",
                "mini_bio": "Public biography.", "fit": "Matches the goal.",
                "starter": "Ask about current work.", "source_url": "https://example.org/queued"}
            inbox = data / "networking-inbox.json"
            inbox.write_text(json.dumps([candidate]), encoding="utf-8")
            radar = Radar(root)
            seeded = [{**candidate, "name": f"Existing {index}",
                       "source_url": f"https://example.org/existing-{index}"} for index in range(6)]
            radar.import_people(seeded)
            self.assertEqual(radar.networking_context()["weekly_count"], 6)
            radar._mutate(lambda doc: doc["jobs"].update({"networking": {
                "manual_review_approved": True, "review_app_version": "0.20.2", "review_fingerprint": "fp"}}))
            with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())):
                result = CRON.run_lane("networking", root=root)
            self.assertEqual(result["status"], "success")
            self.assertTrue(result["limit_reached"])
            self.assertTrue(radar._read()["jobs"]["networking"]["manual_review_approved"])
            self.assertEqual(json.loads(inbox.read_text(encoding="utf-8")), [candidate])

    def test_networking_inbox_validates_every_candidate_before_import(self):
        from backend.radar import Radar

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.json").write_text('{"version":"0.20.2"}', encoding="utf-8")
            (root / "crons").mkdir()
            (root / "crons/personal-crew-radar.schedule.json").write_text(
                (APP / "crons/personal-crew-radar.schedule.json").read_text(encoding="utf-8"), encoding="utf-8")
            radar = Radar(root)
            candidates = [{"name": f"Person {i}", "category": "applied_ai_peer",
                "mini_bio": "Public biography.", "fit": "Matches the goal.",
                "starter": "Ask about current work.", "source_url": f"https://example.org/person-{i}"}
                for i in range(6)]
            candidates.append({**candidates[0], "name": "Bad trailing person", "source_url": "http://bad.example/person"})
            inbox = root / "data/personal-crew-radar/networking-inbox.json"
            inbox.parent.mkdir(parents=True)
            original = json.dumps(candidates)
            inbox.write_text(original, encoding="utf-8")
            result = CRON._consume_networking_inbox(inbox, candidates, radar,
                {"remaining": 6, "existing_ids": set(), "existing_names": set()})
            self.assertFalse(result["ok"])
            self.assertEqual(result["error"], "networking_inbox_invalid")
            self.assertEqual(radar._read()["people"]["candidates"], [])
            self.assertEqual(inbox.read_text(encoding="utf-8"), original)
            jobs = radar.jobs()
            self.assertEqual(len(jobs), 4)
            self.assertTrue(all(not job["enabled"] for job in jobs))

    def test_legacy_host_entrypoints_use_the_same_review_gate(self):
        context = object()
        cases = (("research", CRON.research_main), ("youtube_uploads", CRON.youtube_uploads_main),
                 ("channel_discovery", CRON.channel_discovery_main), ("networking", CRON.networking_main))
        with mock.patch.object(CRON, "_app_root", return_value=Path("/fixture")):
            for lane, entrypoint in cases:
                with self.subTest(lane=lane):
                    with mock.patch.object(CRON, "_scheduled_run", return_value={"lane": lane, "status": "success", "ok": True}) as scheduled:
                        self.assertEqual(entrypoint(context), {"lane": lane, "status": "success", "ok": True})
                        scheduled.assert_called_once_with(lane, Path("/fixture"), context)

    def test_script_entrypoint_reports_failures_and_never_trusts_return_value(self):
        with mock.patch.object(CRON, "_scheduled_run", return_value={"status": "failed", "ok": False, "error": "fixture_failure"}):
            with self.assertRaisesRegex(RuntimeError, "fixture_failure"):
                CRON.youtube_uploads_main(object())
        with mock.patch.object(CRON, "_scheduled_run", return_value={"status": "success", "ok": False}):
            with self.assertRaises(RuntimeError):
                CRON.youtube_uploads_main(object())

    def test_manual_and_scheduled_lane_lifecycles_share_one_lock(self):
        import threading
        import time

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = 0
            maximum = 0
            guard = threading.Lock()

            def lifecycle(*_args, **_kwargs):
                nonlocal active, maximum
                with guard:
                    active += 1
                    maximum = max(maximum, active)
                time.sleep(0.06)
                with guard:
                    active -= 1
                return {"ok": True}

            with mock.patch.object(CRON, "_load_backend", return_value=(object, object())), \
                    mock.patch.object(CRON, "_manual_review_run_locked", side_effect=lifecycle), \
                    mock.patch.object(CRON, "_scheduled_run_locked", side_effect=lifecycle):
                threads = [threading.Thread(target=CRON._manual_review_run, args=("research", root)),
                           threading.Thread(target=CRON._scheduled_run, args=("research", root))]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join(2)
            self.assertTrue(all(not thread.is_alive() for thread in threads))
            self.assertEqual(maximum, 1)

    def test_research_lane_requires_a_fresh_saved_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            launcher = root / "scripts/personal_python.sh"
            runner = root / "skills/briefing/scripts/run_brief.py"
            launcher.parent.mkdir(parents=True)
            runner.parent.mkdir(parents=True)
            launcher.touch(mode=0o700)
            runner.touch()
            success = subprocess.CompletedProcess([], 0, "completed", "")
            with mock.patch.object(CRON, "_run", return_value=success):
                missing = CRON._run_research(root)
            self.assertFalse(missing["ok"])
            self.assertEqual(missing["error"], "research_report_missing")

            report = root / "data/briefs/placeholder.json"
            report.parent.mkdir(parents=True)
            (report.parent / "dangling.json").symlink_to(root / "missing-brief.json")
            def write_fresh(_argv, _timeout):
                self.assertIn("--exclude-youtube", _argv)
                self.assertIn("--unique-run", _argv)
                self.assertIn("--local-curator", _argv)
                run_id = _argv[_argv.index("--run-id") + 1]
                report = root / "data/briefs" / f"2026-11-29-personal-crew-radar-{run_id}.json"
                report.write_text(json.dumps({"slot": "Personal Crew Radar",
                    "run_id": run_id,
                    "publication": {"status": "published"},
                    "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "brief": {"news": [{"title": "Public research item"}], "curation": {"model_state": "ready", "model": 1}}}), encoding="utf-8")
                return success
            with mock.patch.object(CRON, "_run", side_effect=write_fresh):
                fresh = CRON._run_research(root)
            self.assertTrue(fresh["ok"], fresh)
            self.assertRegex(fresh["file"], r"^data/briefs/2026-11-29-personal-crew-radar-[0-9a-f]{32}\.json$")
            self.assertEqual(fresh["news_count"], 1)

            def write_partial(_argv, _timeout):
                run_id = _argv[_argv.index("--run-id") + 1]
                report = root / "data/briefs" / f"2026-11-29-personal-crew-radar-{run_id}.json"
                report.write_text(json.dumps({"slot": "Personal Crew Radar",
                    "run_id": run_id,
                    "publication": {"status": "failed"},
                    "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "errors": ["rss:ConnectError"], "brief": {"news": [{"title": "Partial"}],
                    "curation": {"model_state": "unreachable"}}}), encoding="utf-8")
                return success
            with mock.patch.object(CRON, "_run", side_effect=write_partial):
                partial = CRON._run_research(root)
            self.assertFalse(partial["ok"])
            self.assertEqual(partial["error"], "research_incomplete")
            self.assertEqual(partial["source_errors"], ["rss:ConnectError"])
            self.assertEqual(partial["curation_state"], "unreachable")
            self.assertNotEqual(partial["file"], fresh["file"])

            def write_unpublished(_argv, _timeout):
                run_id = _argv[_argv.index("--run-id") + 1]
                path = root / "data/briefs" / f"2026-11-29-personal-crew-radar-{run_id}.json"
                path.write_text(json.dumps({"slot": "Personal Crew Radar", "run_id": run_id,
                    "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "publication": {"status": "failed"}, "errors": [],
                    "brief": {"news": [{"title": "Item"}], "curation": {"model_state": "ready", "model": 1}}}))
                return success
            with mock.patch.object(CRON, "_run", side_effect=write_unpublished):
                unpublished = CRON._run_research(root)
            self.assertFalse(unpublished["ok"])
            self.assertEqual(unpublished["publication_state"], "failed")
            self.assertEqual(unpublished["error"], "research_incomplete")

    def test_research_freshness_rejects_ambiguous_naive_timestamp_as_utc_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = root / "data/briefs/naive.json"
            report.parent.mkdir(parents=True)
            now = dt.datetime.now(dt.timezone.utc)
            report.write_text(json.dumps({"slot": "Personal Crew Radar",
                "generated_at": now.replace(tzinfo=None).isoformat(), "brief": {"news": []}}), encoding="utf-8")
            self.assertIsNone(CRON._fresh_research_report(
                root, now - dt.timedelta(seconds=2), now + dt.timedelta(seconds=2)))

    def test_research_freshness_rejects_a_symlinked_data_ancestor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "app"
            outside = Path(tmp) / "outside"
            root.mkdir()
            (outside / "briefs").mkdir(parents=True)
            (root / "data").symlink_to(outside, target_is_directory=True)
            now = dt.datetime.now(dt.timezone.utc)
            self.assertIsNone(CRON._fresh_research_report(
                root, now - dt.timedelta(seconds=1), now + dt.timedelta(seconds=1)))

    def test_scanner_closes_temp_fd_when_permission_hardening_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "state.json"
            temp = root / "state.json.fixture.tmp"
            read_fd, write_fd = os.pipe()
            os.close(write_fd)
            with mock.patch.object(SCAN.tempfile, "mkstemp", return_value=(read_fd, str(temp))), \
                    mock.patch.object(SCAN.os, "fchmod", side_effect=OSError("fixture failure")), \
                    mock.patch.object(SCAN.os, "close", wraps=os.close) as close:
                with self.assertRaises(OSError):
                    SCAN._save_state(target, {"version": 1, "seen": {}, "channels": {}})
            close.assert_any_call(read_fd)
            self.assertFalse(temp.exists())

    def test_each_schedule_has_an_independent_main_entrypoint_and_stays_disabled(self):
        schedule = json.loads((APP / "crons/personal-crew-radar.schedule.json").read_text())
        mapping = {"research": "research_main", "youtube_uploads": "youtube_uploads_main",
                   "channel_discovery": "channel_discovery_main", "networking": "networking_main"}
        for job in schedule["jobs"]:
            self.assertFalse(job["enabled"])
            self.assertTrue(job["manual_review_required"])
            self.assertTrue(job["entrypoint"].endswith(":" + mapping[job["id"]]))
            self.assertTrue(callable(getattr(CRON, mapping[job["id"]])))

    def test_upload_host_shim_forwards_the_real_notification_context(self):
        spec = importlib.util.spec_from_file_location("radar_upload_host", APP / "crons/personal_crew_radar_uploads_host.py")
        host = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(host)
        ctx = SimpleNamespace(notify=lambda _text: {"ok": True})
        fake = SimpleNamespace(youtube_uploads_main=mock.Mock(return_value={"ok": True}))
        with mock.patch.dict(sys.modules, {"crons.personal_crew_radar": fake}), \
                mock.patch.object(host, "APP_ROOT", Path("/fixture")), mock.patch.object(sys, "path", list(sys.path)):
            self.assertEqual(host.main(ctx), {"ok": True})
        fake.youtube_uploads_main.assert_called_once_with(ctx)

    def test_upload_host_uses_compatible_runtime_without_overriding_explicit_choice(self):
        spec = importlib.util.spec_from_file_location("radar_upload_host_runtime", APP / "crons/personal_crew_radar_uploads_host.py")
        host = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(host)
        seen = []
        fake = SimpleNamespace(youtube_uploads_main=lambda _ctx: seen.append(os.environ.get("KIROCREW_RUNTIME_PYTHON")))
        with mock.patch.dict(sys.modules, {"crons.personal_crew_radar": fake}), \
             mock.patch.object(host.Path, "is_file", return_value=True), \
             mock.patch.object(sys, "path", list(sys.path)), mock.patch.dict(os.environ, {}, clear=True):
            host.main(object())
            os.environ["KIROCREW_RUNTIME_PYTHON"] = "/explicit/python"
            host.main(object())
        self.assertEqual(seen, ["/opt/homebrew/bin/python3.13", "/explicit/python"])

    def test_manual_review_keeps_scan_targets_items_and_source_diagnostics(self):
        channel = "UC" + "A" * 22
        result = {"scanned_targets": [channel], "items": [{"video_id": "abcdefghijk", "channel_id": channel,
                   "title": "Visible upload", "url": "https://www.youtube.com/watch?v=abcdefghijk", "scan_status": "seeded"}],
                  "errors": [{"channel": channel, "code": "ego_no_visible_video_rows", "message": "No visible videos"}],
                  "source_runs": [{"provider": "github", "query": "AI", "status": "bounded", "count": 4,
                                   "profile_budget_exhausted": True}],
                  "enrichment": {"status": "partial", "laya_classified": 4, "local_summaries": 2,
                                 "summary_status": "summary_some_summaries_unavailable", "model": "local-model",
                                 "items": [{"summary": "Do not store model output in diagnostics"}]}}
        artifact = CRON._manual_review_result(result)
        self.assertEqual(artifact["scanned_targets"], [channel])
        self.assertEqual(artifact["items"][0]["scan_status"], "seeded")
        self.assertEqual(artifact["errors"][0]["channel"], channel)
        self.assertEqual(artifact["source_runs"][0]["count"], 4)
        self.assertTrue(artifact["source_runs"][0]["profile_budget_exhausted"])
        self.assertEqual(artifact["enrichment"]["summary_status"], "summary_some_summaries_unavailable")
        self.assertEqual(artifact["enrichment"]["model"], "local-model")
        self.assertNotIn("items", artifact["enrichment"])

    def test_upload_scan_uses_tracked_unmuted_channels_and_never_requests_transcripts(self):
        channel_a, channel_b = "UC" + "A" * 22, "UC" + "B" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel_a: {"tracked": True}, channel_b: {"tracked": True}},
            "mutes": [{"kind": "channel", "key": channel_b, "active": True}], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            calls = []
            def read(action, args, *, root):
                calls.append((action, args))
                return {"verified": True, "results": [{"type": "video", "id": "abcdefghijk",
                    "title": "First scan", "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
            notes = []
            with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                    mock.patch("backend.youtube_ego.run", side_effect=read):
                result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True})), root=root)
            self.assertEqual(calls, [("channel_videos", {"target": channel_a, "limit": 25})])
            self.assertEqual(result["status"], "success", result)
            self.assertEqual(result["scanned_targets"], [channel_a])
            self.assertEqual(result["items"][0]["scan_status"], "seeded")
            self.assertEqual(result["items"][0]["video_id"], "abcdefghijk")
            self.assertEqual(notes, [])  # seeding the first scan does not send a catch-up alert
            self.assertEqual(radar.initial_upload_status, "reviewed")
            self.assertTrue((root / "data/personal-crew-radar/youtube-upload-state.json").is_file())

    def test_channel_check_times_only_advance_for_committed_successful_reads(self):
        a, b = "UC" + "A" * 22, "UC" + "B" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {a: {"tracked": True}, b: {"tracked": True}}, "mutes": [], "filters": []}})
        def read(_action, args, *, root):
            if args["target"] == b:
                raise RuntimeError("fixture failure")
            return {"verified": True, "results": [{"type": "video", "title": "Upload",
                     "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            original = {"version": 1, "seen": {}, "channels": {}, "channel_checked_at": {b: "2026-01-01T00:00:00+00:00"}}
            state.write_text(json.dumps(original), encoding="utf-8")
            result = CRON._run_youtube_uploads_locked(root, radar, state, SimpleNamespace(run=read))
            saved = json.loads(state.read_text())
            self.assertFalse(result["ok"])
            self.assertIn(a, saved["channel_checked_at"])
            self.assertEqual(saved["channel_checked_at"][b], original["channel_checked_at"][b])

    def test_visible_upload_age_requires_unambiguous_interval_and_valid_prior_check(self):
        now = dt.datetime(2026, 12, 2, 18, 0, tzinfo=dt.timezone.utc)
        six_hours = (now - dt.timedelta(hours=6)).isoformat()
        self.assertEqual(CRON._visible_upload_age('158k views · 1 mo ago', six_hours, now), 'old')
        self.assertEqual(CRON._visible_upload_age('100 views · 1 hour ago', six_hours, now), 'new')
        self.assertEqual(CRON._visible_upload_age('1 hour ago', (now - dt.timedelta(hours=2)).isoformat(), now), 'uncertain')
        self.assertEqual(CRON._visible_upload_age('1 hour ago', '2026-12-02T10:00:00', now), 'uncertain')
        self.assertEqual(CRON._visible_upload_age('live now', six_hours, now), 'uncertain')
        self.assertEqual(CRON._visible_upload_age('1 hour ago · 2 days ago', six_hours, now), 'uncertain')
        self.assertEqual(CRON._visible_upload_age('1.5 hours ago', six_hours, now), 'uncertain')
        self.assertEqual(CRON._visible_upload_age('-1 hour ago', six_hours, now), 'uncertain')

    def test_calendar_date_requires_entire_unknown_timezone_interval_after_check(self):
        now = dt.datetime(2026, 12, 3, 12, tzinfo=dt.timezone.utc)
        self.assertEqual(CRON._visible_upload_date('1 Dec 2026', '2026-11-29T12:25:03+00:00', now), 'new')
        self.assertEqual(CRON._visible_upload_date('8,902 views 1 Dec 2026', '2026-11-29T12:25:03+00:00', now), 'new')
        self.assertEqual(CRON._visible_upload_date('1 Dec 2026 #BBCNews', '2026-11-29T12:25:03+00:00', now), 'new')
        self.assertEqual(CRON._visible_upload_date('1 Dec 2026', '2026-11-30T12:25:03+00:00', now), 'uncertain')
        self.assertEqual(CRON._visible_upload_date('1 Dec 2026', '2026-12-03T00:00:00+00:00', now), 'old')
        self.assertEqual(CRON._visible_upload_date('3 Dec 2026', '2026-11-29T00:00:00+00:00', now), 'uncertain')
        for date, check in [('31 Feb 2026', '2026-11-29T00:00:00+00:00'),
                            ('1 Dec 2026 and 2 Dec 2026', '2026-11-29T00:00:00+00:00'),
                            ('1 Dec 2026', '2026-11-29T00:00:00'),
                            ('30 Dec 2026', '2026-11-29T00:00:00+00:00')]:
            self.assertEqual(CRON._visible_upload_date(date, check, now), 'uncertain')

    def test_video_date_reader_rejects_wrong_video_or_owner_url(self):
        from backend import youtube_ego
        from backend.core import PanelError
        good = {'ok': True, 'verified': True, 'video_id': 'abcdefghijk', 'date_text': '1 Dec 2026',
                'owner_url': 'https://www.youtube.com/@TED'}
        for result, succeeds in [(good, True), ({**good, 'video_id': 'zzzzzzzzzzz'}, False),
                                 ({**good, 'owner_url': 'https://example.com/@TED'}, False),
                                 ({**good, 'verified': False}, False)]:
            with self.subTest(result=result), mock.patch.object(youtube_ego, '_run_laya', return_value=result):
                if succeeds:
                    self.assertEqual(youtube_ego.run('video_date', {'video_id': 'abcdefghijk'})['date_text'], '1 Dec 2026')
                else:
                    with self.assertRaises(PanelError):
                        youtube_ego.run('video_date', {'video_id': 'abcdefghijk'})

    def test_exact_video_relative_age_can_resolve_a_candidate_but_not_conflict(self):
        from backend.radar import Radar
        channel, anchor, video = 'UC' + 'A' * 22, 'aaaaaaaaaaa', 'bbbbbbbbbbb'
        now = dt.datetime.now(dt.timezone.utc)
        for days_old, expected in [(0, True), (10, False)]:
            with self.subTest(days_old=days_old), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); radar = Radar(root); radar.tracking(channel, True, 'Example')
                state = root / 'data/personal-crew-radar/youtube-upload-state.json'
                state.parent.mkdir(parents=True, exist_ok=True)
                old_check = (now - dt.timedelta(hours=6)).isoformat()
                state.write_text(json.dumps({'version': 1, 'seen': {anchor: '', video: ''}, 'channels': {channel: channel},
                    'channel_checked_at': {channel: old_check}, 'tab_observed': {'videos': {channel: [video, anchor]}}}))
                radar.record_upload_alerts([{'video_id': video, 'channel_id': channel, 'title': 'Potential upload',
                    'reference_checked_at': old_check, 'before_anchor': True, 'comparison_tab': 'videos'}], initial_status='candidate')
                def read(action, args, *, root):
                    if action == 'video_date':
                        return {'verified': True, 'video_id': video, 'date_text': (now - dt.timedelta(days=days_old)).strftime('%d %b %Y'),
                                'age_text': '500 views 1 hour ago', 'owner_url': 'https://www.youtube.com/channel/' + channel}
                    return {'verified': True, 'results': [{'type': 'video', 'title': v,
                        'url': 'https://www.youtube.com/watch?v=' + v} for v in [video, anchor]]}
                self.assertTrue(CRON._run_youtube_uploads_locked(root, radar, state, SimpleNamespace(run=read))['ok'])
                self.assertEqual(bool(radar.pending_upload_alerts()), expected)
                self.assertEqual(video in radar.upload_candidates(), not expected)
                if expected:
                    self.assertEqual(radar.pending_upload_alerts()[0]['published_at'], '')

    def test_exact_video_date_promotes_only_with_matching_verified_owner(self):
        from backend.radar import Radar
        channel, anchor, video = 'UC' + 'A' * 22, 'aaaaaaaaaaa', 'bbbbbbbbbbb'
        now = dt.datetime.now(dt.timezone.utc)
        date_text = (now - dt.timedelta(days=5)).strftime('%d %b %Y')
        for verified, owner, expected in [(True, channel, True), (False, channel, False),
                                           (True, 'UC' + 'B' * 22, False)]:
            with self.subTest(verified=verified, owner=owner), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); radar = Radar(root); radar.tracking(channel, True, 'Example')
                state = root / 'data/personal-crew-radar/youtube-upload-state.json'
                state.parent.mkdir(parents=True, exist_ok=True)
                old_check = (now - dt.timedelta(days=20)).isoformat()
                state.write_text(json.dumps({'version': 1, 'seen': {anchor: '', video: ''}, 'channels': {channel: channel},
                    'channel_checked_at': {channel: old_check}, 'tab_observed': {'videos': {channel: [video, anchor]}}}))
                radar.record_upload_alerts([{'video_id': video, 'channel_id': channel, 'title': 'Potential upload',
                    'reference_checked_at': old_check, 'before_anchor': True, 'comparison_tab': 'videos'}], initial_status='candidate')
                calls = []
                def read(action, args, *, root):
                    calls.append(action)
                    if action == 'video_date':
                        return {'verified': verified, 'video_id': video, 'date_text': date_text,
                                'owner_url': 'https://www.youtube.com/channel/' + owner}
                    return {'verified': True, 'results': [
                        {'type': 'video', 'title': 'Potential upload', 'url': 'https://www.youtube.com/watch?v=' + video},
                        {'type': 'video', 'title': 'Earlier item', 'url': 'https://www.youtube.com/watch?v=' + anchor}]}
                self.assertTrue(CRON._run_youtube_uploads_locked(root, radar, state, SimpleNamespace(run=read))['ok'])
                self.assertEqual(calls, ['channel_videos', 'video_date'])
                self.assertEqual(bool(radar.pending_upload_alerts()), expected)
                self.assertEqual(video in radar.upload_candidates(), not expected)

    def test_video_date_safety_stop_retries_same_candidate_before_rotating(self):
        from backend.core import PanelError
        from backend.radar import Radar
        channel, anchor = 'UC' + 'A' * 22, 'aaaaaaaaaaa'
        videos = ['bbbbbbbbbbb', 'ccccccccccc']
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); radar = Radar(root); radar.tracking(channel, True, 'Example')
            state = root / 'data/personal-crew-radar/youtube-upload-state.json'
            state.parent.mkdir(parents=True, exist_ok=True)
            old_check = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=20)).isoformat()
            state.write_text(json.dumps({'version': 1, 'seen': {v: '' for v in videos + [anchor]},
                'channels': {channel: channel}, 'channel_checked_at': {channel: old_check},
                'tab_observed': {'videos': {channel: videos + [anchor]}}}))
            radar.record_upload_alerts([{'video_id': v, 'channel_id': channel, 'title': v,
                'reference_checked_at': old_check, 'before_anchor': True, 'comparison_tab': 'videos'}
                for v in videos], initial_status='candidate')
            date_attempts = []
            visible = list(videos)
            def read(action, args, *, root):
                if action == 'video_date':
                    date_attempts.append(args['video_id'])
                    if len(date_attempts) == 1:
                        raise PanelError('ego_timeout', 'Browser read timed out')
                    return {'verified': False}
                return {'verified': True, 'results': [{'type': 'video', 'title': v,
                    'url': 'https://www.youtube.com/watch?v=' + v} for v in visible + [anchor]]}
            ego = SimpleNamespace(run=read)
            first = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertFalse(first['ok'])
            self.assertEqual(first['error'], 'ego_timeout')
            self.assertEqual(json.loads(state.read_text())['upload_date_cursor'], 0)
            self.assertEqual(json.loads(state.read_text())['upload_date_retry_ids'], [videos[0]])
            # The interrupted video may disappear temporarily; another visible
            # candidate can progress without losing the outstanding retry.
            visible[:] = [videos[1]]
            second = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertTrue(second['ok'])
            self.assertEqual(date_attempts, [videos[0], videos[1]])
            self.assertEqual(json.loads(state.read_text())['upload_date_retry_ids'], [videos[0]])
            # The retried item wins even when it returns at a different index.
            visible[:] = list(reversed(videos))
            third = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertTrue(third['ok'])
            self.assertEqual(date_attempts, [videos[0], videos[1], videos[0]])
            self.assertEqual(json.loads(state.read_text())['upload_date_retry_ids'], [])
            self.assertEqual(json.loads(state.read_text())['upload_date_cursor'], 0)
            self.assertEqual(radar.pending_upload_alerts(), [])

    def test_upload_scan_records_all_visible_rows_and_warns_when_no_previous_video_overlaps(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        def rows(start, end):
            return [{"type": "video", "title": "Upload", "url": f"https://www.youtube.com/watch?v={i:011d}"}
                    for i in range(start, end)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            ego = SimpleNamespace(run=mock.Mock(side_effect=[
                {"verified": True, "results": rows(0, 8)},
                {"verified": True, "results": rows(8, 15)}]))
            first = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            second = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertEqual(first["count"], 8)
            self.assertEqual(second["count"], 7)
            self.assertEqual(len(radar.pending_upload_alerts()), 0)
            self.assertEqual(sum(row['status'] == 'candidate' for row in radar.upload_rows.values()), 7)
            self.assertTrue(second["partial"])
            self.assertEqual(second["coverage_warnings"][0]["code"], "no_visible_overlap")
            self.assertIn("may have been missed", second["note"])
            self.assertEqual(CRON._manual_review_result(second)["coverage_warnings"], second["coverage_warnings"])

    def test_upload_scan_distinguishes_new_prefix_from_old_and_ambiguous_cards(self):
        channel, anchor = 'UC' + 'A' * 22, 'aaaaaaaaaaa'
        radar = FakeRadar(Path('/app'), state={'youtube': {'tracked': {channel: {'tracked': True}}, 'mutes': [], 'filters': []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); state = root / 'state.json'
            old_check = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat()
            state.write_text(json.dumps({'version': 1, 'seen': {anchor: ''}, 'channels': {channel: channel},
                'channel_checked_at': {channel: old_check}, 'tab_observed': {'videos': {channel: [anchor]}}}))
            def row(ident, meta):
                return {'type': 'video', 'title': ident, 'url': 'https://www.youtube.com/watch?v=' + ident, 'metadata': meta}
            ego = SimpleNamespace(run=lambda *_args, **_kwargs: {'verified': True, 'results': [
                row('bbbbbbbbbbb', '500 views · 1 hour ago'), row(anchor, '2 days ago'),
                row('ccccccccccc', '158k views · 1 mo ago'), row('ddddddddddd', '')]})
            result = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertTrue(result['ok'])
            self.assertEqual([x['video_id'] for x in radar.pending_upload_alerts()], ['bbbbbbbbbbb'])
            self.assertEqual(radar.upload_rows['ccccccccccc']['status'], 'reviewed')
            self.assertEqual(radar.upload_rows['ddddddddddd']['status'], 'candidate')
            self.assertIn('uncertain freshness', result['note'])

    def test_candidate_can_be_promoted_only_after_stronger_matching_evidence(self):
        from backend.radar import Radar
        channel, anchor, video = 'UC' + 'A' * 22, 'aaaaaaaaaaa', 'bbbbbbbbbbb'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); radar = Radar(root); radar.tracking(channel, True, 'Example')
            state = root / 'data/personal-crew-radar/youtube-upload-state.json'
            state.parent.mkdir(parents=True, exist_ok=True)
            old_check = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat()
            state.write_text(json.dumps({'version': 1, 'seen': {anchor: '', video: ''}, 'channels': {channel: channel},
                'channel_checked_at': {channel: old_check}, 'tab_observed': {'videos': {channel: [video, anchor]}}}))
            radar.record_upload_alerts([{'video_id': video, 'channel_id': channel, 'title': 'Potential upload',
                'reference_checked_at': old_check, 'before_anchor': True, 'comparison_tab': 'videos'}], initial_status='candidate')
            ego = SimpleNamespace(run=lambda *_args, **_kwargs: {'verified': True, 'results': [
                {'type': 'video', 'title': 'Potential upload', 'url': 'https://www.youtube.com/watch?v=' + video, 'metadata': '1 hour ago'},
                {'type': 'video', 'title': 'Earlier item', 'url': 'https://www.youtube.com/watch?v=' + anchor}]})
            result = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertTrue(result['ok'])
            self.assertEqual([x['video_id'] for x in radar.pending_upload_alerts()], [video])
            self.assertEqual(radar.upload_candidates(), {})

    def test_candidate_without_original_overlap_stays_for_review(self):
        from backend.radar import Radar
        channel, video = 'UC' + 'A' * 22, 'bbbbbbbbbbb'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); radar = Radar(root); radar.tracking(channel, True, 'Example')
            state = root / 'data/personal-crew-radar/youtube-upload-state.json'
            state.parent.mkdir(parents=True, exist_ok=True)
            old_check = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat()
            state.write_text(json.dumps({'version': 1, 'seen': {video: ''}, 'channels': {channel: channel},
                'channel_checked_at': {channel: old_check}, 'tab_observed': {'videos': {channel: [video]}}}))
            radar.record_upload_alerts([{'video_id': video, 'channel_id': channel, 'title': 'Potential upload',
                'reference_checked_at': old_check, 'before_anchor': False, 'comparison_tab': 'videos'}], initial_status='candidate')
            ego = SimpleNamespace(run=lambda *_args, **_kwargs: {'verified': True, 'results': [
                {'type': 'video', 'title': 'Potential upload', 'url': 'https://www.youtube.com/watch?v=' + video, 'metadata': '1 hour ago'}]})
            self.assertTrue(CRON._run_youtube_uploads_locked(root, radar, state, ego)['ok'])
            self.assertEqual(radar.pending_upload_alerts(), [])
            self.assertIn(video, radar.upload_candidates())

    def test_overlap_is_scoped_to_the_same_channel_and_tab(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            old_video, other_tab_video = "aaaaaaaaaaa", "bbbbbbbbbbb"
            state.write_text(json.dumps({"version": 1, "seen": {old_video: "", other_tab_video: ""},
                "channels": {channel: channel}, "tab_observed": {"videos": {channel: [old_video]},
                    "shorts": {channel: [other_tab_video]}}}))
            ego = SimpleNamespace(run=lambda *_args, **_kwargs: {"verified": True, "results": [
                {"type": "video", "title": "Visible video", "url": "https://www.youtube.com/watch?v=" + other_tab_video}]})
            result = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertTrue(result["ok"])
            self.assertEqual(result["coverage_warnings"][0]["code"], "no_visible_overlap")
            saved = json.loads(state.read_text())
            self.assertEqual(saved["tab_observed"]["videos"][channel], [other_tab_video])
            self.assertEqual(saved["tab_observed"]["shorts"][channel], [other_tab_video])

    def test_unavailable_shorts_tab_falls_back_to_videos_without_faking_shorts_coverage(self):
        from backend.core import PanelError
        channel, video = "UC" + "A" * 22, "abcdefghijk"
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root, state = Path(tmp), Path(tmp) / "state.json"
            state.write_text(json.dumps({"version": 1, "seen": {video: ""}, "channels": {channel: channel},
                "upload_tab_index": 1, "tab_observed": {"videos": {channel: [video]}}}))
            def read(_action, args, *, root):
                if args.get("tab") == "shorts":
                    raise PanelError("ego_channel_tab_unavailable", "Not visibly selected", 409)
                return {"verified": True, "results": [{"type": "video", "title": "Existing video",
                    "url": "https://www.youtube.com/watch?v=" + video}]}
            result = CRON._run_youtube_uploads_locked(root, radar, state, SimpleNamespace(run=read), rotate_tabs=True)
            saved = json.loads(state.read_text())
            self.assertTrue(result["ok"])
            self.assertEqual(result["new_alerts"], 0)
            self.assertEqual(result["coverage_warnings"][0]["code"], "channel_tab_unavailable")
            self.assertEqual(saved["tab_observed"]["videos"][channel], [video])
            self.assertNotIn("shorts", saved["tab_observed"])
            self.assertNotIn("shorts", saved["tab_checked_at"])
            self.assertEqual(saved["upload_tab_index"], 2)

    def test_unavailable_tab_does_not_hide_fallback_failure(self):
        from backend.core import PanelError
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root, state = Path(tmp), Path(tmp) / "state.json"
            state.write_text(json.dumps({"version": 1, "seen": {}, "channels": {}, "upload_tab_index": 1}))
            def read(_action, args, *, root):
                raise PanelError("ego_channel_tab_unavailable" if args.get("tab") else "ego_timeout", "Unavailable", 409)
            result = CRON._run_youtube_uploads_locked(root, radar, state, SimpleNamespace(run=read), rotate_tabs=True)
            self.assertFalse(result["ok"])
            self.assertTrue(result["paused"])
            self.assertEqual(result["error"], "ego_timeout")

    def test_old_state_reports_unknown_overlap_instead_of_guessing(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            video = "aaaaaaaaaaa"
            state.write_text(json.dumps({"version": 1, "seen": {video: ""}, "channels": {channel: channel}}))
            ego = SimpleNamespace(run=lambda *_args, **_kwargs: {"verified": True, "results": [
                {"type": "video", "title": "Existing video", "url": "https://www.youtube.com/watch?v=" + video}]})
            result = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertEqual(result["coverage_warnings"][0]["code"], "overlap_unknown")
            self.assertEqual(result["new_alerts"], 0)

    def test_rotating_upload_scan_seeds_each_channel_before_alerting_new_uploads(self):
        channels = ["UC" + f"{number:022d}" for number in range(5)]
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True} for channel in channels},
            "mutes": [{"kind": "video", "key": "n0000000003", "active": True}], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            new_round = False
            def read(_action, args, *, root):
                number = int(args['target'][-2:])
                old, video_id = f'v{number:010d}', f'n{number:010d}'
                rows = [{'type': 'video', 'title': 'Earlier visible item',
                         'url': 'https://www.youtube.com/watch?v=' + old}]
                if new_round:
                    rows.insert(0, {"type": "video", "id": video_id, "metadata": "1 hour ago",
                        "title": "Upload", "url": f"https://www.youtube.com/watch?v={video_id}"})
                return {"verified": True, "results": rows}
            notes = []
            ctx = SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True}))
            with mock.patch.object(CRON, "UPLOAD_SCAN_TABS", ("videos",)), \
                    mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                    mock.patch("backend.youtube_ego.run", side_effect=read):
                CRON.run_lane("youtube_uploads", ctx, root=root)  # first four tracked channels
                CRON.run_lane("youtube_uploads", ctx, root=root)  # the fifth channel is seeded separately
                state_path = root / 'data/personal-crew-radar/youtube-upload-state.json'
                saved = json.loads(state_path.read_text())
                saved['channel_checked_at'] = {c: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat() for c in channels}
                state_path.write_text(json.dumps(saved))
                new_round = True
                third = CRON.run_lane("youtube_uploads", ctx, root=root)  # a new upload is muted in Radar
                fourth = CRON.run_lane("youtube_uploads", ctx, root=root)  # next unmuted upload alerts
                self.assertEqual(third['status'], 'success', third)
                self.assertEqual(fourth['status'], 'success', fourth)
            self.assertEqual([status for _items, status in radar.upload_calls], ["reviewed", "reviewed", "new", "new"])
            self.assertEqual(len(notes), 2)
            self.assertIn("n0000000004", ' '.join(notes))
            self.assertNotIn("n0000000003", ' '.join(notes))

    def test_upload_rotation_seeds_each_format_then_alerts_only_new_items(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        visits = {tab: 0 for tab in ("videos", "shorts", "streams")}
        def read(_action, args, *, root):
            tab = args.get("tab", "videos")
            visits[tab] += 1
            prefix = {"videos": "v", "shorts": "s", "streams": "l"}[tab]
            video = prefix + f"{min(visits[tab], 2):010d}"
            rows = [{"type": "video", "title": tab, "metadata": "1 hour ago",
                     "url": "https://www.youtube.com/watch?v=" + video}]
            if visits[tab] > 1:
                rows.append({'type': 'video', 'title': 'Earlier item',
                             'url': 'https://www.youtube.com/watch?v=' + prefix + '0000000001'})
            return {"verified": True, "results": rows}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch("backend.youtube_ego.run", side_effect=read):
                results = [CRON._run_youtube_uploads(root, radar) for _ in range(3)]
                path = root / 'data/personal-crew-radar/youtube-upload-state.json'
                saved = json.loads(path.read_text()); old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat()
                saved['channel_checked_at'][channel] = old
                for tab in ('shorts', 'streams'):
                    saved['tab_checked_at'][tab][channel] = old
                path.write_text(json.dumps(saved))
                results.extend(CRON._run_youtube_uploads(root, radar) for _ in range(6))
            self.assertEqual([result["tab"] for result in results], ["videos", "shorts", "streams"] * 3)
            self.assertEqual([status for _items, status in radar.upload_calls], ["reviewed"] * 3 + ["new"] * 3)
            self.assertEqual(len(radar.pending_upload_alerts()), 3)
            state = json.loads((root / "data/personal-crew-radar/youtube-upload-state.json").read_text())
            self.assertEqual(set(state["tab_checked_at"]), {"shorts", "streams"})
            self.assertEqual(state["upload_tab_index"], 0)
            self.assertEqual(CRON._manual_review_result(results[1])["tab"], "shorts")

    def test_failed_format_rotates_without_establishing_its_baseline(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        def read(_action, args, *, root):
            tab = args.get("tab", "videos")
            if tab == "shorts":
                return {"verified": True, "results": []}
            video = "v0000000001" if tab == "videos" else "l0000000001"
            return {"verified": True, "results": [{"type": "video", "title": tab,
                    "url": "https://www.youtube.com/watch?v=" + video}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch("backend.youtube_ego.run", side_effect=read):
                results = [CRON._run_youtube_uploads(root, radar) for _ in range(3)]
            self.assertEqual([r["tab"] for r in results], ["videos", "shorts", "streams"])
            self.assertEqual(results[1]["error"], "ego_youtube_reads_failed")
            state = json.loads((root / "data/personal-crew-radar/youtube-upload-state.json").read_text())
            self.assertNotIn("shorts", state["tab_channels"])
            self.assertEqual(state["upload_tab_index"], 0)

    def test_upload_batch_stops_on_handoff_and_resumes_at_that_channel(self):
        from backend.core import PanelError
        channels = ["UC" + f"{number:022d}" for number in range(3)]
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True} for channel in channels}, "mutes": [], "filters": []}})
        calls = []
        def interrupted(_action, args, *, root):
            target = args["target"]
            calls.append(target)
            if target == channels[1]:
                raise PanelError("ego_handoff_required", "Please review the open page.", 409)
            return {"verified": True, "results": [{"type": "video", "title": "Visible",
                    "url": "https://www.youtube.com/watch?v=aaaaaaaaaaa"}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            first = CRON._run_youtube_uploads_locked(root, radar, state, SimpleNamespace(run=interrupted), rotate_tabs=True)
            self.assertEqual(calls, channels[:2])
            self.assertEqual(first["error"], "ego_handoff_required")
            self.assertTrue(first["paused"])
            saved = json.loads(state.read_text())
            self.assertEqual(saved["tab_cursors"]["videos"], 1)
            self.assertEqual(saved.get("upload_tab_index", 0), 0)
            self.assertEqual(list(saved["channels"]), [channels[0]])
            resumed = []
            def read(_action, args, *, root):
                resumed.append(args["target"])
                return {"verified": True, "results": [{"type": "video", "title": "Visible",
                        "url": "https://www.youtube.com/watch?v=bbbbbbbbbbb"}]}
            second = CRON._run_youtube_uploads_locked(root, radar, state, SimpleNamespace(run=read), rotate_tabs=True)
            self.assertTrue(second["ok"])
            self.assertEqual(resumed[0], channels[1])
            self.assertEqual(len(radar.upload_rows), 2)

    def test_first_handoff_does_not_advance_or_create_scan_state(self):
        from backend.core import PanelError
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {"tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            ego = SimpleNamespace(run=mock.Mock(side_effect=PanelError("ego_handoff_pending", "Review the page.", 409)))
            result = CRON._run_youtube_uploads_locked(root, radar, state, ego, rotate_tabs=True)
            self.assertEqual(result["error"], "ego_handoff_pending")
            self.assertTrue(result["paused"])
            self.assertFalse(state.exists())
            ego.run.assert_called_once()

    def test_failed_batch_rotates_without_marking_channels_seen(self):
        channels = ["UC" + f"{number:022d}" for number in range(5)]
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True} for channel in channels}, "mutes": [], "filters": []}})
        calls = []
        def read(_action, args, *, root):
            calls.append(args["target"])
            if args["target"] != channels[4]:
                raise RuntimeError("fixture unavailable")
            return {"verified": True, "results": [{"type": "video", "title": "Visible", "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            ego = SimpleNamespace(run=read)
            first = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertFalse(first["ok"])
            saved = json.loads(state.read_text())
            self.assertEqual(saved["personal_crew_channel_cursor"], 4)
            self.assertEqual(saved["seen"], {})
            self.assertEqual(saved["channels"], {})
            second = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertIn(channels[4], calls)
            self.assertEqual(second["scanned_channels"], 1)
            saved = json.loads(state.read_text())
            self.assertEqual(saved["channels"], {channels[4]: channels[4]})
            self.assertEqual(saved["personal_crew_channel_cursor"], 3)

    def test_handle_without_channel_id_scans_and_records_alerts(self):
        from backend.radar import Radar
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            radar = Radar(root)
            handle = "@examplechannel"
            radar.tracking(handle, True, "Example")
            state = root / "data/personal-crew-radar/youtube-upload-state.json"
            state.parent.mkdir(parents=True, exist_ok=True)
            counter = iter(("abcdefghijk", "lmnopqrstuv"))
            def read(_action, args, *, root):
                self.assertEqual(args["target"], handle)
                video_id = next(counter)
                rows = [{"type": "video", "title": "Upload", "metadata": "1 hour ago", "url": f"https://www.youtube.com/watch?v={video_id}"}]
                if video_id == 'lmnopqrstuv':
                    rows.append({'type': 'video', 'title': 'Earlier item', 'url': 'https://www.youtube.com/watch?v=abcdefghijk'})
                return {"verified": True, "results": rows}
            ego = SimpleNamespace(run=read)
            first = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            saved = json.loads(state.read_text())
            saved['channel_checked_at'][handle] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat()
            state.write_text(json.dumps(saved))
            second = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertTrue(first["ok"])
            self.assertTrue(second["ok"])
            self.assertEqual(second["new_alerts"], 1)
            self.assertEqual(radar.pending_upload_alerts()[0]["channel_id"], handle)
            radar.mute("channel", handle, "Example", "Muted")
            self.assertEqual(radar.pending_upload_alerts(), [])

    def test_handle_first_scan_then_resolved_id_keeps_new_upload_alerts(self):
        from backend.radar import Radar
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            radar = Radar(root)
            handle, channel = "@examplechannel", "UC" + "A" * 22
            radar.tracking(handle, True, "Example")
            state = root / "data/personal-crew-radar/youtube-upload-state.json"
            state.parent.mkdir(parents=True, exist_ok=True)
            ids = iter(("abcdefghijk", "lmnopqrstuv"))
            def read(_action, args, *, root):
                video_id = next(ids)
                rows = [{"type": "video", "title": "Upload", "metadata": "1 hour ago", "url": f"https://www.youtube.com/watch?v={video_id}"}]
                if video_id == 'lmnopqrstuv':
                    rows.append({'type': 'video', 'title': 'Earlier item', 'url': 'https://www.youtube.com/watch?v=abcdefghijk'})
                return {"verified": True, "results": rows}
            ego = SimpleNamespace(run=read)
            self.assertTrue(CRON._run_youtube_uploads_locked(root, radar, state, ego)["ok"])
            saved = json.loads(state.read_text())
            saved['channel_checked_at'][handle] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat()
            state.write_text(json.dumps(saved))
            alias_file = root / "data/briefing/youtube-channels.json"
            alias_file.parent.mkdir(parents=True)
            alias_file.write_text(json.dumps({"channels": [{"handle": handle, "channel_id": channel}]}))
            second = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertTrue(second["ok"])
            self.assertEqual(second["new_alerts"], 1)
            self.assertEqual(radar.pending_upload_alerts()[0]["channel_id"], channel)

    def test_handle_alias_without_prior_overlap_records_candidate(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "data/personal-crew-radar/youtube-upload-state.json"
            state.parent.mkdir(parents=True)
            state.write_text(json.dumps({"version": 1, "seen": {"oldvideo": "old"},
                "channels": {channel: "@examplechannel"}}), encoding="utf-8")
            def read(_action, args, *, root):
                self.assertEqual(args["target"], channel)
                return {"verified": True, "results": [{"type": "video", "id": "abcdefghijk",
                    "title": "New upload", "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}
            with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                    mock.patch("backend.youtube_ego.run", side_effect=read):
                result = CRON.run_lane("youtube_uploads", root=root)
            self.assertEqual(radar.upload_calls[0][1], "candidate")
            self.assertEqual(result["new_alerts"], 0)

    def test_scanner_accepts_the_intentionally_empty_first_run_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "first-run.pending"
            path.write_bytes(b"")
            state = SCAN._load_state(path)
            self.assertEqual(state["seen"], {})
            self.assertEqual(state["channels"], {})
            saved = Path(tmp) / "saved.json"
            SCAN._save_state(saved, state)
            self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
            linked = Path(tmp) / "linked.json"
            linked.symlink_to(saved)
            with self.assertRaises(ValueError):
                SCAN._load_state(linked)

    def test_transcript_draft_runs_after_upload_notification_and_does_not_fail_lane(self):
        radar = FakeRadar(Path("/app"))
        radar.upload_rows["abcdefghijk"] = {"video_id": "abcdefghijk", "title": "Video", "status": "new", "notification_status": "pending"}
        radar.transcript_index = lambda: [{"video_id": "abcdefghijk", "language": "en", "provenance": "user_supplied", "draft_summary": None}]
        events = []
        panel = SimpleNamespace(radar_transcript_summarize=lambda video, lang: events.append("summary") or {"draft_coverage": "full"})
        result_data = {"ok": True, "new_alerts": 1, "new_items": [{"video_id": "abcdefghijk", "title": "Video"}],
                       "observed_video_ids": ["abcdefghijk"]}
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value=result_data), \
                mock.patch("backend.panel.Panel", return_value=panel):
            result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda _msg: (events.append("notify") or {"ok": True})), root=Path("/app"))
        self.assertEqual(events, ["notify", "summary"])
        self.assertEqual(result["transcript_processing"]["status"], "drafted")
        self.assertEqual(result["status"], "success")
        self.assertEqual(CRON._manual_review_result(result)["transcript_processing"]["coverage"], "full")
        panel.radar_transcript_summarize = mock.Mock(side_effect=RuntimeError("model unavailable"))
        events.clear()
        radar.upload_rows["abcdefghijk"]["notification_status"] = "pending"
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value=result_data), \
                mock.patch("backend.panel.Panel", return_value=panel):
            result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda _msg: (events.append("notify") or {"ok": True})), root=Path("/app"))
        self.assertEqual(events, ["notify"])
        self.assertEqual(result["transcript_processing"]["status"], "unavailable")
        self.assertEqual(result["status"], "success")

    def test_scheduled_transcript_work_only_uses_matching_eligible_saved_text(self):
        radar = SimpleNamespace(transcript_index=lambda: [
            {"video_id": "abcdefghijk", "language": "en", "provenance": "unauthorized"},
            {"video_id": "abcdefghijk", "language": "und", "provenance": "youtube_visible_review"},
            {"video_id": "abcdefghijk", "language": "es", "provenance": "authorized", "draft_summary": "done"},
            {"video_id": "lmnopqrstuv", "language": "en", "provenance": "user_supplied"}])
        panel = mock.Mock()
        result = CRON._process_uploaded_transcript_drafts(Path("/app"), radar, ["abcdefghijk"], panel_factory=panel)
        self.assertEqual(result["status"], "none_available")
        panel.assert_not_called()

    def test_upload_notification_builds_a_safe_watch_url_from_video_id(self):
        radar = FakeRadar(Path("/app"))
        radar.upload_rows["abcdefghijk"] = {"video_id": "abcdefghijk", "title": "A Short", "status": "new", "notification_status": "pending"}
        notes = []
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value={"ok": True, "new_alerts": 1,
                    "new_items": [{"video_id": "abcdefghijk", "title": "A Short", "url": "shorts"}],
                    "note": "1 alertable upload"}):
            result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True})), root=Path("/app"))
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(notes), 1)
        self.assertIn("https://www.youtube.com/watch?v=abcdefghijk", notes[0])
        self.assertIn("possible recent uploads", notes[0])
        self.assertIn("Check the visible upload date", notes[0])

    def test_notification_acknowledges_only_links_actually_sent(self):
        radar = FakeRadar(Path("/app"))
        items = [{"video_id": f"v{i:010d}", "title": f"Video {i}"} for i in range(10)]
        for item in items:
            radar.upload_rows[item["video_id"]] = {**item, "status": "new", "notification_status": "pending"}
        notes = []
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value={"ok": True, "new_alerts": 10, "new_items": items}):
            CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True})), root=Path("/app"))
        self.assertEqual(len(notes), 1)
        self.assertEqual(len(radar.pending_upload_alerts()), 2)
        self.assertNotIn(items[8]["video_id"], notes[0])
        self.assertEqual({row["video_id"] for row in radar.pending_upload_alerts()}, {item["video_id"] for item in items[8:]})

    def test_direct_upload_runs_serialize_scan_delivery_and_acknowledgement(self):
        import concurrent.futures
        import threading
        radar = FakeRadar(Path("/app"))
        radar.upload_rows["abcdefghijk"] = {"video_id": "abcdefghijk", "title": "Pending",
            "status": "new", "notification_status": "pending"}
        first_delivery = threading.Event()
        release_delivery = threading.Event()
        second_scan = threading.Event()
        scans, messages = [], []
        def scan(_root, _radar):
            scans.append(True)
            if len(scans) > 1:
                second_scan.set()
            pending = radar.pending_upload_alerts()
            return {"ok": True, "new_alerts": len(pending), "new_items": pending}
        def notify(message):
            messages.append(message)
            first_delivery.set()
            if not release_delivery.wait(3):
                raise RuntimeError("fixture delivery did not resume")
            return {"ok": True}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", side_effect=scan), \
                concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            root = Path(tmp)
            ctx = SimpleNamespace(notify=notify)
            first = pool.submit(CRON.run_lane, "youtube_uploads", ctx, root=root, record_job=False)
            self.assertTrue(first_delivery.wait(2))
            second = pool.submit(CRON.run_lane, "youtube_uploads", ctx, root=root, record_job=False)
            try:
                self.assertFalse(second_scan.wait(0.2), "second scan ran before the first delivery was acknowledged")
            finally:
                release_delivery.set()
            self.assertTrue(first.result(timeout=3)["ok"])
            self.assertTrue(second.result(timeout=3)["ok"])
        self.assertEqual(len(messages), 1)
        self.assertEqual(radar.pending_upload_alerts(), [])

    def test_scan_failure_still_delivers_pending_outbox(self):
        radar = FakeRadar(Path("/app"))
        radar.upload_rows["abcdefghijk"] = {"video_id": "abcdefghijk", "title": "Pending", "status": "new", "notification_status": "pending"}
        notes = []
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value={"ok": False, "error": "scan_failed"}):
            result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True})), root=Path("/app"))
        self.assertEqual(result["status"], "failed")
        self.assertIn("abcdefghijk", notes[0])
        self.assertEqual(radar.pending_upload_alerts(), [])

    def test_paused_outbox_full_still_delivers_and_acknowledges_existing_alerts(self):
        radar = FakeRadar(Path("/app"))
        video = "abcdefghijk"
        radar.upload_rows[video] = {"video_id": video, "title": "Pending upload", "status": "new", "notification_status": "pending"}
        notes = []
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value={
                    "ok": False, "paused": True, "error": "upload_outbox_full", "new_alerts": 1,
                    "new_items": [{"video_id": video, "title": "Pending upload"}], "note": "Outbox full"}), \
                mock.patch.object(radar, "mark_upload_alerts_notified", wraps=radar.mark_upload_alerts_notified) as ack:
            result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True})), root=Path("/app"))
        self.assertEqual(result["status"], "paused")
        self.assertEqual(len(notes), 1)
        self.assertIn(video, notes[0])
        ack.assert_called_once_with([video], attempt="fixture-attempt")
        self.assertEqual(radar.runs[0][1], "paused")

    def test_notification_delivery_failure_needs_review_and_fails_lane(self):
        radar = FakeRadar(Path("/app"))
        video = "abcdefghijk"
        radar.upload_rows[video] = {"video_id": video, "title": "Pending", "status": "new", "notification_status": "pending"}
        scan = {"ok": True, "new_alerts": 1, "new_items": [{"video_id": video, "title": "Pending"}]}
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value=scan), \
                mock.patch.object(radar, "mark_upload_alerts_notified", wraps=radar.mark_upload_alerts_notified) as ack:
            result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda _message: False), root=Path("/app"))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "upload_notification_failed")
        self.assertEqual(radar.pending_upload_alerts(), [])
        self.assertEqual(radar.upload_rows[video]["notification_status"], "uncertain")
        ack.assert_not_called()
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value=scan):
            manual = CRON.run_lane("youtube_uploads", None, root=Path("/app"))
        self.assertEqual(manual["status"], "success")
        self.assertEqual(len(radar.pending_upload_alerts()), 0)
        self.assertEqual(radar.upload_rows[video]["notification_status"], "uncertain")

    def test_upload_notification_ack_failure_fails_the_lane_instead_of_silently_replaying(self):
        radar = FakeRadar(Path("/app"))
        radar.upload_rows["abcdefghijk"] = {"video_id": "abcdefghijk", "title": "Pending upload", "status": "new", "notification_status": "pending"}
        notes = []
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                mock.patch.object(CRON, "_run_youtube_uploads", return_value={
                    "ok": True, "new_alerts": 1,
                    "new_items": [{"video_id": "abcdefghijk", "title": "Pending upload"}], "note": "New upload"}), \
                mock.patch.object(radar, "mark_upload_alerts_notified", side_effect=OSError("fixture ack failure")):
            result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True})), root=Path("/app"))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "upload_notification_ack_failed")
        self.assertEqual(radar.runs[0][1], "failed")
        self.assertEqual(len(notes), 2)  # alert plus lane warning

    def test_interrupted_ack_never_replays_until_explicit_retry(self):
        from backend.radar import Radar
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            radar = Radar(root)
            video = "abcdefghijk"
            radar.record_upload_alerts([{"video_id": video, "title": "Pending"}])
            messages = []
            ctx = SimpleNamespace(notify=lambda message: messages.append(message) or {"ok": True})
            def scan(_root, instance):
                pending = instance.pending_upload_alerts()
                return {"ok": True, "new_alerts": len(pending), "new_items": pending}
            with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                    mock.patch.object(CRON, "_run_youtube_uploads", side_effect=scan):
                with mock.patch.object(radar, "mark_upload_alerts_notified", side_effect=OSError("interrupted")):
                    first = CRON.run_lane("youtube_uploads", ctx, root=root, record_job=False)
                second = CRON.run_lane("youtube_uploads", ctx, root=root, record_job=False)
                self.assertEqual(first["error"], "upload_notification_ack_failed")
                self.assertTrue(second["ok"])
                self.assertEqual(sum("📺" in message for message in messages), 1)
                radar.review_upload_alert(video, "notification_retry")
                third = CRON.run_lane("youtube_uploads", ctx, root=root, record_job=False)
            self.assertTrue(third["ok"])
            self.assertEqual(sum("📺" in message for message in messages), 2)
            self.assertEqual(radar.pending_upload_alerts(), [])

    def test_upload_staging_closes_descriptor_when_fdopen_fails(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            opened = []
            real_open, real_close = os.open, os.close

            def observe_open(*args, **kwargs):
                fd = real_open(*args, **kwargs)
                opened.append(fd)
                return fd

            with mock.patch.object(CRON.os, "open", side_effect=observe_open), \
                    mock.patch.object(CRON.os, "fdopen", side_effect=OSError("fixture fdopen failure")), \
                    mock.patch.object(CRON.os, "close", wraps=real_close) as close, \
                    mock.patch("backend.youtube_ego.run", return_value={"verified": True, "results": [
                        {"type": "video", "id": "abcdefghijk", "title": "Upload",
                         "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}):
                result = CRON._run_youtube_uploads(root, radar)
            self.assertEqual(result["error"], "youtube_state_unavailable")
            self.assertEqual(len(opened), 1)
            close.assert_called_once_with(opened[0])

    def test_upload_staging_does_not_double_close_when_writer_fails(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            opened = []
            real_open, real_close = os.open, os.close

            def observe_open(*args, **kwargs):
                fd = real_open(*args, **kwargs)
                opened.append(fd)
                return fd

            class BrokenWriter:
                def __init__(self, fd):
                    self.fd = fd

                def __enter__(self):
                    return self

                def write(self, _value):
                    raise OSError("fixture write failure")

                def __exit__(self, *_exc):
                    os.close(self.fd)

            with mock.patch.object(CRON.os, "open", side_effect=observe_open), \
                    mock.patch.object(CRON.os, "fdopen", side_effect=lambda fd, *_args, **_kwargs: BrokenWriter(fd)), \
                    mock.patch.object(CRON.os, "close", wraps=real_close) as close, \
                    mock.patch("backend.youtube_ego.run", return_value={"verified": True, "results": [
                        {"type": "video", "id": "abcdefghijk", "title": "Upload",
                         "url": "https://www.youtube.com/watch?v=abcdefghijk"}]}):
                result = CRON._run_youtube_uploads(root, radar)
            self.assertEqual(result["error"], "youtube_state_unavailable")
            self.assertEqual(len(opened), 1)
            close.assert_called_once_with(opened[0])
            self.assertEqual(list(root.glob("data/personal-crew-radar/youtube-upload-state.json.*.pending")), [])

    def test_pending_upload_outbox_recovers_when_scanner_state_commit_fails(self):
        channel = "UC" + "A" * 22
        video = "abcdefghijk"
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            saved_state = root / "data/personal-crew-radar/youtube-upload-state.json"
            saved_state.parent.mkdir(parents=True)
            original = json.dumps({"version": 1, "seen": {"oldvideo000": "old"}, "channels": {channel: channel},
                "channel_checked_at": {channel: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=6)).isoformat()},
                "tab_observed": {"videos": {channel: ["oldvideo000"]}}})
            saved_state.write_text(original, encoding="utf-8")

            visible = {"verified": True, "results": [{"type": "video", "id": video, "metadata": "1 hour ago",
                "title": "New upload", "url": "https://www.youtube.com/watch?v=" + video},
                {"type": "video", "title": "Earlier item", "url": "https://www.youtube.com/watch?v=oldvideo000"}]}

            with mock.patch("backend.youtube_ego.run", return_value=visible), \
                    mock.patch.object(CRON, "_write_private_json", side_effect=OSError("simulated disk failure")):
                failed = CRON._run_youtube_uploads(root, radar)
            self.assertEqual(failed["error"], "youtube_state_unavailable")
            self.assertEqual(saved_state.read_text(encoding="utf-8"), original)
            self.assertEqual([row["video_id"] for row in radar.pending_upload_alerts()], [video])

            notes = []
            with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())), \
                    mock.patch("backend.youtube_ego.run", return_value=visible), \
                    mock.patch.object(CRON, "_write_private_json", wraps=CRON._write_private_json):
                result = CRON.run_lane("youtube_uploads", SimpleNamespace(notify=lambda message: (notes.append(message) or {"ok": True})), root=root)
            self.assertEqual(result["status"], "success")
            self.assertEqual(result["new_alerts"], 1)
            self.assertIn("https://www.youtube.com/watch?v=" + video, notes[0])
            self.assertEqual(radar.pending_upload_alerts(), [])

    def test_upload_scan_pauses_without_committing_when_alert_outbox_is_full(self):
        from backend.core import PanelError
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "data/personal-crew-radar/youtube-upload-state.json"
            state.parent.mkdir(parents=True)
            original = json.dumps({"version": 1, "seen": {"old": "date"}, "channels": {channel: channel}}) + "\n"
            state.write_text(original, encoding="utf-8")
            rows = [{"type": "video", "id": f"{i:011d}", "title": "Upload",
                     "url": f"https://www.youtube.com/watch?v={i:011d}"} for i in range(5)]
            with mock.patch("backend.youtube_ego.run", return_value={"verified": True, "results": rows}), \
                    mock.patch.object(radar, "record_upload_alerts",
                        side_effect=PanelError("upload_outbox_full", "Review pending uploads first.")):
                result = CRON._run_youtube_uploads(root, radar)
            self.assertEqual(result["error"], "upload_outbox_full")
            self.assertTrue(result["paused"])
            self.assertEqual(state.read_text(encoding="utf-8"), original)
            self.assertFalse(list(state.parent.glob("*.pending")))
            self.assertFalse(hasattr(radar, "initial_upload_status"))

    def test_initial_upload_scan_preserves_error_and_retries_when_seed_save_fails(self):
        from backend.core import PanelError
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {
            "tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        rows = [{"type": "video", "title": "Upload", "url": "https://www.youtube.com/watch?v=abcdefghijk"}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "data/personal-crew-radar/youtube-upload-state.json"
            with mock.patch("backend.youtube_ego.run", return_value={"verified": True, "results": rows}), \
                    mock.patch.object(radar, "record_upload_alerts", side_effect=PanelError("upload_outbox_full", "Full")):
                failed = CRON._run_youtube_uploads(root, radar)
            self.assertEqual(failed["error"], "upload_outbox_full")
            self.assertTrue(failed["paused"])
            self.assertFalse(state.exists())
            with mock.patch("backend.youtube_ego.run", return_value={"verified": True, "results": rows}):
                retried = CRON._run_youtube_uploads(root, radar)
            self.assertTrue(retried["ok"])
            self.assertEqual(radar.upload_calls[0][1], "reviewed")
            self.assertEqual(radar.pending_upload_alerts(), [])

    def test_upload_scan_does_not_advance_for_invalid_video_links(self):
        channel = "UC" + "A" * 22
        radar = FakeRadar(Path("/app"), state={"youtube": {"tracked": {channel: {"tracked": True}}, "mutes": [], "filters": []}})
        ego = SimpleNamespace(run=mock.Mock(return_value={"verified": True, "results": [
            {"type": "video", "url": "https://evil.example/watch?v=abcdefghijk", "title": "Wrong host"},
            {"type": "video", "url": "https://www.youtube.com/watch?v=short", "title": "Invalid"}]}))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            result = CRON._run_youtube_uploads_locked(root, radar, state, ego)
            self.assertFalse(result["ok"])
            self.assertEqual(result["error"], "ego_youtube_reads_failed")
            self.assertFalse(state.exists())
            self.assertEqual(radar.upload_calls, [])

    def test_channel_discovery_rejects_unverified_results(self):
        radar = FakeRadar(Path("/app"), state={"youtube": {"tracked": {}, "mutes": [], "filters": [
            {"name": "AI", "filters": {"query": "AI", "type": "channel"}}]}})
        ego = SimpleNamespace(run=mock.Mock(return_value={"verified": False, "results": [{"id": "UC" + "A" * 22}]}))
        result = CRON._run_channel_discovery(radar, ego)
        self.assertFalse(result["ok"])
        self.assertEqual(result["errors"][0]["code"], "ego_read_unverified")
        self.assertEqual(radar.discoveries, [])

    def test_channel_discovery_runs_only_saved_channel_filters_and_records_results(self):
        radar = FakeRadar(Path("/app"), state={"youtube": {"tracked": {}, "mutes": [], "filters": [
            {"id": "1", "name": "Applied AI", "filters": {"query": "applied AI", "type": "channel", "order": "relevance"}},
            {"id": "2", "name": "Video filter", "filters": {"query": "AI", "type": "video"}},
        ]}})
        api = SimpleNamespace(run=mock.Mock(return_value={"verified": True, "results": [{"id": "UC" + "A" * 22}], "incomplete": True}))
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, api)):
            result = CRON.run_lane("channel_discovery", root=Path("/tmp/radar-cron-fixture"))
        self.assertEqual(api.run.call_count, 1)
        self.assertEqual(api.run.call_args.args[0], "search")
        self.assertEqual(api.run.call_args.args[1]["type"], "channel")
        rows, name, topic = radar.discoveries[0]
        self.assertEqual(name, "Applied AI")
        self.assertEqual(topic, "")
        self.assertTrue(rows[0]["incomplete"])
        self.assertEqual(result["status"], "success")

    def test_channel_discovery_stops_on_handoff_after_preserving_prior_results(self):
        from backend.core import PanelError
        radar = FakeRadar(Path("/app"), state={"youtube": {"tracked": {}, "mutes": [], "filters": [
            {"id": str(i), "name": f"Filter {i}", "filters": {"query": f"query {i}", "type": "channel"}}
            for i in range(3)]}})
        ego = SimpleNamespace(run=mock.Mock(side_effect=[{"verified": True, "results": [{"id": "@example"}]},
            PanelError("ego_handoff_required", "Review the open page.", 409)]))
        result = CRON._run_channel_discovery(radar, ego)
        self.assertTrue(result["paused"])
        self.assertEqual(result["error"], "ego_handoff_required")
        self.assertEqual(ego.run.call_count, 2)
        self.assertEqual(len(radar.discoveries), 1)

    def test_channel_discovery_keeps_running_after_one_filter_fails(self):
        radar = FakeRadar(Path("/app"), state={"youtube": {"tracked": {}, "mutes": [], "filters": [
            {"id": "1", "name": "First", "filters": {"query": "first", "type": "channel"}},
            {"id": "2", "name": "Second", "filters": {"query": "second", "type": "channel"}},
        ]}})
        api = SimpleNamespace(run=mock.Mock(side_effect=[RuntimeError("one filter failed"), {"verified": True, "results": [], "incomplete": False}]))
        with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, api)):
            result = CRON.run_lane("channel_discovery", root=Path("/tmp/radar-filter-fixture"))
        self.assertEqual(api.run.call_count, 2)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(result["errors"][0]["filter"], "First")

    def test_channel_discovery_preflight_failure_stops_and_reports_failure(self):
        from backend.core import PanelError
        radar = FakeRadar(Path('/app'), state={'youtube': {'tracked': {}, 'mutes': [], 'filters': [
            {'name': f'Filter {i}', 'filters': {'query': f'query {i}', 'type': 'channel'}} for i in range(3)]}})
        ego = SimpleNamespace(run=mock.Mock(side_effect=PanelError('ego_router_conflict', 'Repair managed links.', 409)))
        result = CRON._run_channel_discovery(radar, ego)
        self.assertFalse(result['ok'])
        self.assertFalse(result['paused'])
        self.assertEqual(result['error'], 'ego_router_conflict')
        self.assertEqual(result['errors'][0]['message'], 'Repair managed links.')
        self.assertEqual(ego.run.call_count, 1)

    def test_upload_preflight_failure_stops_without_advancing_cursor(self):
        from backend.core import PanelError
        channels = ['UC' + letter * 22 for letter in ('A', 'B')]
        radar = FakeRadar(Path('/app'), state={'youtube': {'tracked': {c: {'tracked': True} for c in channels},
                                                            'mutes': [], 'filters': []}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / 'state.json'
            initial = {'version': 1, 'seen': {}, 'channels': {}, 'upload_tab_index': 0}
            state.write_text(json.dumps(initial))
            ego = SimpleNamespace(run=mock.Mock(side_effect=PanelError('ego_router_conflict', 'Repair managed links.', 409)))
            result = CRON._run_youtube_uploads_locked(root, radar, state, ego, rotate_tabs=True)
            self.assertFalse(result['ok'])
            self.assertFalse(result['paused'])
            self.assertEqual(result['error'], 'ego_router_conflict')
            self.assertEqual(ego.run.call_count, 1)
            self.assertEqual(json.loads(state.read_text()), initial)

    def test_networking_lane_pauses_without_a_curated_public_source_queue(self):
        radar = FakeRadar(Path("/app"))
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())):
                result = CRON.run_lane("networking", root=Path(tmp))
        self.assertEqual(result["status"], "paused")
        self.assertEqual(result["error"], "public_candidate_source_not_configured")
        self.assertEqual(radar.runs[0][1], "paused")

    def test_networking_marks_incomplete_local_enrichment_in_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data/personal-crew-radar"
            data.mkdir(parents=True)
            (data / "networking-goals.json").write_text("{}")
            candidate = {"name": "Fixture", "source_url": "https://example.org/fixture"}
            module = SimpleNamespace(load_config=lambda _: {"sources": [{"enabled": True}]},
                collect=lambda *args, **kwargs: {"candidates": [candidate], "runs": [], "failed_sources": 0,
                    "enrichment": {"status": "partial", "summary_status": "summary_some_summaries_unavailable"}})
            with mock.patch.dict(sys.modules, {"networking_discover": module}):
                result = CRON._run_networking(root, FakeRadar(root))
            self.assertTrue(result["ok"])
            self.assertTrue(result["partial"])
            self.assertIn("enrichment was incomplete", result["note"])
            self.assertEqual(CRON._manual_review_result(result)["enrichment"]["summary_status"],
                             "summary_some_summaries_unavailable")

    def test_networking_inbox_larger_than_six_is_processed_across_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inbox = root / "data/personal-crew-radar/networking-inbox.json"
            inbox.parent.mkdir(parents=True)
            rows = [{"name": f"Person {i}", "category": "applied_ai_peer",
                "mini_bio": "Public contributor.", "fit": "Matches the saved goal.", "starter": "Ask a question.",
                "source_url": f"https://example.org/person-{i}"} for i in range(9)]
            inbox.write_text(json.dumps(rows), encoding="utf-8")
            radar = FakeRadar(root)
            with mock.patch.object(CRON, "_load_backend", return_value=(lambda _root: radar, object())):
                first = CRON.run_lane("networking", root=root)
                self.assertEqual(len(json.loads(inbox.read_text(encoding="utf-8"))), 3)
                second = CRON.run_lane("networking", root=root)
            self.assertEqual(first["status"], "success")
            self.assertEqual(first["count"], 6)
            self.assertEqual(second["count"], 3)
            self.assertFalse(inbox.exists())
            self.assertEqual(len(list(inbox.parent.glob("networking-inbox.processed.*.json"))), 1)

    def test_networking_inbox_skips_known_prefix_to_fill_remaining_weekly_slots(self):
        from backend.radar import Radar
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            radar = Radar(root)
            rows = [{"name": f"Person {i}", "category": "applied_ai_peer",
                     "mini_bio": "Public contributor.", "fit": "Matches the saved goal.", "starter": "Ask a question.",
                     "source_url": f"https://example.org/person-{i}"} for i in range(8)]
            radar.import_people(rows[:6])
            radar._mutate(lambda doc: [row.update(week="2000-01-03") for row in doc["people"]["candidates"]])
            inbox = root / "data/personal-crew-radar/networking-inbox.json"
            inbox.write_text(json.dumps(rows), encoding="utf-8")
            result = CRON._consume_networking_inbox(inbox, rows, radar, radar.networking_context())
            self.assertEqual(result["count"], 2)
            self.assertEqual(result["queued"], 0)
            self.assertFalse(inbox.exists())
            self.assertEqual(radar.networking_context()["weekly_count"], 2)

    def test_unknown_lane_fails_before_loading_account_or_backends(self):
        with mock.patch.object(CRON, "_load_backend", side_effect=AssertionError("must not load")):
            with self.assertRaises(ValueError):
                CRON.run_lane("anything", root=Path("/tmp"))

    def test_repeated_youtube_upload_scan_does_not_duplicate_alert_items(self):
        channel = "UC" + "A" * 22
        item = SimpleNamespace(raw={"video_id": "abcdefghijk", "channel_id": channel,
            "published_at": "2026-11-28T08:00:00Z", "highlights": []},
            source_ref="https://www.youtube.com/watch?v=abcdefghijk", title="New talk", links=[])
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "youtube-state.json"
            with mock.patch.object(SCAN, "resolve_channel_id", return_value=channel), \
                    mock.patch.object(SCAN, "fetch_youtube_live", new=AsyncMock(return_value=[item])):
                first = asyncio.run(SCAN._scan([channel], limit=5, transcripts=False, transcript_limit=0,
                                               state_path=state))
                second = asyncio.run(SCAN._scan([channel], limit=5, transcripts=False, transcript_limit=0,
                                                state_path=state))
        self.assertTrue(first["first_run"])
        self.assertEqual(first["new"], 1)
        self.assertFalse(second["first_run"])
        self.assertEqual(second["new"], 0)


if __name__ == "__main__":
    unittest.main()
