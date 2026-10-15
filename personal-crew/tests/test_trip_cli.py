"""`trip.py` as the skill actually calls it: a real process, real exit codes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CLI = APP / "skills" / "trip-planner" / "scripts" / "trip.py"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-B", str(CLI), *args],
            capture_output=True,
            text=True,
            env=self.env,
            cwd=str(APP),
        )

    def test_init_creates_a_workspace_and_reports_the_directory(self) -> None:
        result = self.run_cli("init", "trip-one", "--destination", "Portugal", "--country", "PT")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(Path(payload["dir"]).is_dir())
        self.assertEqual(self.run_cli("status", "trip-one").returncode, 0)

    def test_a_complete_fixture_passes_the_gate(self) -> None:
        tripfix.build(self.root)
        result = self.run_cli("check", SLUG)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["counts"]["days"], 4)

    def test_a_broken_workspace_fails_the_gate_with_a_named_reason(self) -> None:
        tripfix.build(self.root)
        tripfix.drop_weather_alternate(self.root, SLUG, 0)
        result = self.run_cli("check", SLUG)
        self.assertEqual(result.returncode, 1)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(any("no weather alternate" in e for e in payload["errors"]))

    def test_sources_lists_every_url_and_marks_the_blocked_read(self) -> None:
        tripfix.build(self.root)
        result = self.run_cli("sources", SLUG)
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertGreaterEqual(payload["count"], 4)
        self.assertTrue(payload["blocked"])
        self.assertTrue(all(u.startswith("https://") for u in payload["urls"]))

    def test_passmath_refuses_an_undated_price_and_explains_why(self) -> None:
        tripfix.build(self.root)
        offers = self.root / "offers.json"
        offers.write_text(
            json.dumps(
                {
                    "legs": [
                        {"id": "l1", "from": "A", "to": "B", "price": {"amount": 100, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}}
                    ],
                    "offers": [{"name": "pass", "price": {"amount": 80, "currency": "EUR", "source": "rail"}, "covers": ["l1"]}],
                }
            ),
            encoding="utf-8",
        )
        result = self.run_cli("passmath", SLUG, "--offers", str(offers))
        self.assertEqual(result.returncode, 1)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["ok"])
        self.assertIn("as_of", payload["error"])

    def test_passmath_gives_a_verdict_when_every_price_is_dated(self) -> None:
        tripfix.build(self.root)
        offers = self.root / "offers.json"
        offers.write_text(
            json.dumps(
                {
                    "legs": [
                        {"id": "l1", "from": "A", "to": "B", "price": {"amount": 120, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}},
                        {"id": "l2", "from": "B", "to": "C", "price": {"amount": 110, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}},
                    ],
                    "offers": [
                        {"name": "7-day pass", "price": {"amount": 200, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}, "covers": ["l1", "l2"]}
                    ],
                }
            ),
            encoding="utf-8",
        )
        result = self.run_cli("passmath", SLUG, "--offers", str(offers))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["verdict"], "pass wins")

    def test_rules_reports_a_gap_on_an_uncovered_date(self) -> None:
        tripfix.build(self.root)
        payload = self.root / "rules.json"
        payload.write_text(
            json.dumps(
                {
                    "dates": ["2026-12-31"],
                    "rules": {"xx.entry": [{"value": "new rule", "source": "authority", "valid_from": "2027-01-01", "valid_to": None}]},
                }
            ),
            encoding="utf-8",
        )
        result = self.run_cli("rules", SLUG, "--rules", str(payload))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["gaps"], {"xx.entry": ["2026-12-31"]})

    def test_export_copies_the_workspace_out(self) -> None:
        tripfix.build(self.root)
        target = self.root / "exported"
        result = self.run_cli("export", SLUG, "--to", str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((target / SLUG / "plan.json").is_file())

    def test_an_unknown_category_is_a_usage_error_not_a_crash(self) -> None:
        tripfix.build(self.root)
        result = self.run_cli("profile", "set", SLUG, "--category", "nonsense", "--value", "x", "--source", "y")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown category", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
