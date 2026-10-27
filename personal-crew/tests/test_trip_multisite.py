"""Trip Desk asks for a real multi-site scan instead of one headline price."""

from __future__ import annotations

import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
TRIP = APP / "skills" / "trip-planner"
TRANSPORT = (TRIP / "references" / "transport-and-passes.md").read_text(encoding="utf-8")
LODGING = (TRIP / "references" / "lodging.md").read_text(encoding="utf-8")
INDEX = (APP / "vendor-skills" / "ego-browser" / "references" / "sites" / "README.md").read_text(encoding="utf-8")
AGENT = __import__("json").loads((APP / "agents" / "personal-assistant.json").read_text(encoding="utf-8"))


class MultiSiteContractTests(unittest.TestCase):
    def test_flight_scan_names_three_sources_and_the_price_basis(self) -> None:
        for phrase in (
            "Google Flights, Opodo and Skyscanner",
            "same airports, dates",
            "same airports, dates,\nnon-stop preference, cabin and traveller count",
            "Prime/member headline",
            "sponsored placements",
            "per-person fare never becomes a party total by assumption",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, TRANSPORT)

    def test_stay_scan_names_two_sources_and_the_fee_terms(self) -> None:
        self.assertNotIn("Booking.com is the only lodging site", LODGING)
        for phrase in (
            "Booking.com and Airbnb",
            "whole-stay total",
            "cleaning, service and mandatory fees",
            "property's direct\npage for finalists",
            "fee breakdown",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, LODGING)

    def test_opodo_is_indexed_as_a_first_class_site_pack(self) -> None:
        self.assertIn("| Opodo | `references/sites/opodo.md` |", INDEX)

    def test_the_agent_requires_a_tool_receipt_before_quoting_travel_workflow(self) -> None:
        prompt = AGENT["prompt"]
        self.assertIn("Do not call a skill_search tool", prompt)
        self.assertIn("actually call fs_read on the matching trip-planner reference and site pack", prompt)
        self.assertIn("successful tool result is required", prompt)
        self.assertIn("never claim you read a file without one", prompt)

    def test_travel_capable_assistant_is_pinned_to_the_verified_local_route(self) -> None:
        self.assertEqual(AGENT["model"], "local-models/qwen3.8-27b-solstice-oq4e")


if __name__ == "__main__":
    unittest.main(verbosity=2)
