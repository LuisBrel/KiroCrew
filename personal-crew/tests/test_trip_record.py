"""Recording evidence from the command line — including the price the owner read."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
CLI = SCRIPTS / "trip.py"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class RecordTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"),
                    "PYTHONDONTWRITEBYTECODE": "1"}
        self.before = len(workspace.load(SLUG)["evidence"].all())

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(CLI), *args],
                              capture_output=True, text=True, env=self.env, cwd=str(APP))

    def records(self) -> list[dict]:
        return workspace.load(SLUG)["evidence"].all()

    def test_a_plain_fact_is_recorded_with_a_url_and_a_date(self) -> None:
        result = self.run_cli("record", SLUG, "--claim", "Easter Sunday 2027 falls on 28 March",
                              "--url", "https://example.org/holidays", "--kind", "official-doc",
                              "--retrieved-at", "2026-10-15T20:00:00+00:00")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["kind"], "official-doc")
        self.assertFalse(payload["has_price"])
        self.assertEqual(len(self.records()), self.before + 1)
        self.assertEqual(self.records()[-1]["url"], "https://example.org/holidays")

    def test_the_price_the_owner_read_is_recorded_as_owner_read(self) -> None:
        result = self.run_cli(
            "record", SLUG,
            # A fact the fixture does not already carry: re-recording the same claim from
            # the same URL for the same amount on the same day is one line, by rule (the
            # case below), so this test would otherwise be asserting against the fixture's.
            "--claim", "the member fare the owner read in their own browser, logged in",
            "--url", "https://example.org/owner-looked-here-today",
            "--kind", "owner-read",
            "--price-amount", "1198", "--price-currency", "EUR",
            "--price-as-of", "2026-10-15T20:00:00+00:00",
            "--price-terms", "member rate, changeable",
            "--price-includes", "taxes,1 bag",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        record = self.records()[-1]
        self.assertEqual(record["kind"], "owner-read")
        self.assertEqual(record["price"]["amount"], 1198.0)
        self.assertEqual(record["price"]["currency"], "EUR")
        self.assertEqual(record["price"]["total_included"], ["taxes", "1 bag"])

    def test_the_same_fact_read_twice_the_same_day_is_one_line(self) -> None:
        args = ("record", SLUG, "--claim", "a fare two readers would both see",
                "--url", "https://example.org/twice", "--price-amount", "50",
                "--price-currency", "EUR", "--price-as-of", "2026-10-15T09:00:00+00:00",
                "--price-includes", "taxes")
        self.assertEqual(self.run_cli(*args).returncode, 0)
        after_first = len(self.records())
        later = list(args)
        later[later.index("2026-10-15T09:00:00+00:00")] = "2026-10-15T21:00:00+00:00"
        self.assertEqual(self.run_cli(*later).returncode, 0)
        self.assertEqual(len(self.records()), after_first, "the same fact the same day is one line")
        # A different amount is a different fact, and does get its own line.
        changed = list(args)
        changed[changed.index("50")] = "60"
        self.assertEqual(self.run_cli(*changed).returncode, 0)
        self.assertEqual(len(self.records()), after_first + 1)

    def test_a_price_without_a_date_is_refused_before_anything_is_written(self) -> None:
        result = self.run_cli("record", SLUG, "--claim", "a fare", "--url", "https://example.org/f",
                              "--price-amount", "100", "--price-currency", "EUR",
                              "--price-includes", "taxes")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--price-as-of", result.stderr)
        self.assertEqual(len(self.records()), self.before, "nothing may be written on a refusal")

    def test_a_price_with_no_statement_of_what_it_covers_is_refused(self) -> None:
        result = self.run_cli("record", SLUG, "--claim", "a fare", "--url", "https://example.org/f",
                              "--price-amount", "100", "--price-currency", "EUR",
                              "--price-as-of", "2026-10-15")
        self.assertEqual(result.returncode, 2)
        self.assertIn("what it includes", result.stderr)

    def test_a_blocked_read_can_never_carry_a_price(self) -> None:
        result = self.run_cli("record", SLUG, "--claim", "the room price", "--url", "https://example.org/b",
                              "--status", "blocked", "--price-amount", "120", "--price-currency", "EUR",
                              "--price-as-of", "2026-10-15", "--price-includes", "one night")
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot carry a price", json.loads(result.stdout)["error"])
        self.assertEqual(len(self.records()), self.before)

    def test_a_claim_with_no_source_at_all_is_refused(self) -> None:
        result = self.run_cli("record", SLUG, "--claim", "somewhere nice")
        self.assertEqual(result.returncode, 1)
        self.assertIn("citable", json.loads(result.stdout)["error"])
        self.assertEqual(len(self.records()), self.before)

    def test_a_recorded_line_is_citable_by_the_plan(self) -> None:
        result = self.run_cli("record", SLUG, "--claim", "a rule that matters",
                              "--url", "https://example.org/rule")
        rid = json.loads(result.stdout)["id"]
        self.assertIn(rid, {r["id"] for r in self.records()})
        self.assertEqual(self.run_cli("sources", SLUG).returncode, 0)

    def test_record_accepts_valid_from_and_valid_to(self) -> None:
        result = self.run_cli(
            "record", SLUG,
            "--claim", "Holiday season fare schedule",
            "--url", "https://example.org/fares/holiday",
            "--kind", "official-doc",
            "--valid-from", "2027-03-01",
            "--valid-to", "2027-04-15",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        record = self.records()[-1]
        self.assertEqual(record["valid_from"], "2027-03-01")
        self.assertEqual(record["valid_to"], "2027-04-15")


if __name__ == "__main__":
    unittest.main(verbosity=2)
