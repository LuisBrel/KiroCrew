"""Ranking the shortlist, and recording the choice with its reason."""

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
from tripdesk import compare, workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


def alt(ident: str, amount: float, terms: str = "refundable") -> dict:
    return {
        "id": ident, "summary": f"option {ident}",
        "total": {"price": {"amount": amount, "currency": "EUR", "as_of": "2026-10-15",
                            "terms": terms, "total_included": ["flight", "lodging"]}},
        "evidence": ["src_0001"],
    }


class RankTests(unittest.TestCase):
    def test_the_cheapest_comes_first_with_the_same_figures_for_everyone(self) -> None:
        ranking = compare.rank([alt("a", 3000), alt("b", 2400)], party=2, nights=6)
        self.assertEqual([row["id"] for row in ranking["rows"]], ["b", "a"])
        self.assertEqual(ranking["rows"][0]["per_person"], 1200.0)
        self.assertEqual(ranking["rows"][0]["per_day"], 400.0)
        self.assertEqual(ranking["spread"], 600.0)
        self.assertEqual(ranking["cheapest"], "b")

    def test_a_shortlist_of_one_cannot_be_chosen_between(self) -> None:
        with self.assertRaises(compare.CompareError) as caught:
            compare.rank([alt("only", 1000)])
        self.assertIn("at least two alternatives", str(caught.exception))

    def test_mixed_currencies_are_refused(self) -> None:
        other = alt("b", 2400)
        other["total"]["price"]["currency"] = "USD"
        with self.assertRaises(compare.CompareError):
            compare.rank([alt("a", 3000), other])

    def test_an_alternative_without_a_total_is_refused(self) -> None:
        broken = {"id": "c", "summary": "no price", "evidence": []}
        with self.assertRaises(compare.CompareError):
            compare.rank([alt("a", 3000), broken])

    def test_a_total_without_a_currency_is_refused(self) -> None:
        broken = alt("c", 1000)
        del broken["total"]["price"]["currency"]
        with self.assertRaises(compare.CompareError):
            compare.rank([alt("a", 3000), broken])


class RecordTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ranking = compare.rank([alt("two-cities", 1485), alt("one-city", 1205)], party=2, nights=7)

    def test_a_choice_needs_a_reason(self) -> None:
        with self.assertRaises(compare.CompareError) as caught:
            compare.record({}, self.ranking, "two-cities", "   ")
        self.assertIn("needs a reason", str(caught.exception))

    def test_an_unknown_id_is_refused_and_the_available_ones_named(self) -> None:
        with self.assertRaises(compare.CompareError) as caught:
            compare.record({}, self.ranking, "nope", "because")
        self.assertIn("two-cities", str(caught.exception))
        self.assertIn("one-city", str(caught.exception))

    def test_the_record_keeps_the_cheaper_option_in_view(self) -> None:
        plan = compare.record({}, self.ranking, "two-cities", "the rail leg is the point", at="2026-10-15")
        self.assertEqual(plan["chosen"]["id"], "two-cities")
        self.assertEqual(plan["chosen"]["total"], 1485.0)
        self.assertEqual([c["id"] for c in plan["chosen"]["cheaper_than_chosen"]], ["one-city"])
        self.assertEqual(plan["chosen"]["why"], "the rail leg is the point")


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"),
                    "PYTHONDONTWRITEBYTECODE": "1"}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(CLI), *args],
                              capture_output=True, text=True, env=self.env, cwd=str(APP))

    def test_ranking_prints_the_table(self) -> None:
        result = self.run_cli("compare", SLUG)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["table"]), 2)
        self.assertEqual(payload["table"][0]["rank"], 1)
        self.assertIn("per_person", payload["table"][0])

    def test_choosing_without_a_reason_is_refused(self) -> None:
        result = self.run_cli("compare", SLUG, "--choose", "opt-kyoto-only")
        self.assertEqual(result.returncode, 1)
        self.assertIn("needs a reason", json.loads(result.stdout)["error"])

    def test_choosing_records_it_and_the_check_still_passes(self) -> None:
        # Choose the dearer of the two: the record has to keep the cheaper option in
        # view, so the plan can always answer "what did I give up".
        result = self.run_cli("compare", SLUG, "--choose", "opt-tokyo-kyoto",
                              "--why", "two cities: the rail leg is the point of the trip")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["chosen"]["id"], "opt-tokyo-kyoto")
        self.assertEqual(payload["chosen"]["why"], "two cities: the rail leg is the point of the trip")
        self.assertEqual([c["id"] for c in payload["chosen"]["cheaper_than_chosen"]], ["opt-kyoto-only"])
        self.assertEqual(self.run_cli("check", SLUG).returncode, 0)

    def test_choosing_the_cheapest_leaves_nothing_beneath_it(self) -> None:
        result = self.run_cli("compare", SLUG, "--choose", "opt-kyoto-only",
                              "--why", "one base, no hotel changes in a short week")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["chosen"]["cheaper_than_chosen"], [])

    def test_an_unknown_choice_names_what_was_available(self) -> None:
        result = self.run_cli("compare", SLUG, "--choose", "opt-mars", "--why", "because")
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stdout)["error"]
        self.assertIn("opt-mars", error)
        self.assertIn("opt-tokyo-kyoto", error)

    def test_a_shortlist_of_one_fails_the_check(self) -> None:
        """Two to four alternatives is the checkpoint; `compare` refuses to rank one, so
        the gate must not pass one either."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            options = root / "data" / "trips" / SLUG / "options.json"
            payload = json.loads(options.read_text(encoding="utf-8"))
            payload["alternatives"] = payload["alternatives"][:1]
            options.write_text(json.dumps(payload), encoding="utf-8")
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run(
                [sys.executable, "-B", str(CLI), "check", SLUG],
                capture_output=True, text=True, env=env, cwd=str(APP),
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            payload = json.loads(result.stdout)
            self.assertTrue(any("shortlist of one is not a choice" in e for e in payload["errors"]), payload["errors"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
