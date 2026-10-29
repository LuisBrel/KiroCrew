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
