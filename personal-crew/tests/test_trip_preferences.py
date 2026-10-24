"""Reusable traveller preferences stay private and never become identity storage."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CLI = APP / "skills" / "trip-planner" / "scripts" / "trip.py"


class PreferenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.data = self.root / "data"
        self.env = {
            **os.environ,
            "TRIPDESK_DATA_DIR": str(self.data),
            "PYTHONDONTWRITEBYTECODE": "1",
        }

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(CLI), *args],
            capture_output=True,
            text=True,
            cwd=str(APP),
            env=self.env,
        )

    def save(self, payload) -> subprocess.CompletedProcess[str]:
        source = self.root / "preferences.json"
        source.write_text(json.dumps(payload), encoding="utf-8")
        return self.run_cli("preferences", "save", "--file", str(source))

    def test_round_trip_keeps_only_safe_planning_preferences(self) -> None:
        saved = self.save({
            "home_airport": "BCN",
            "loyalty_programmes": ["Iberia Plus", "JR East"],
            "seat_preference": "window",
            "baggage_preference": "one cabin bag",
            "dietary_needs": "no shellfish",
            "accessibility": "avoid long flights of steps",
            "pace": "balanced",
            "stay_preferences": "private, free cancellation",
            "passport_expiry": "2031-08-14",
        })
        self.assertEqual(saved.returncode, 0, saved.stdout + saved.stderr)
        profile_path = self.data / "trips" / "_planner-profile.json"
        self.assertTrue(profile_path.is_file())
        self.assertEqual(stat.S_IMODE(profile_path.stat().st_mode), 0o600)
        shown = self.run_cli("preferences", "show")
        self.assertEqual(shown.returncode, 0, shown.stdout + shown.stderr)
        payload = json.loads(shown.stdout)
        self.assertEqual(payload["profile"]["preferences"]["home_airport"], "BCN")
        self.assertEqual(payload["profile"]["path"], "$DATA/trips/_planner-profile.json")

    def test_identity_secrets_and_unknown_fields_are_refused(self) -> None:
        for field in ("passport_number", "payment_card", "password", "email_password"):
            with self.subTest(field=field):
                refused = self.save({"home_airport": "BCN", field: "secret"})
                self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
                self.assertIn("unknown preference field", refused.stdout)
                self.assertNotIn("secret", refused.stdout)

    def test_airport_and_date_formats_are_validated(self) -> None:
        bad_airport = self.save({"home_airport": "Barcelona"})
        self.assertEqual(bad_airport.returncode, 2)
        self.assertIn("three-letter uppercase IATA", bad_airport.stdout)
        bad_date = self.save({"passport_expiry": "next summer"})
        self.assertEqual(bad_date.returncode, 2)
        self.assertIn("ISO date", bad_date.stdout)

    def test_oversized_input_is_refused_before_parsing(self) -> None:
        source = self.root / "too-big.json"
        source.write_bytes(b"{" + b"x" * (64 * 1024) + b"}")
        refused = self.run_cli("preferences", "save", "--file", str(source))
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("larger than", refused.stdout)


if __name__ == "__main__":
    unittest.main()
