"""Offline tests for the dashboard's on-demand brief runner."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from backend.brief_runner import BriefRunner, current_slot
from backend.core import PanelError
from backend.radar import Radar
from backend.status import brief_detail


class FakeProcess:
    pid = 424242

    def __init__(self):
        self.returncode = None

    def poll(self):
        return self.returncode


class BriefRunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "scripts").mkdir()
        (self.root / "scripts/personal_python.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        run = self.root / "skills/briefing/scripts/run_brief.py"
        run.parent.mkdir(parents=True)
        run.write_text("# fixture\n", encoding="utf-8")
        cron = self.root / "crons/personal_crew_radar.py"
        cron.parent.mkdir(parents=True)
        cron.write_text("# fixture\n", encoding="utf-8")
        self.runner = BriefRunner(self.root)
        self.proc = FakeProcess()

    def tearDown(self):
        if self.runner._timer:
            self.runner._timer.cancel()
        self.tmp.cleanup()

    @staticmethod
    def _popen(_args, **kwargs):
        kwargs["stdout"].write(b"briefing FAILED: runtime unavailable\n")
        kwargs["stdout"].flush()
        return FakeProcess()

    def test_slot_is_derived_from_local_hour(self):
        self.assertEqual(current_slot(datetime(2026, 1, 1, 8, tzinfo=timezone.utc)), "morning")
        self.assertEqual(current_slot(datetime(2026, 1, 1, 14, tzinfo=timezone.utc)), "afternoon")
        self.assertEqual(current_slot(datetime(2026, 1, 1, 21, tzinfo=timezone.utc)), "night")

    def test_personal_crew_research_report_appears_in_brief_history(self):
        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        rel = f"data/briefs/{day}-personal-crew-radar.json"
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "slot": "Personal Crew Radar", "generated_at": datetime.now(timezone.utc).isoformat(),
            "brief": {"news": [{"title": "Public research item", "summary": "Grounded source text.",
                                  "source_ref": "https://example.org/paper"}]},
        }), encoding="utf-8")
        self.assertIn(rel, [row["file"] for row in Radar(self.root).research()["briefs"]])
        detail = brief_detail(self.root, rel)
        self.assertTrue(detail["available"])
        self.assertEqual(detail["slot"], "Personal Crew Radar")

    def test_only_published_uncorrected_unique_radar_reports_enter_history(self):
        day = datetime.now().astimezone().strftime('%Y-%m-%d')
        folder = self.root / 'data/briefs'
        folder.mkdir(parents=True, exist_ok=True)
        good_id, pending_id, corrected_id, wrong_id = (c * 32 for c in 'abcd')
        def write(ident, status, warnings=(), declared=None):
            path = folder / f'{day}-personal-crew-radar-{ident}.json'
            path.write_text(json.dumps({'slot': 'Personal Crew Radar', 'run_id': declared or ident,
                'publication': {'status': status}, 'generated_at': datetime.now(timezone.utc).isoformat(),
                'brief': {'warnings': list(warnings), 'news': [{'title': 'Source', 'why': 'Exact source text.',
                    'why_source': 'model', 'why_kind': 'source_excerpt'}]}}), encoding='utf-8')
            return path.relative_to(self.root).as_posix()
        good = write(good_id, 'published')
        pending = write(pending_id, 'not_published')
        corrected = write(corrected_id, 'published', ['manual_correction:removed'])
        mismatched = write(wrong_id, 'published', declared='e' * 32)
        found = [row['file'] for row in Radar(self.root).research()['briefs']]
        self.assertIn(good, found)
        self.assertTrue(all(path not in found for path in (pending, corrected, mismatched)))
        story = brief_detail(self.root, good)['stories'][0]
        self.assertEqual((story['why_source'], story['why_kind']), ('model', 'source_excerpt'))

    def test_start_is_serialized_and_completion_finds_the_new_brief(self):
        with (
            mock.patch("backend.brief_runner.subprocess.Popen", return_value=self.proc),
            mock.patch.object(self.runner, "_process_identity", return_value="proc-token"),
        ):
            started = self.runner.start("morning")
        self.assertEqual((started["status"], started["slot"], started["pid"]), ("running", "morning", 424242))
        self.assertTrue(self.runner.log_path.is_file())
        with (
            mock.patch.object(self.runner, "_pid_alive", return_value=True),
            mock.patch.object(self.runner, "_process_matches", return_value=True),
        ):
            with self.assertRaises(PanelError) as cm:
                self.runner.start("afternoon")
        self.assertEqual(cm.exception.code, "run_in_progress")

        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        brief = self.root / f"data/briefs/{day}-morning.json"
        brief.parent.mkdir(parents=True)
        brief.write_text(json.dumps({
            "slot": "morning", "generated_at": datetime.now(timezone.utc).isoformat(), "brief": {"news": []},
        }), encoding="utf-8")
        self.proc.returncode = 0
        finished = self.runner.status()
        self.assertEqual(finished["status"], "completed")
        self.assertEqual(finished["brief_file"], f"data/briefs/{day}-morning.json")

    def test_radar_refresh_runs_reviewed_lane_and_uses_its_exact_receipt(self):
        with (mock.patch("backend.brief_runner.subprocess.Popen", return_value=self.proc) as popen,
              mock.patch.object(self.runner, "_process_identity", return_value="proc-token")):
            started = self.runner.start("radar-research")
        self.assertEqual((started["status"], started["slot"], started["mode"]),
                         ("running", "Personal Crew Radar", "radar_research"))
        command = popen.call_args.args[0]
        self.assertEqual(command[1:], [str(self.root / "crons/personal_crew_radar.py"),
                                      "--lane", "research", "--scheduled"])
        self.assertEqual(popen.call_args.kwargs["env"]["PERSONAL_CREW_APP_ROOT"], str(self.root))
        self.assertEqual(popen.call_args.kwargs["env"]["RUN_LIVE"], "0")
        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        run_id = 'a' * 32
        rel = f"data/briefs/{day}-personal-crew-radar-{run_id}.json"
        report = self.root / rel
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps({"slot": "Personal Crew Radar", "run_id": run_id,
                                      "publication": {"status": "published"},
                                      "generated_at": datetime.now(timezone.utc).isoformat(),
                                      "brief": {"news": []}}), encoding="utf-8")
        self.runner.log_path.write_text(json.dumps({"schema_version": 1, "lane": "research", "status": "success", "ok": True,
                                                     "file": rel}) + "\n", encoding="utf-8")
        self.proc.returncode = 0
        finished = self.runner.status()
        self.assertEqual((finished["status"], finished["brief_file"]), ("completed", rel))

    def test_radar_refresh_cannot_claim_an_unrelated_fresh_report(self):
        with (mock.patch("backend.brief_runner.subprocess.Popen", return_value=self.proc),
              mock.patch.object(self.runner, "_process_identity", return_value="proc-token")):
            self.runner.start("radar-research")
        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        other_id, missing_id = 'b' * 32, 'c' * 32
        report = self.root / f"data/briefs/{day}-personal-crew-radar-{other_id}.json"
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps({"slot": "Personal Crew Radar", "run_id": other_id,
                                      "publication": {"status": "published"},
                                      "generated_at": datetime.now(timezone.utc).isoformat(),
                                      "brief": {"news": []}}), encoding="utf-8")
        self.runner.log_path.write_text(json.dumps({"schema_version": 1, "lane": "research", "status": "success", "ok": True,
            "file": f"data/briefs/{day}-personal-crew-radar-{missing_id}.json"}) + "\n", encoding="utf-8")
        self.proc.returncode = 0
        finished = self.runner.status()
        self.assertEqual(finished["status"], "failed")
        self.assertIsNone(finished["brief_file"])

    def test_runtime_refusal_is_reported_with_tail(self):
        with (
            mock.patch("backend.brief_runner.subprocess.Popen", side_effect=self._popen),
            mock.patch.object(self.runner, "_process_identity", return_value="proc-token"),
        ):
            self.runner.start("night")
        self.runner._proc.returncode = 78
        failed = self.runner.status()
        self.assertEqual(failed["status"], "failed")
        self.assertIn("runtime is not ready", failed["message"])
        self.assertIn("runtime unavailable", failed["log_tail"])

    def test_missing_process_is_recovered_from_a_new_brief(self):
        with (
            mock.patch("backend.brief_runner.subprocess.Popen", return_value=self.proc),
            mock.patch.object(self.runner, "_process_identity", return_value="proc-token"),
        ):
            self.runner.start("afternoon")
        self.runner._proc = None
        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        brief = self.root / f"data/briefs/{day}-afternoon.json"
        brief.parent.mkdir(parents=True)
        brief.write_text(json.dumps({
            "slot": "afternoon", "generated_at": datetime.now(timezone.utc).isoformat(), "brief": {"news": []},
        }), encoding="utf-8")
        with mock.patch.object(self.runner, "_pid_alive", return_value=False):
            recovered = self.runner.status()
        self.assertEqual(recovered["status"], "completed")
        self.assertIn("gateway was restarting", recovered["message"])

    def test_recovery_does_not_accept_a_brief_for_another_slot(self):
        with (
            mock.patch("backend.brief_runner.subprocess.Popen", return_value=self.proc),
            mock.patch.object(self.runner, "_process_identity", return_value="proc-token"),
        ):
            self.runner.start("afternoon")
        self.runner._proc = None
        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        brief = self.root / f"data/briefs/{day}-night.json"
        brief.parent.mkdir(parents=True)
        brief.write_text(json.dumps({
            "slot": "night", "generated_at": datetime.now(timezone.utc).isoformat(), "brief": {"news": []},
        }), encoding="utf-8")
        with mock.patch.object(self.runner, "_pid_alive", return_value=False):
            recovered = self.runner.status()
        self.assertEqual(recovered["status"], "failed")
        self.assertIn("saved no new brief", recovered["message"])

    def test_recovery_rejects_a_touched_old_brief_in_the_same_slot(self):
        with (
            mock.patch("backend.brief_runner.subprocess.Popen", return_value=self.proc),
            mock.patch.object(self.runner, "_process_identity", return_value="proc-token"),
        ):
            self.runner.start("morning")
        self.runner._proc = None
        brief = self.root / "data/briefs/2026-10-01-morning.json"
        brief.parent.mkdir(parents=True)
        brief.write_text(json.dumps({
            "slot": "morning", "generated_at": "2026-10-01T08:00:00+02:00", "brief": {"news": []},
        }), encoding="utf-8")
        with mock.patch.object(self.runner, "_pid_alive", return_value=False):
            recovered = self.runner.status()
        self.assertEqual(recovered["status"], "failed")
        self.assertIn("saved no new brief", recovered["message"])

    def test_recovery_does_not_claim_a_report_written_days_after_an_abandoned_run(self):
        started = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        self.runner._write({
            "status": "running", "slot": "morning", "started_at": started,
            "finished_at": None, "pid": 424242, "process_identity": "old-process",
            "exit_code": None, "brief_file": None,
        })
        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        brief = self.root / f"data/briefs/{day}-morning.json"
        brief.parent.mkdir(parents=True)
        brief.write_text(json.dumps({
            "slot": "morning", "generated_at": datetime.now(timezone.utc).isoformat(),
            "brief": {"news": []},
        }), encoding="utf-8")
        with mock.patch.object(self.runner, "_pid_alive", return_value=False):
            recovered = self.runner.status()
        self.assertEqual(recovered["status"], "failed")
        self.assertIsNone(recovered.get("brief_file"))
        self.assertIn("saved no new brief", recovered["message"])

    def test_overdue_process_is_not_reported_as_running_after_restart(self):
        old = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        self.runner._write({
            "status": "running", "slot": "night", "started_at": old,
            "finished_at": None, "pid": 424242, "process_identity": "Thu Oct 29 18:00:00 2026",
            "exit_code": None, "brief_file": None,
        })
        with (
            mock.patch.object(self.runner, "_pid_alive", return_value=True),
            mock.patch.object(self.runner, "_process_matches", return_value=True),
            mock.patch("backend.brief_runner.os.killpg") as killpg,
        ):
            recovered = self.runner.status()
        self.assertEqual(recovered["status"], "failed")
        self.assertIn("60-minute safety limit", recovered["message"])
        killpg.assert_called_once_with(424242, 15)

    def test_overdue_process_with_a_stale_pid_identity_is_not_killed(self):
        old = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        self.runner._write({
            "status": "running", "slot": "night", "started_at": old,
            "finished_at": None, "pid": 424242, "process_identity": "old-token",
            "exit_code": None, "brief_file": None,
        })
        with (
            mock.patch.object(self.runner, "_pid_alive", return_value=True),
            mock.patch.object(self.runner, "_process_matches", return_value=False),
            mock.patch("backend.brief_runner.os.killpg") as killpg,
        ):
            recovered = self.runner.status()
        self.assertEqual(recovered["status"], "failed")
        self.assertIn("could not be verified", recovered["message"])
        killpg.assert_not_called()

    def test_bad_slot_never_starts_a_process(self):
        with mock.patch("backend.brief_runner.subprocess.Popen") as popen:
            with self.assertRaises(PanelError) as cm:
                self.runner.start("whenever")
        self.assertEqual(cm.exception.code, "bad_slot")
        popen.assert_not_called()

    def test_an_interrupted_start_is_not_left_running(self):
        self.runner._write({
            "status": "starting", "slot": "morning", "started_at": "2026-10-29T17:00:00+00:00",
            "finished_at": None, "pid": None, "exit_code": None, "brief_file": None,
        })
        recovered = self.runner.status()
        self.assertEqual(recovered["status"], "failed")
        self.assertIn("saved no new brief", recovered["message"])

    def test_state_is_private_and_json(self):
        with (
            mock.patch("backend.brief_runner.subprocess.Popen", return_value=self.proc),
            mock.patch.object(self.runner, "_process_identity", return_value="proc-token"),
        ):
            self.runner.start("morning")
        state = json.loads(self.runner.state_path.read_text(encoding="utf-8"))
        self.assertEqual(state["status"], "running")
        self.assertIn("process_identity", state)
        self.assertEqual(self.runner.state_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.runner.log_path.stat().st_mode & 0o777, 0o600)

    def test_log_read_refuses_a_symlink(self):
        outside = self.root / "outside.log"
        outside.write_text("not the runner log", encoding="utf-8")
        self.runner.log_path.parent.mkdir(parents=True)
        try:
            self.runner.log_path.symlink_to(outside)
        except OSError:
            self.skipTest("this host cannot create symlinks")
        with self.assertRaises(PanelError):
            self.runner._tail()


if __name__ == "__main__":
    unittest.main()
