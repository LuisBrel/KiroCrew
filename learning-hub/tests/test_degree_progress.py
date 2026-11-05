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
        "DLBCSIAW": ("Pre-start recognised module", "Passed", "", "2024-10-30"),
        "DLBDSEAIS1": ("Passed module one", "2,3", "80 / 100", "2025-08-06"),
        "DLBDSIPWP": ("Passed module two", "2,3", "80 / 100", "2025-10-31"),
        "DLBCSCW": ("Passed module three", "3,0", "70 / 100", "2026-03-21"),
        "DLBDSCC": ("Passed module four", "2,0", "80 / 100", "2026-07-07"),
    }
    enrolled = {"DLBDSMFC", "DLBDSSPDS-01", "DLBCSIDM", "DLBAIICV"}
    for row in base["modules"]:
        if row["code"] in passed:
            title, grade, score, completed = passed[row["code"]]
            row.update(title=title, grade=grade, score=score, completed_at=completed, status="passed")
        elif row["code"] in enrolled:
            row["status"] = "enrolled"
    base["recognitions"] = [{
        "code": "DLBIAWITT",
        "title": "Introduction to Academic Work for IT and Technology",
        "satisfies": ["DLBCSIAW"],
        "status": "recognized-equivalent",
        "credits_applied": 0,
        "evidence": "Owner-supplied transcript and recognition explanation",
        "note": "The requirement is met once by Introduction to Academic Work; this equivalent is not separately evaluated.",
    }]
    base["evidence"] = {"kind": "learner-supplied-transcript", "source": "IU examination results export",
                        "source_date": "2026-10-24"}
    # An exam row duplicates the module row; it must not add a second five credits.
    base["modules"].append({
        "code": "DLBDSEAIS1", "title": "Passed module one", "credits": 5, "status": "passed",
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
        intro = next(m for m in out["modules"]["passed"] if m["code"] == "DLBCSIAW")
        self.assertEqual(intro["completed_at"], "2024-10-30")

    def test_duplicate_module_and_exam_rows_do_not_double_credit(self):
        out = self.save_user()
        ai = [m for m in out["modules"]["passed"] if m["code"] == "DLBDSEAIS1"]
        self.assertEqual(len(ai), 1)
        self.assertEqual(out["totals"]["passed_modules"], 5)

    def test_it_academic_work_equivalent_adds_no_duplicate_credit(self):
        out = self.save_user()
        self.assertEqual(out["totals"]["passed_credits"], 25)
        self.assertEqual(out["recognitions"], [{
            "code": "DLBIAWITT",
            "title": "Introduction to Academic Work for IT and Technology",
            "satisfies": ["DLBCSIAW"],
            "status": "recognized-equivalent",
            "credits_applied": 0,
            "evidence": "Owner-supplied transcript and recognition explanation",
            "note": "The requirement is met once by Introduction to Academic Work; this equivalent is not separately evaluated.",
        }])

    def test_conflicting_duplicate_grade_is_refused(self):
        plan = user_plan()
        conflict = dict(next(m for m in plan["modules"] if m["code"] == "DLBDSEAIS1"))
        conflict["grade"] = "1,0"
        plan["modules"].append(conflict)
        with self.assertRaisesRegex(ValueError, "Conflicting grade"):
            dp.update({"plan": plan})

    def test_single_module_update_is_bounded_and_persisted(self):
        self.save_user()
        out = dp.update({"module_code": "DLBDSMFC", "status": "passed", "grade": "2,7",
                         "score": "72 / 100", "completed_at": "2026-11-01"}, as_of="2026-11-02")
        self.assertEqual(out["totals"]["passed_credits"], 30)
        fresh = dp.load()
        row = next(m for m in fresh["modules"] if m["code"] == "DLBDSMFC")
        self.assertEqual((row["status"], row["grade"]), ("passed", "2,7"))
        self.assertTrue(dp.progress_path().is_file())

    def test_submitted_assessment_is_distinct_from_pending_and_keeps_no_credit(self):
        plan = user_plan()
        row = next(module for module in plan["modules"] if module["code"] == "DLBCSIDM")
        row["assessment"] = {
            "state": "awaiting-correction",
            "title": "Turnitin - Submission - November 2026 - Abgabe November",
            "submitted_at": "2026-11-05T22:02:00+01:00",
            "due_at": "2026-11-30T23:59:00+01:00",
            "marks_available_at": "2027-01-11T00:00:00+01:00",
            "submission_reference": "3081242849",
            "source": "IU MyCampus / Turnitin digital receipt",
        }
        out = dp.update({"plan": plan}, as_of="2026-11-05")
        module = next(module for module in out["modules"]["enrolled"]
                      if module["code"] == "DLBCSIDM")
        self.assertEqual(module["assessment"]["state"], "awaiting-correction")
        self.assertEqual(module["assessment"]["submission_reference"], "3081242849")
        self.assertEqual(out["totals"]["passed_credits"], 25)
        self.assertEqual(out["next_actions"][0]["kind"], "await-assessment")
        self.assertIn("marks are expected by 2027-01-11", out["next_actions"][0]["text"])
        fresh = next(module for module in dp.load()["modules"] if module["code"] == "DLBCSIDM")
        self.assertEqual(fresh["assessment"]["title"], row["assessment"]["title"])

    def test_assessment_needs_an_offset_and_a_current_module_for_submission(self):
        plan = user_plan()
        row = next(module for module in plan["modules"] if module["code"] == "DLBCSIDM")
        row["assessment"] = {
            "state": "awaiting-correction",
            "title": "Assessment",
            "submitted_at": "2026-11-05T22:02:00",
        }
        with self.assertRaisesRegex(ValueError, "include a UTC offset"):
            dp.update({"plan": plan})
        row["assessment"]["submitted_at"] = "2026-11-05T22:02:00+01:00"
        row["status"] = "pending"
        with self.assertRaisesRegex(ValueError, "requires enrolled module status"):
            dp.update({"plan": plan})

    def test_completed_for_now_closes_the_submission_without_awarding_credit(self):
        plan = user_plan()
        row = next(module for module in plan["modules"] if module["code"] == "DLBCSIDM")
        row["assessment"] = {
            "state": "completed",
            "title": "Turnitin - Submission - November 2026 - Abgabe November",
            "submitted_at": "2026-11-05T22:02:00+01:00",
            "marks_available_at": "2027-01-11T00:00:00+01:00",
            "submission_reference": "3081242849",
        }
        out = dp.update({"plan": plan}, as_of="2026-11-05")
        module = next(module for module in out["modules"]["enrolled"]
                      if module["code"] == "DLBCSIDM")
        self.assertEqual(module["assessment"]["state"], "completed")
        self.assertEqual(out["totals"]["passed_credits"], 25)
        self.assertNotIn("await-assessment", [a["kind"] for a in out["next_actions"]])

    def test_completed_assessment_can_remain_on_a_passed_module(self):
        plan = user_plan()
        row = next(module for module in plan["modules"] if module["code"] == "DLBCSIDM")
        row["assessment"] = {
            "state": "completed",
            "title": "Turnitin - Submission - November 2026 - Abgabe November",
            "submitted_at": "2026-11-05T22:02:00+01:00",
            "marks_available_at": "2027-01-11T00:00:00+01:00",
            "submission_reference": "3081242849",
        }
        row.update(status="passed", completed_at="2026-11-05", grade="", score="")
        out = dp.update({"plan": plan}, as_of="2026-11-05")
        passed = next(module for module in out["modules"]["passed"]
                      if module["code"] == "DLBCSIDM")
        self.assertEqual(passed["assessment"]["state"], "completed")
        self.assertEqual(passed["completed_at"], "2026-11-05")
        self.assertEqual(out["totals"]["passed_credits"], 30)

    def test_duplicate_operation_replays_without_rewriting(self):
        first = self.save_user()
        before = dp.progress_path().stat().st_mtime_ns
        second = dp.update({"plan": user_plan(), "op_id": "import-transcript-20261024"}, as_of="2026-10-24")
        self.assertEqual(second["totals"], first["totals"])
        self.assertTrue(second["replayed"])
        self.assertEqual(dp.progress_path().stat().st_mtime_ns, before)
        with self.assertRaisesRegex(ValueError, "different degree update"):
            dp.update({"module_code": "DLBDSMFC", "status": "enrolled",
                       "op_id": "import-transcript-20261024"}, as_of="2026-10-24")

    def test_bad_inputs_are_refused(self):
        bad = user_plan()
        bad["modules"][0]["completed_at"] = "2025-02-30"
        with self.assertRaisesRegex(ValueError, "real calendar date"):
            dp.update({"plan": bad})
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            dp.update({"pass_everything": True})
        with self.assertRaisesRegex(ValueError, "whole number"):
            dp.update({"module_code": "DLBDSMFC", "credits": 7.5})

    def test_workload_is_an_estimate_and_uses_remaining_credits(self):
        out = self.save_user()
        self.assertEqual(out["workload"]["at_25_hours_per_credit"]["hours"], 3875)
        self.assertEqual(out["workload"]["at_30_hours_per_credit"]["hours"], 4650)
        self.assertIn("planning estimate", out["workload"]["basis"])
        required = out["workload"]["required_time"]
        self.assertIn("25-30 workload hours", required["basis"])
        self.assertEqual(required["periods"], {
            "day": {"calendar_days": 1, "at_25_minutes": 456, "at_30_minutes": 547},
            "week": {"calendar_days": 7, "at_25_minutes": 3191, "at_30_minutes": 3829},
            "30_days": {"calendar_days": 30, "at_25_minutes": 13676, "at_30_minutes": 16412},
            "year": {"calendar_days": 365, "at_25_minutes": 166397, "at_30_minutes": 199676},
        })

    def test_required_study_time_recalculates_with_the_remaining_calendar(self):
        self.save_user()
        out = dp.view(dp.load(), as_of="2027-10-24")
        remaining_credits = out["totals"]["remaining_credits"]
        remaining_days = out["totals"]["remaining_days"]
        day = out["workload"]["required_time"]["periods"]["day"]
        self.assertNotEqual(remaining_days, 510)
        self.assertEqual(day["at_25_minutes"], round(remaining_credits * 25 * 60 / remaining_days))
        self.assertEqual(day["at_30_minutes"], round(remaining_credits * 30 * 60 / remaining_days))

    def test_a_completed_plan_requires_zero_study_time_after_the_target_date(self):
        plan = user_plan()
        for module in plan["modules"]:
            module.update(status="passed", completed_at="2027-12-01")
        plan["later_credits"]["credits"] = 0
        plan["modules"].extend({
            "code": f"LATER{index:02d}", "title": f"Completed later module {index}",
            "credits": 5, "status": "passed", "semester": 5,
            "grade": "2,0", "score": "", "completed_at": "2027-12-01",
            "learning_hub_course_id": "",
        } for index in range(1, 13))
        out = dp.update({"plan": plan}, as_of="2028-06-01")
        self.assertEqual(out["totals"]["passed_credits"], 180)
        self.assertEqual(out["totals"]["remaining_credits"], 0)
        self.assertEqual(out["totals"]["remaining_days"], 0)
        self.assertEqual(out["plan_completeness"]["fixed_core_modules"], 24)
        self.assertEqual(out["plan_completeness"]["fixed_core_credits"], 120)
        for row in out["workload"]["required_time"]["periods"].values():
            self.assertEqual((row["at_25_minutes"], row["at_30_minutes"]), (0, 0))

    def test_an_overdue_incomplete_plan_has_no_fictional_required_rate(self):
        self.save_user()
        out = dp.view(dp.load(), as_of="2028-09-01")
        self.assertEqual(out["totals"]["remaining_credits"], 155)
        self.assertEqual(out["totals"]["remaining_days"], 0)
        for key in ("credits_per_day", "credits_per_week", "credits_per_30_days", "credits_per_year"):
            self.assertIsNone(out["pace"]["required"][key])
        self.assertIsNone(out["pace"]["required"]["five_credit_modules_per_day"])
        self.assertIsNone(out["pace"]["required"]["five_credit_modules_per_week"])
        self.assertIsNone(out["pace"]["required"]["five_credit_modules_per_30_days"])
        self.assertIsNone(out["pace"]["pace_gap_multiple"])
        for row in out["workload"]["required_time"]["periods"].values():
            self.assertEqual((row["at_25_minutes"], row["at_30_minutes"]), (None, None))

    def test_a_day_zero_record_has_no_observed_pace_or_projected_date(self):
        plan = user_plan()
        for module in plan["modules"]:
            module.update(status="pending", grade="", score="", completed_at=None)
            if module["code"] == "DLBCSIAW":
                module.update(status="passed", completed_at="2024-10-30")
        out = dp.update({"plan": plan}, as_of="2025-05-28")
        self.assertEqual(out["totals"]["passed_credits"], 5)
        self.assertEqual(out["totals"]["elapsed_days"], 0)
        self.assertIsNone(out["pace"]["observed"]["credits_per_day"])
        self.assertIsNone(out["pace"]["projected_graduation_at_observed_pace"])
        self.assertIsNone(out["scenarios"]["no_planned_change"]["projected_graduation_date"])

    def test_scheduled_plan_copy_uses_the_current_remaining_credit(self):
        self.save_user()
        out = dp.update({
            "module_code": "DLBDSMFC", "status": "passed", "grade": "2,7",
            "score": "72 / 100", "completed_at": "2026-10-24",
        }, as_of="2026-10-24")
        self.assertEqual(out["totals"]["remaining_credits"], 150)
        self.assertIn("remaining 150 credits", out["scenarios"]["scheduled"]["condition"])
        self.assertNotIn("155", out["scenarios"]["scheduled"]["condition"])

    def test_deferred_and_unknown_are_not_pending_or_actionable(self):
        plan = user_plan()
        for module in plan["modules"]:
            if module["code"] == "DLBDSMFLA":
                module["status"] = "deferred"
            elif module["code"] == "DLBDSSIS":
                module["status"] = "unknown"
        out = dp.update({"plan": plan}, as_of="2026-10-24")
        self.assertEqual(out["totals"]["pending_modules"], 13)
        self.assertEqual(out["totals"]["deferred_modules"], 1)
        self.assertEqual(out["totals"]["unknown_modules"], 1)
        self.assertEqual((out["totals"]["pending_credits"], out["totals"]["deferred_credits"],
                          out["totals"]["unknown_credits"]), (65, 5, 5))
        groups = {kind: {module["code"] for module in out["modules"][kind]}
                  for kind in ("pending", "deferred", "unknown")}
        self.assertNotIn("DLBDSMFLA", groups["pending"])
        self.assertNotIn("DLBDSSIS", groups["pending"])
        self.assertEqual(groups["deferred"], {"DLBDSMFLA"})
        self.assertEqual(groups["unknown"], {"DLBDSSIS"})
        actionable = {module["code"] for module in out["available_modules"]}
        self.assertNotIn("DLBDSMFLA", actionable)
        self.assertNotIn("DLBDSSIS", actionable)

    def test_handbook_catalog_and_credit_mix_are_returned(self):
        out = self.save_user()
        self.assertEqual(out["totals"]["enrolled_credits"], 20)
        self.assertEqual(out["totals"]["pending_credits"], 75)
        self.assertEqual(out["totals"]["later_credits"], 60)
        self.assertEqual(out["handbook"]["state"], "ready")
        catalog = out["handbook"]["catalog"]
        self.assertEqual(len(catalog["modules"]), 50)
        self.assertEqual({k: len(v) for k, v in catalog["semester_groups"].items()},
                         {"1": 6, "2": 6, "3": 6, "4": 6, "5": 13, "6": 21})
        self.assertFalse(out["plan_completeness"]["later_credit_selection_known"])

    def test_handbook_catalog_keeps_every_assessment_and_shared_option(self):
        catalog = dp.handbook_catalog()
        modules = catalog["modules"]
        groups = catalog["semester_groups"]
        by_code = {module["code"]: module for module in modules}

        self.assertEqual(len(modules), len(by_code), "catalog module codes must be unique")
        self.assertEqual(len(by_code), 50)
        self.assertEqual(sum(len(codes) for codes in groups.values()), 58)
        self.assertEqual(set().union(*map(set, groups.values())), set(by_code))

        for semester, codes in groups.items():
            expected = {
                code for code, module in by_code.items()
                if int(semester) in module["semester_groups"]
            }
            self.assertEqual(set(codes), expected)

        for module in modules:
            self.assertTrue(module["assessment_summary"].strip(), module["code"])
            self.assertGreater(module["credits"], 0, module["code"])
            self.assertGreater(module["workload_hours"], 0, module["code"])
            self.assertTrue(module["course_codes"], module["code"])
            self.assertTrue(module["source_pages"], module["code"])

        shared = [module for module in modules if len(module["semester_groups"]) > 1]
        self.assertEqual(len(shared), 8)
        self.assertTrue(all(module["semester_groups"] == [5, 6] for module in shared))
        self.assertTrue(all(
            module["selection_status"] == "not-identified-in-handbook" for module in shared
        ))

    def test_scheduled_and_no_plan_graduation_are_distinct(self):
        out = self.save_user()
        scenarios = out["scenarios"]
        self.assertEqual(scenarios["scheduled"]["projected_graduation_date"], "2028-03-17")
        self.assertEqual(scenarios["no_planned_change"]["projected_graduation_date"], "2035-07-15")
        self.assertEqual(scenarios["no_planned_change"]["days_after_expected"], 2676)
        self.assertEqual(
            scenarios["no_planned_change"]["projected_graduation_excluding_prestart"], "2038-01-26")
        self.assertIsNone(scenarios["paused"]["projected_graduation_date"])
        self.assertIn("deterrent", scenarios["no_planned_change"]["warning"])

    def test_prerequisite_groups_mark_only_available_pending_modules_actionable(self):
        out = self.save_user()
        pending = {module["code"]: module for module in out["modules"]["pending"]}
        self.assertTrue(pending["DLBDSMFLA"]["actionable"])
        self.assertFalse(pending["DLBDSMLSL"]["actionable"])
        self.assertFalse(pending["DLBDSDSSE"]["actionable"])  # OOP alternative is not passed yet.

    def test_recognition_cannot_apply_duplicate_credit(self):
        bad = user_plan()
        bad["recognitions"][0]["credits_applied"] = 5
        with self.assertRaisesRegex(ValueError, "must not add duplicate credit"):
            dp.update({"plan": bad})

    def test_handbook_catalog_preserves_codes_groups_and_prerequisites(self):
        catalog = dp.handbook_catalog()
        modules = {row["code"]: row for row in catalog["modules"]}
        self.assertEqual(len(modules), 50)
        self.assertEqual(modules["DLBDSSIS"]["prerequisite_groups"], [["DLBDSSPDS01-01"]])
        self.assertEqual(modules["DLBDSNNDL"]["prerequisite_groups"],
                         [["DLBDSMLSL01"], ["DLBDSMLUSL01"]])
        self.assertEqual(modules["DLBDSDSSE"]["prerequisite_groups"], [
            ["DLBDSIPWP01", "DLBDSIPWP01_D"], ["DLBDSOOFPP01", "IOBP01"],
        ])
        self.assertEqual(modules["DLBDSEAD"]["credits"], 10)
        self.assertEqual(modules["DLBDSEAD"]["workload_hours"], 150)
        self.assertEqual(catalog["anomalies"][0]["code"], "DLBDSEAD")


if __name__ == "__main__":
    unittest.main()
