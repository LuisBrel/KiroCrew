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

    def test_full_route_final_approval_requires_three_informed_choices(self) -> None:
        with self.assertRaisesRegex(ValueError, "three to six research-informed"):
            workspace.approve_final(
                SLUG,
                "I approve this route, price and location set",
            )

    def test_mixed_legacy_and_shared_stay_groups_match_by_city_and_nights(self) -> None:
        path = self.dir / "stays.json"
        stays = json.loads(path.read_text(encoding="utf-8"))
        stays["stays"][0].pop("plan_id", None)
        path.write_text(json.dumps(stays), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertFalse(
            any("missing accommodation comparisons" in error for error in errors),
            errors,
        )

    def test_research_coverage_sources_count_as_references(self) -> None:
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        coverage_ids = {
            rid
            for entry in plan["research"]["coverage"].values()
            for rid in entry.get("evidence", [])
        }
        result = workspace.check(SLUG)
        self.assertTrue(coverage_ids)
        self.assertEqual(coverage_ids & set(result["counts"]["current_unused_evidence"]), set())

    def test_every_route_stop_needs_a_city_card_with_visual_and_pitch(self) -> None:
        path = self.dir / "options.json"
        options = json.loads(path.read_text(encoding="utf-8"))
        options["alternatives"][0]["cities"].pop()
        path.write_text(json.dumps(options), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("city cards missing for Kyoto" in e for e in errors), errors)

    def test_a_city_card_needs_a_picture_or_source_link(self) -> None:
        path = self.dir / "options.json"
        options = json.loads(path.read_text(encoding="utf-8"))
        options["alternatives"][0]["cities"][0]["image"] = {"alt": "Tokyo"}
        path.write_text(json.dumps(options), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("embedded file or a source link" in e for e in errors), errors)

    def test_a_nearby_day_option_needs_evidence(self) -> None:
        path = self.dir / "options.json"
        options = json.loads(path.read_text(encoding="utf-8"))
        options["alternatives"][0]["cities"][0]["nearby"] = [{
            "name": "Sintra",
            "why": "A day trip option",
            "url": "https://example.org/sintra",
        }]
        path.write_text(json.dumps(options), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("/nearby Sintra: no evidence id" in error for error in errors), errors)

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
        self.assertTrue(any("genuinely different entry/exit points" in error for error in errors), errors)

    def test_two_copies_among_three_plans_are_refused(self) -> None:
        path = self.dir / "options.json"
        options = json.loads(path.read_text(encoding="utf-8"))
        options["alternatives"][2]["route"] = options["alternatives"][1]["route"]
        path.write_text(json.dumps(options), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(
            any("all 3 plans need genuinely different entry/exit points" in error for error in errors),
            errors,
        )

    def test_same_cities_but_different_endpoints_is_a_different_plan(self) -> None:
        options = json.loads((self.dir / "options.json").read_text(encoding="utf-8"))
        first = options["alternatives"][0]["route"]
        second = dict(first)
        second["entry"] = "Osaka"
        second["exit"] = "Tokyo"
        self.assertNotEqual(
            full_comparison.route_signature(first),
            full_comparison.route_signature(second),
        )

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

        self.result = render(SLUG, edition="full", _approval_verified=True)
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

    def test_wide_comparisons_become_labelled_cards_on_a_phone(self) -> None:
        self.assertIn("@media(max-width:700px)", self.html)
        self.assertIn('class="options-table responsive-table"', self.html)
        self.assertIn('class="stay-table responsive-table"', self.html)
        self.assertIn('class="cell-value"', self.html)
        for label in ("Option", "Total", "Terms", "Sources", "Type", "Property", "What it has"):
            self.assertIn(f'data-label="{label}"', self.html)

    def test_each_plan_shows_route_highlights_and_providers(self) -> None:
        for phrase in ("Classic first trip", "One-base slow trip", "City contrast",
                       "Senso-ji at opening", "Nishiki market and knife shops",
                       "Kuromon market breakfast", "Providers and sources"):
            self.assertIn(phrase, self.html)
        self.assertEqual(self.html.count("<svg"), 1, "one detailed selected-route atlas")
        self.assertEqual(self.html.count('class="plan-route-line"'), 3,
                         "each narrow plan card has a readable route line")
        self.assertIn('class="provider-table responsive-table"', self.html)
        self.assertIn('class="evidence-table responsive-table"', self.html)
        self.assertIn(".evidence-table td:first-child{white-space:nowrap;", self.html)
        self.assertIn(".plan-card{page-break-before:always", self.html)
        self.assertIn(".city-gallery{page-break-before:always", self.html)
        self.assertIn(".city-card{display:inline-block;width:100%", self.html)
        self.assertIn(".stay-city{page-break-before:auto", self.html)
        self.assertIn(".stay-section>h2,.stay-section>p{display:none}", self.html)
        self.assertIn(".booking-facts div{display:inline}", self.html)
        self.assertIn(".booking-facts b{margin-right:4px}", self.html)
        self.assertIn(".pace-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))", self.html)
        self.assertIn(".item-source{display:none}", self.html)
        self.assertIn(".pace-card,.pace-card .variant,.pace-card li{page-break-inside:auto", self.html)
        self.assertIn(".daycard{font-size:9.5pt;line-height:1.28}", self.html)
        self.assertIn(".daycard .period-block{padding:4px 0;gap:7px}", self.html)
        self.assertIn(".plan-card details,.city-card details{display:none}", self.html)
        self.assertIn(".city-card .city-visual.source-only{display:none}", self.html)

    def test_city_gallery_is_destination_agnostic_and_has_hooks_and_links(self) -> None:
        for phrase in ("Cities in play", "Neon scale beside quiet lanes",
                       "Temples, craft and old streets", "Food-first and informal",
                       "Things to do and source links", "View city photo"):
            self.assertIn(phrase, self.html)
        self.assertIn(".image-gallery figure{page-break-inside:avoid", self.html)
        self.assertIn('<section class="stay-section">', self.html)
        self.assertEqual(self.html.count('class="city-card"'), 3)
        self.assertIn('class="print-activity-gallery"', self.html)
        self.assertIn(".print-activity-gallery{display:block;page-break-before:auto", self.html)
        self.assertIn(
            ".print-activity-city{display:block;width:100%;margin:0 0 10px;"
            "page-break-inside:auto;break-inside:auto}",
            self.html,
        )
        self.assertGreaterEqual(self.html.count('class="print-activity-city"'), 1)
        self.assertEqual(self.result["cities"], 3)

    def test_the_cheapest_plan_is_labelled_without_implying_it_is_best(self) -> None:
        self.assertIn("Lowest total", self.html)
        card = self.html.split('data-plan-id="opt-kyoto-slow"', 1)[1].split("</article>", 1)[0]
        self.assertIn("Lowest total", card)

    def test_a_city_shared_by_two_plans_keeps_each_plans_pitch(self) -> None:
        card = self.html.split('data-city="Tokyo"', 1)[1].split("</article>", 1)[0]
        self.assertIn("Plan A · 4 night(s)", card)
        self.assertIn("Plan C · 3 night(s)", card)
        self.assertIn("Neon scale beside quiet lanes", card)
        self.assertIn("Fast first city energy", card)

    def test_a_shared_city_uses_the_stay_window_for_each_plan(self) -> None:
        trip_dir = self.root / "data" / "trips" / SLUG
        stays_path = trip_dir / "stays.json"
        stays_path.write_text(json.dumps({
            "schema": 2,
            "stays": [
                {
                    "city": "Tokyo", "checkin": "2027-03-21", "checkout": "2027-03-25",
                    "nights": 4, "party": 2, "currency": "EUR",
                    "choice": {
                        "kind": "apartment", "name": "Four-night flat",
                        "url": "https://example.org/stay-four", "price_complete": True,
                        "effective": {"total": 400},
                    },
                    "candidates": [{
                        "kind": "apartment", "name": "Four-night flat",
                        "provider": "Example", "total": 400, "book_url": "https://example.org/stay-four",
                        "cancellation": "free cancellation", "price_complete": True,
                    }],
                },
                {
                    "city": "Tokyo", "checkin": "2027-03-21", "checkout": "2027-03-24",
                    "nights": 3, "party": 2, "currency": "EUR",
                    "choice": {
                        "kind": "hotel", "name": "Three-night hotel",
                        "url": "https://example.org/stay-three", "price_complete": True,
                        "effective": {"total": 300},
                    },
                    "candidates": [{
                        "kind": "hotel", "name": "Three-night hotel",
                        "provider": "Example", "total": 300, "book_url": "https://example.org/stay-three",
                        "cancellation": "free cancellation", "price_complete": True,
                    }],
                },
            ],
        }), encoding="utf-8")
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        html = (trip_dir / "trip.html").read_text(encoding="utf-8")
        card = html.split('data-city="Tokyo"', 1)[1].split("</article>", 1)[0]
        plan_a = card.split("Plan A · 4 night(s)", 1)[1].split("</div></div>", 1)[0]
        plan_c = card.split("Plan C · 3 night(s)", 1)[1].split("</div></div>", 1)[0]
        self.assertIn("Four-night flat", plan_a)
        self.assertNotIn("Three-night hotel", plan_a)
        self.assertIn("Three-night hotel", plan_c)

    def test_optional_parameters_are_visible_and_change_the_same_generic_plan(self) -> None:
        request_path = self.root / "data" / "trips" / SLUG / "request.json"
        request = json.loads(request_path.read_text(encoding="utf-8"))
        request["parameters"] = {
            "pace": "balanced, one anchor per day",
            "interests": ["food", "craft"],
            "must_haves": ["no shared dorm"],
            "deal_breakers": ["six-hour bus"],
            "stay_preferences": "private room with a kitchen",
            "lodging_types": ["hotel", "apartment", "private room"],
            "transport": "rail when under four hours",
            "accessibility": "step-free access when possible",
            "dietary": "vegetarian",
            "notes": "avoid a hotel change after the first city",
        }
        request_path.write_text(json.dumps(request), encoding="utf-8")
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")
        for phrase in ("Travel brief", "balanced, one anchor per day", "food, craft",
                       "no shared dorm", "private room with a kitchen",
                       "hotel, apartment, private room", "rail when under four hours",
                       "step-free access when possible", "vegetarian",
                       "avoid a hotel change after the first city"):
            self.assertIn(phrase, html)

    def test_the_coverage_matrix_keeps_checked_and_blocked_lanes_visible(self) -> None:
        for phrase in ("Research coverage", "Getting there", "Events and tickets",
                       "checked", "blocked", "venue calendar requires",
                       "Research log", 'class="research-log"'):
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
