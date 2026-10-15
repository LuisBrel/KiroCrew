"""The coverage gate: any destination, no silent holes."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import profile as profile_mod  # noqa: E402


def complete(destination: str, country: str, when: datetime | None = None) -> dict:
    stamp = (when or datetime.now(UTC)).replace(microsecond=0).isoformat()
    prof = profile_mod.empty(destination, [country])
    for name in profile_mod.REQUIRED_CATEGORIES:
        profile_mod.set_category(
            prof, name, profile_mod.entry("a value", source="official", url="https://example.org", retrieved_at=stamp)
        )
    return prof


class EntryTests(unittest.TestCase):
    def test_an_entry_needs_a_value_and_a_source(self) -> None:
        with self.assertRaises(ValueError):
            profile_mod.entry("", source="official")
        with self.assertRaises(ValueError):
            profile_mod.entry("a value", source="")

    def test_unknown_must_carry_a_reason(self) -> None:
        with self.assertRaises(ValueError):
            profile_mod.entry("unknown", source="official")
        item = profile_mod.entry("unknown", source="official", reason="no official page found; asked the embassy")
        self.assertEqual(item["value"], "unknown")

    def test_an_undeclared_category_is_refused(self) -> None:
        prof = profile_mod.empty("Japan")
        with self.assertRaises(KeyError):
            profile_mod.set_category(prof, "made_up", profile_mod.entry("x", source="y"))


class CompletenessTests(unittest.TestCase):
    def test_any_country_can_be_complete(self) -> None:
        for destination, code in (("Japan", "JP"), ("Peru", "PE"), ("Portugal", "PT")):
            with self.subTest(destination=destination):
                self.assertTrue(profile_mod.completeness(complete(destination, code))["ok"])

    def test_a_missing_category_fails_and_is_named(self) -> None:
        prof = complete("Japan", "JP")
        del prof["categories"]["emergency_numbers"]
        result = profile_mod.completeness(prof)
        self.assertFalse(result["ok"])
        self.assertEqual(result["missing"], ["emergency_numbers"])

    def test_an_undated_entry_fails(self) -> None:
        prof = complete("Japan", "JP")
        prof["categories"]["entry"]["retrieved_at"] = None
        self.assertEqual(profile_mod.completeness(prof)["undated"], ["entry"])

    def test_a_stale_critical_category_fails(self) -> None:
        old = datetime.now(UTC) - timedelta(days=40)
        prof = complete("Japan", "JP", when=old)
        result = profile_mod.completeness(prof)
        self.assertFalse(result["ok"])
        self.assertIn("entry", result["stale_critical"])
        self.assertIn("fx", result["stale_critical"])

    def test_a_stale_stable_category_warns_but_does_not_fail(self) -> None:
        prof = complete("Japan", "JP")
        prof["categories"]["tipping"]["retrieved_at"] = (datetime.now(UTC) - timedelta(days=500)).isoformat()
        result = profile_mod.completeness(prof)
        self.assertTrue(result["ok"])
        self.assertIn("tipping", result["stale"])
        self.assertNotIn("tipping", result["stale_critical"])

    def test_unknown_proceeds_but_is_visible(self) -> None:
        prof = complete("Japan", "JP")
        prof["categories"]["driving"] = profile_mod.entry("unknown", source="official", reason="not driving on this trip")
        result = profile_mod.completeness(prof)
        self.assertTrue(result["ok"])
        self.assertEqual(result["unknown"], ["driving"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
