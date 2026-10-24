from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import degree_progress as dp


def user_plan():
    base = json.loads((ROOT / "setup" / "degree-progress.template.json").read_text())
    passed = {
        "DLBCSIAW01": ("Pre-start recognised module", "Passed", "", "2024-10-30"),
        "DLBDSEAIS01": ("Passed module one", "2,3", "80 / 100", "2025-08-06"),
        "DLBDSIPWP01": ("Passed module two", "2,3", "80 / 100", "2025-10-31"),
        "DLBCSCW01": ("Passed module three", "3,0", "70 / 100", "2026-03-21"),
        "DLBDSCC01": ("Passed module four", "2,0", "80 / 100", "2026-07-07"),
    }
    enrolled = {"DLBDSMFC01", "DLBDSSPDS01-01", "DLBCSIDM01"}
    for row in base["modules"]:
        if row["code"] in passed:
            title, grade, score, completed = passed[row["code"]]
            row.update(title=title, grade=grade, score=score, completed_at=completed, status="passed")
        elif row["code"] in enrolled:
            row["status"] = "enrolled"
    base["evidence"] = {"kind": "learner-supplied-transcript", "source": "IU examination results export",
                        "source_date": "2026-10-24"}
    # An exam row duplicates the module row; it must not add a second five credits.
    base["modules"].append({
        "code": "DLBDSEAIS01", "title": "Passed module one", "credits": 5, "status": "passed",
        "semester": 1, "grade": "2,3", "score": "80 / 100", "completed_at": "2025-08-06",
        "learning_hub_course_id": "artificial-intelligence",
    })
    return base


class DegreeProgressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.patchers = [
            patch.object(dp, "_app_data", lambda: self.root),
            patch.object(dp, "now_utc", lambda: "2026-10-24T12:00:00Z"),
        ]
        for p in self.patchers:
            p.start()

    def tearDown(self):
        for p in reversed(self.patchers):
            p.stop()
        self.tmp.cleanup()

    def save_user(self):
        return dp.update({"plan": user_plan(), "op_id": "import-transcript-20261024"}, as_of="2026-10-24")

    def test_exact_credit_and_time_position(self):
        out = self.save_user()
        totals, pace = out["totals"], out["pace"]
        self.assertEqual(totals["passed_credits"], 25)
        self.assertEqual(totals["remaining_credits"], 155)
        self.assertEqual(totals["elapsed_days"], 514)
        self.assertEqual(totals["remaining_days"], 510)
        self.assertEqual(totals["total_days"], 1024)
        self.assertAlmostEqual(totals["credit_ratio"], 25 / 180, places=5)
        self.assertAlmostEqual(totals["elapsed_ratio"], 514 / 1024, places=5)
        self.assertEqual(totals["status"], "behind")
        self.assertAlmostEqual(pace["observed"]["credits_per_day"], 0.048638, places=6)
        self.assertAlmostEqual(pace["observed"]["credits_per_30_days"], 1.459144, places=6)
        self.assertAlmostEqual(pace["required"]["credits_per_day"], 0.303922, places=6)
        self.assertAlmostEqual(pace["required"]["credits_per_30_days"], 9.117647, places=6)
        self.assertAlmostEqual(pace["pace_gap_multiple"], 6.249, places=3)

    def test_prestart_recognition_is_counted_but_not_hidden(self):
        out = self.save_user()
        self.assertEqual(out["pace"]["observed_since_start"]["credits"], 20)
        self.assertEqual(out["pace"]["observed_since_start"]["projected_graduation"], "2038-01-26")
        self.assertEqual(out["pace"]["projected_graduation_at_observed_pace"], "2035-07-15")
        intro = next(m for m in out["modules"]["passed"] if m["code"] == "DLBCSIAW01")
        self.assertEqual(intro["completed_at"], "2024-10-30")

    def test_duplicate_module_and_exam_rows_do_not_double_credit(self):
        out = self.save_user()
        ai = [m for m in out["modules"]["passed"] if m["code"] == "DLBDSEAIS01"]
        self.assertEqual(len(ai), 1)
        self.assertEqual(out["totals"]["passed_modules"], 5)

    def test_conflicting_duplicate_grade_is_refused(self):
        plan = user_plan()
        conflict = dict(plan["modules"][-1])
        conflict["grade"] = "1,0"
        plan["modules"].append(conflict)
        with self.assertRaisesRegex(ValueError, "Conflicting grade"):
            dp.update({"plan": plan})

    def test_single_module_update_is_bounded_and_persisted(self):
        self.save_user()
        out = dp.update({"module_code": "DLBDSMFC01", "status": "passed", "grade": "2,7",
                         "score": "72 / 100", "completed_at": "2026-11-01"}, as_of="2026-11-02")
        self.assertEqual(out["totals"]["passed_credits"], 30)
        fresh = dp.load()
        row = next(m for m in fresh["modules"] if m["code"] == "DLBDSMFC01")
        self.assertEqual((row["status"], row["grade"]), ("passed", "2,7"))
        self.assertTrue(dp.progress_path().is_file())

    def test_duplicate_operation_replays_without_rewriting(self):
        first = self.save_user()
        before = dp.progress_path().stat().st_mtime_ns
        second = dp.update({"plan": user_plan(), "op_id": "import-transcript-20261024"}, as_of="2026-10-24")
        self.assertEqual(second["totals"], first["totals"])
        self.assertTrue(second["replayed"])
        self.assertEqual(dp.progress_path().stat().st_mtime_ns, before)
        with self.assertRaisesRegex(ValueError, "different degree update"):
            dp.update({"module_code": "DLBDSMFC01", "status": "enrolled",
                       "op_id": "import-transcript-20261024"}, as_of="2026-10-24")

    def test_bad_inputs_are_refused(self):
        bad = user_plan()
        bad["modules"][0]["completed_at"] = "2025-02-30"
        with self.assertRaisesRegex(ValueError, "real calendar date"):
            dp.update({"plan": bad})
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            dp.update({"pass_everything": True})
        with self.assertRaisesRegex(ValueError, "whole number"):
            dp.update({"module_code": "DLBDSMFC01", "credits": 7.5})

    def test_workload_is_an_estimate_and_uses_remaining_credits(self):
        out = self.save_user()
        self.assertEqual(out["workload"]["at_25_hours_per_credit"]["hours"], 3875)
        self.assertEqual(out["workload"]["at_30_hours_per_credit"]["hours"], 4650)
        self.assertIn("planning estimate", out["workload"]["basis"])


if __name__ == "__main__":
    unittest.main()
