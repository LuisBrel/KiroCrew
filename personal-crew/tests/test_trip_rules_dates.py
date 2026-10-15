"""Rules that change on a date resolve against the traveller's dates."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import rules as rules_mod  # noqa: E402


def tax_free() -> dict:
    """The shape of a real changeover: exemption until a date, refund method after."""
    return rules_mod.rule(
        "jp.tax_refund",
        [
            {
                "value": "exempt at the point of sale",
                "source": "tax authority notice",
                "url": "https://example.org/notice",
                "valid_from": None,
                "valid_to": "2026-11-01",
            },
            {
                "value": "refund method: pay the tax, reclaim at departure after customs confirms",
                "source": "tax authority notice",
                "url": "https://example.org/notice",
                "valid_from": "2026-11-01",
                "valid_to": None,
            },
        ],
    )


class RuleTests(unittest.TestCase):
    def test_the_day_before_the_change_uses_the_old_rule(self) -> None:
        self.assertEqual(rules_mod.resolve(tax_free(), "2026-10-31")["value"], "exempt at the point of sale")

    def test_the_changeover_day_uses_the_new_rule(self) -> None:
        self.assertEqual(rules_mod.resolve(tax_free(), "2026-11-01")["value"].split(":")[0], "refund method")

    def test_a_date_outside_every_version_is_a_gap_not_a_fallback(self) -> None:
        rule_set = rules_mod.rule(
            "xx.entry",
            [
                {"value": "old", "source": "s", "valid_from": None, "valid_to": "2026-06-01"},
                {"value": "new", "source": "s", "valid_from": "2026-07-01", "valid_to": None},
            ],
        )
        self.assertIsNone(rules_mod.resolve(rule_set, "2026-06-15"))
        self.assertEqual(rules_mod.coverage_gaps(rule_set, ["2026-05-31", "2026-06-15", "2026-07-02"]), ["2026-06-15"])

    def test_a_version_without_a_source_or_a_value_is_refused(self) -> None:
        with self.assertRaises(rules_mod.RuleError):
            rules_mod.rule("k", [{"value": "v"}])
        with self.assertRaises(rules_mod.RuleError):
            rules_mod.rule("k", [{"source": "s"}])
        with self.assertRaises(rules_mod.RuleError):
            rules_mod.rule("k", [])

    def test_a_trip_that_straddles_the_change_shows_both_rules(self) -> None:
        result = rules_mod.timeline([tax_free()], ["2026-10-30", "2026-11-02"])
        self.assertTrue(result["ok"])
        self.assertEqual(result["table"][0]["rules"]["jp.tax_refund"], "exempt at the point of sale")
        self.assertTrue(result["table"][1]["rules"]["jp.tax_refund"].startswith("refund method"))

    def test_a_gap_makes_the_timeline_not_ok(self) -> None:
        rule_set = rules_mod.rule("x", [{"value": "v", "source": "s", "valid_from": "2027-01-01", "valid_to": None}])
        result = rules_mod.timeline([rule_set], ["2026-12-31"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["gaps"], {"x": ["2026-12-31"]})


class RuleDateFormatTests(unittest.TestCase):
    """A date nobody can parse used to become a version that covered every date."""

    def test_a_non_iso_valid_from_or_valid_to_is_refused(self) -> None:
        for edge in ("valid_from", "valid_to"):
            with self.subTest(edge=edge):
                with self.assertRaises(rules_mod.RuleError) as caught:
                    rules_mod.rule("xx.entry", [{"value": "a rule", "source": "authority", edge: "01/11/2026"}])
                self.assertIn(edge, str(caught.exception))

    def test_an_instant_shaped_window_resolves_by_its_date(self) -> None:
        # "2026-11-01T00:00:00+09:00" compared as a string sorts *before* "2026-11-01", so
        # the changeover day used to report the version that was no longer in force.
        rule_set = rules_mod.rule("jp.tax_refund", [
            {"value": "exempt at the point of sale", "source": "notice", "valid_to": "2026-11-01T00:00:00+09:00"},
            {"value": "refund method: reclaim at departure", "source": "notice",
             "valid_from": "2026-11-01T00:00:00+09:00"},
        ])
        changeover = rules_mod.resolve(rule_set, "2026-11-01")
        self.assertEqual(changeover["value"], "refund method: reclaim at departure")
        self.assertEqual(rules_mod.resolve(rule_set, "2026-10-31")["value"], "exempt at the point of sale")

    def test_a_rule_window_nobody_can_parse_is_a_gap_not_a_match(self) -> None:
        rule_set = {"key": "xx.entry", "versions": [{"value": "a rule", "source": "authority",
                                                     "valid_from": "not-a-date"}]}
        self.assertIsNone(rules_mod.resolve(rule_set, "2026-11-01"))


class RulePayloadTests(unittest.TestCase):
    """The dates the rules are resolved against must be dates, and there must be some."""

    def _rules_file(self, root: Path, payload: dict) -> Path:
        path = root / "rules.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_a_dates_string_is_refused_rather_than_split_into_characters(self) -> None:
        """`"2027-03-21"` was iterated per character, so ten "dates" were reported green."""
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            path = self._rules_file(root, {"rules": {"entry": [{"value": "x", "source": "s"}]},
                                           "dates": "2027-03-21"})
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run([sys.executable, "-B", str(APP / "skills" / "trip-planner" / "scripts" / "trip.py"),
                                     "rules", "kyoto-and-tokyo-2027-03", "--rules", str(path)],
                                    capture_output=True, text=True, env=env, cwd=str(APP))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("dates must be a list", json.loads(result.stdout)["error"])

    def test_no_dates_is_refused_rather_than_green(self) -> None:
        """The mirror of `{"rules": {}}`, which is already a refusal."""
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            path = self._rules_file(root, {"rules": {"entry": [{"value": "x", "source": "s"}]}})
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run([sys.executable, "-B", str(APP / "skills" / "trip-planner" / "scripts" / "trip.py"),
                                     "rules", "kyoto-and-tokyo-2027-03", "--rules", str(path)],
                                    capture_output=True, text=True, env=env, cwd=str(APP))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("names no dates", json.loads(result.stdout)["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
