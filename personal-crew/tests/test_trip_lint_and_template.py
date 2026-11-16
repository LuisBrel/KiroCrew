"""Tests for tripdesk.lint and trip.py template."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from tripdesk import lint as lint_mod  # noqa: E402


class LintAndTemplateTests(unittest.TestCase):
    def test_lint_catches_travel_cliches_and_long_prose(self) -> None:
        plan = {
            "pitch": [{"sentence": "This hidden gem is nestled in a bustling district."}],
            "days": [
                {
                    "day": 1,
                    "date": "2027-05-12",
                    "variants": {
                        "balanced": {
                            "items": [
                                {"title": "Museum", "summary": "x" * 260}
                            ]
                        }
                    },
                }
            ],
        }
        res = lint_mod.lint_plan(plan)
        self.assertFalse(res["ok"])
        self.assertGreaterEqual(len(res["errors"]), 1)
        self.assertGreaterEqual(len(res["warnings"]), 1)

    def test_template_cli_outputs_valid_json_skeleton(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "trip.py"), "template", "--kind", "day_slot"],
            capture_output=True, text=True, check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["kind"], "day_slot")
        self.assertIn("variants", payload["template"])


if __name__ == "__main__":
    unittest.main()
