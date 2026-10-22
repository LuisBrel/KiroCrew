"""Three full trip shapes, their coverage gate and the visual decision board."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import compare, full_comparison, workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class FullComparisonGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        tripfix.add_full_comparison(self.root)
        self.dir = self.root / "data" / "trips" / SLUG

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_three_complete_plans_pass_the_gate(self) -> None:
        result = workspace.check(SLUG)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["counts"]["alternatives"], 3)
        self.assertEqual(result["counts"]["comparison_mode"], "full_routes")
        options = json.loads((self.dir / "options.json").read_text(encoding="utf-8"))
        self.assertEqual(len({full_comparison.route_signature(a["route"])
                              for a in options["alternatives"]}), 3)

    def test_compare_ranks_all_three(self) -> None:
        options = json.loads((self.dir / "options.json").read_text(encoding="utf-8"))
        ranking = compare.rank(options["alternatives"], party=1, nights=7)
        self.assertEqual([row["id"] for row in ranking["rows"]],
                         ["opt-kyoto-slow", "opt-tokyo-kyoto", "opt-tokyo-osaka"])

    def test_a_missing_research_category_is_refused(self) -> None:
        path = self.dir / "plan.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        plan["research"]["coverage"].pop("events")
        path.write_text(json.dumps(plan), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("Events and tickets" in error for error in errors), errors)

    def test_three_copies_of_one_route_are_refused(self) -> None:
        path = self.dir / "options.json"
        options = json.loads(path.read_text(encoding="utf-8"))
        options["alternatives"][1]["route"] = options["alternatives"][0]["route"]
        options["alternatives"][2]["route"] = options["alternatives"][0]["route"]
        path.write_text(json.dumps(options), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("genuinely different city/nights routes" in error for error in errors), errors)

    def test_a_highlight_without_resolvable_evidence_is_refused(self) -> None:
        path = self.dir / "options.json"
        options = json.loads(path.read_text(encoding="utf-8"))
        options["alternatives"][0]["highlights"][0]["evidence"] = ["src_9999"]
        path.write_text(json.dumps(options), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("src_9999 does not exist" in error for error in errors), errors)

    def test_legacy_two_plan_workspaces_still_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            self.assertTrue(workspace.check(SLUG)["ok"])


class DecisionBoardRenderTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        tripfix.add_full_comparison(self.root)
        from render_trip_artifact import render

        self.result = render(SLUG)
        self.html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_the_page_has_one_visual_card_for_each_plan(self) -> None:
        self.assertIn('class="decision-board"', self.html)
        for plan_id in ("opt-tokyo-kyoto", "opt-kyoto-slow", "opt-tokyo-osaka"):
            self.assertIn(f'data-plan-id="{plan_id}"', self.html)
        self.assertEqual(self.html.count('class="plan-card'), 3)
        self.assertIn("Selected", self.html)
        self.assertEqual(self.result["plans"], 3)

    def test_each_plan_shows_route_highlights_and_providers(self) -> None:
        for phrase in ("Classic first trip", "One-base slow trip", "City contrast",
                       "Senso-ji at opening", "Nishiki market and knife shops",
                       "Kuromon market breakfast", "Providers and sources"):
            self.assertIn(phrase, self.html)
        self.assertGreaterEqual(self.html.count("<svg"), 4,
                                "one detailed route plus one diagram per plan")

    def test_the_coverage_matrix_keeps_checked_and_blocked_lanes_visible(self) -> None:
        for phrase in ("Research coverage", "Getting there", "Events and tickets",
                       "checked", "blocked", "venue calendar requires"):
            self.assertIn(phrase, self.html)
        self.assertEqual(self.result["research_categories"], 10)

    def test_the_page_remains_offline_and_script_free(self) -> None:
        for forbidden in ("<script", "<link ", 'src="http', "@import", "url(http", "<iframe"):
            self.assertNotIn(forbidden, self.html)
        self.assertIn("Choose the shape of the trip", self.html)

    def test_the_provenance_file_keeps_all_three_shapes_and_coverage(self) -> None:
        note = (self.root / "data" / "trips" / SLUG / "PROVENANCE.md").read_text(encoding="utf-8")
        self.assertIn("Alternative trip shapes", note)
        for label in ("Classic first trip", "One-base slow trip", "City contrast"):
            self.assertIn(label, note)
        self.assertIn("Research coverage", note)
        self.assertIn("events", note)


if __name__ == "__main__":
    unittest.main(verbosity=2)
