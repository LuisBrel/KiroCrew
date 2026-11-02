"""The search envelope, the run clock, and resuming without losing work."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
CLI = SCRIPTS / "trip.py"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import limits, workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class EnvelopeTests(unittest.TestCase):
    def test_inside_the_envelope_is_silent(self) -> None:
        problems = limits.envelope_problems(
            {"window_candidates": ["a"]},
            {"alternatives": [1, 2]},
            {"stops": [1, 2], "legs": [{"mode": "rail"}]},
        )
        self.assertEqual(problems, [])

    def test_too_many_stops_is_refused(self) -> None:
        problems = limits.envelope_problems({}, {}, {"stops": [1] * 7, "legs": []})
        self.assertTrue(any("stops exceeds" in p for p in problems))

    def test_a_long_route_can_declare_up_to_eight_bases(self) -> None:
        request = {"parameters": {"max_overnight_bases": 8}}
        problems = limits.envelope_problems(request, {}, {"stops": [1] * 8, "legs": []})
        self.assertEqual(problems, [])
        problems = limits.envelope_problems(request, {}, {"stops": [1] * 9, "legs": []})
        self.assertTrue(any("stops exceeds" in p for p in problems))

    def test_too_many_alternatives_and_modes_are_refused(self) -> None:
        problems = limits.envelope_problems(
            {},
            {"alternatives": [1] * 5},
            {"stops": [], "legs": [{"mode": m} for m in ("air", "rail", "coach", "ferry")]},
        )
        self.assertTrue(any("alternatives exceeds" in p for p in problems))
        self.assertTrue(any("transport modes exceeds" in p for p in problems))

    def test_lodging_candidates_per_stop_are_capped(self) -> None:
        problems = limits.envelope_problems({"lodging_candidates": {"Tokyo": [1] * 6}}, {}, {})
        self.assertTrue(any("lodging candidates for Tokyo" in p for p in problems))

    def test_a_plan_over_the_envelope_fails_the_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            data = workspace.load(SLUG)
            data["skeleton"]["stops"] = list(data["skeleton"]["stops"]) + [
                {"place": f"Extra {i}", "nights": 2, "arrival_day_light": True} for i in range(5)
            ]
            workspace.write(SLUG, "skeleton.json", data["skeleton"])
            result = workspace.check(SLUG)
            self.assertFalse(result["ok"])
            self.assertTrue(any("stops exceeds" in e for e in result["errors"]))


class ClockTests(unittest.TestCase):
    def test_a_start_stamp_in_the_future_does_not_produce_a_negative_clock(self) -> None:
        start = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
        result = limits.clock(start, limit_minutes=60)
        self.assertEqual(result["elapsed_minutes"], 0.0)
        self.assertIn("future", result["note"])

    def test_over_the_limit_reports_the_remaining_stages(self) -> None:
        start = (datetime.now(UTC) - timedelta(minutes=90)).isoformat()
        result = limits.clock(start, limit_minutes=60, stages_done=["intake", "profile"])
        self.assertTrue(result["over_limit"])
        self.assertEqual(result["stages_done"], ["intake", "profile"])
        self.assertNotIn("intake", result["stages_remaining"])
        self.assertIn("present", result["stages_remaining"])

    def test_a_missing_stamp_says_the_clock_cannot_judge(self) -> None:
        result = limits.clock(None)
        self.assertFalse(result["over_limit"])
        self.assertIn("cannot judge", result["note"])

    def test_a_stamp_in_the_future_does_not_claim_a_run_overran(self) -> None:
        """It used to report `over_limit: true` with `elapsed: 0.0` — and `clock` wrote a
        PARTIAL.md saying the run stopped at its limit, contradicting its own JSON."""
        ahead = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
        result = limits.clock(ahead, limit_minutes=-10_000)
        self.assertEqual(result["elapsed_minutes"], 0.0)
        self.assertFalse(result["over_limit"])
        self.assertIn("future", result["note"])

    def test_init_stamps_the_run_so_the_clock_has_a_start(self) -> None:
        """Nothing used to write `created_at`, so the declared limit could never bite."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}

            def run(*args: str) -> subprocess.CompletedProcess:
                return subprocess.run([sys.executable, "-B", str(CLI), *args],
                                      capture_output=True, text=True, env=env, cwd=str(APP))

            request_path = root / "fresh-trip.json"
            request_path.write_text(json.dumps({
                "slug": "fresh-trip", "departure": "Barcelona",
                "date_kind": "fixed", "date_start": "2027-05-10", "date_end": "2027-05-17",
                "party": [{"label": "adult 1"}],
                "budget": {"amount": 2000, "currency": "EUR", "basis": "per_person"},
                "destination_kind": "fixed", "destination": "Portugal",
                "route_shape": "single_base", "vibe": "balanced",
            }), encoding="utf-8")
            self.assertEqual(run("init", "fresh-trip", "--file", str(request_path)).returncode, 0)
            request = json.loads((root / "data" / "trips" / "fresh-trip" / "request.json").read_text(encoding="utf-8"))
            self.assertTrue(request.get("created_at"), "init must stamp the run")
            clocked = run("clock", "fresh-trip")
            self.assertEqual(clocked.returncode, 0, clocked.stdout + clocked.stderr)
            payload = json.loads(clocked.stdout)
            self.assertEqual(payload["started_at"], request["created_at"])
            self.assertFalse(payload["over_limit"])

    def test_a_real_run_past_its_limit_writes_the_labelled_partial_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}

            def run(*args: str) -> subprocess.CompletedProcess:
                return subprocess.run([sys.executable, "-B", str(CLI), *args],
                                      capture_output=True, text=True, env=env, cwd=str(APP))

            request_seed = root / "slow-trip.json"
            request_seed.write_text(json.dumps({
                "slug": "slow-trip", "departure": "Barcelona",
                "date_kind": "fixed", "date_start": "2027-05-10", "date_end": "2027-05-17",
                "party": [{"label": "adult 1"}],
                "budget": {"amount": 2000, "currency": "EUR", "basis": "per_person"},
                "destination_kind": "fixed", "destination": "Portugal",
                "route_shape": "single_base", "vibe": "balanced",
            }), encoding="utf-8")
            self.assertEqual(run("init", "slow-trip", "--file", str(request_seed)).returncode, 0)
            request_path = root / "data" / "trips" / "slow-trip" / "request.json"
            request = json.loads(request_path.read_text(encoding="utf-8"))
            # The clock measures the run's window, which is `run_started_at`.
            request["run_started_at"] = (datetime.now(UTC) - timedelta(minutes=90)).replace(microsecond=0).isoformat()
            request_path.write_text(json.dumps(request), encoding="utf-8")

            clocked = run("clock", "slow-trip")
            self.assertEqual(clocked.returncode, 1, clocked.stdout + clocked.stderr)
            payload = json.loads(clocked.stdout)
            self.assertTrue(payload["over_limit"])
            partial = root / "data" / "trips" / "slow-trip" / "PARTIAL.md"
            self.assertTrue(partial.is_file(), "an over-limit run must leave a labelled partial plan")
            self.assertIn("labelled partial plan", partial.read_text(encoding="utf-8"))

    def test_a_new_run_starts_a_fresh_window_and_keeps_the_old_partial(self) -> None:
        """A resumed run used to measure from the trip's first minute and be told it had
        overrun: a complete plan was advertised as a stopped partial one."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}

            def run(*args: str) -> subprocess.CompletedProcess:
                return subprocess.run([sys.executable, "-B", str(CLI), *args],
                                      capture_output=True, text=True, env=env, cwd=str(APP))

            request_path = root / "data" / "trips" / SLUG / "request.json"
            request = json.loads(request_path.read_text(encoding="utf-8"))
            request["run_started_at"] = (datetime.now(UTC) - timedelta(minutes=90)).replace(microsecond=0).isoformat()
            request_path.write_text(json.dumps(request), encoding="utf-8")
            stale = run("clock", SLUG)
            self.assertEqual(stale.returncode, 1)
            partial = root / "data" / "trips" / SLUG / "PARTIAL.md"
            self.assertTrue(partial.is_file())

            fresh = run("clock", SLUG, "--new-run")
            self.assertEqual(fresh.returncode, 0, fresh.stdout + fresh.stderr)
            payload = json.loads(fresh.stdout)
            self.assertFalse(payload["over_limit"], "a new run has its own window")
            self.assertLessEqual(payload["elapsed_minutes"], 1.0)
            self.assertFalse(partial.is_file(), "the old record is moved aside, not left as this run's")
            kept = sorted((root / "data" / "trips" / SLUG).glob("PARTIAL-*.md"))
            self.assertEqual(len(kept), 1, "the previous partial plan is kept under a dated name")
            self.assertIn("PARTIAL-", payload["previous_partial_kept"])

    def test_the_checker_says_a_partial_record_is_in_the_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            (root / "data" / "trips" / SLUG / "PARTIAL.md").write_text("stopped at its limit\n", encoding="utf-8")
            result = workspace.check(SLUG)
            self.assertTrue(result["ok"], "a stale record is news, not a failure")
            self.assertTrue(any("PARTIAL.md is in the workspace" in w for w in result["warnings"]))

    def test_the_partial_plan_names_what_finished_and_what_did_not(self) -> None:
        start = (datetime.now(UTC) - timedelta(minutes=90)).isoformat()
        result = limits.clock(start, limit_minutes=60, stages_done=["intake"])
        text = limits.partial_plan(SLUG, result)
        self.assertIn("labelled partial plan", text)
        self.assertIn("Stages finished: intake", text)
        self.assertIn("Stages not reached:", text)
        self.assertIn("present", text)

    def test_the_cli_writes_the_partial_plan_when_over(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}

            def run(*args: str) -> subprocess.CompletedProcess:
                return subprocess.run([sys.executable, "-B", str(CLI), *args],
                                      capture_output=True, text=True, env=env, cwd=str(APP))

            advanced = run("advance", SLUG, "--stage", "intake")
            self.assertEqual(advanced.returncode, 0, advanced.stdout + advanced.stderr)
            self.assertIn("intake", json.loads(advanced.stdout)["stages_done"])
            self.assertNotIn("intake", json.loads(advanced.stdout)["stages_remaining"])
            request_path = root / "data" / "trips" / SLUG / "request.json"
            request = json.loads(request_path.read_text(encoding="utf-8"))
            request["run_started_at"] = (datetime.now(UTC) - timedelta(minutes=2)).replace(microsecond=0).isoformat()
            request_path.write_text(json.dumps(request), encoding="utf-8")
            clocked = run("clock", SLUG, "--limit-minutes", "1")
            self.assertEqual(clocked.returncode, 1, clocked.stdout + clocked.stderr)
            payload = json.loads(clocked.stdout)
            self.assertTrue(payload["over_limit"])
            self.assertTrue((root / payload["partial_plan"]).is_file())


class ResumeTests(unittest.TestCase):
    def test_a_resumed_run_does_not_duplicate_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            first = workspace.check(SLUG)
            before = len(workspace.load(SLUG)["evidence"].all())
            tripfix.build(root, SLUG)
            after = len(workspace.load(SLUG)["evidence"].all())
            self.assertEqual(after, before, "a resume must not duplicate the citation spine")
            self.assertEqual(first["counts"]["evidence"], workspace.check(SLUG)["counts"]["evidence"])

    def test_cached_cards_survive_a_resume(self) -> None:
        from tripdesk import cards
        from tripdesk.paths import cards_dir

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            cache = cards_dir(SLUG)
            pages = [{"id": "p", "url": "https://example.org/p", "text": "<title>x</title><p>one</p>"}]
            first = cards.classify_pages(pages, cache_dir=cache)
            second = cards.classify_pages(pages, cache_dir=cache)
            self.assertFalse(first[0].card.cache_hit)
            self.assertTrue(second[0].card.cache_hit)


if __name__ == "__main__":
    unittest.main(verbosity=2)
