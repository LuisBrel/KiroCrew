"""The route atlas keeps geography, transfers and city context in one offline SVG."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from render_route_svg import route_svg  # noqa: E402


class RouteAtlasTests(unittest.TestCase):
    def test_coordinates_create_a_city_ledger_with_transfers_and_day_trips(self) -> None:
        svg = route_svg({
            "entry": "Tokyo Narita",
            "exit": "Kansai Airport",
            "stops": [
                {
                    "place": "Tokyo", "nights": 3, "coords": [35.68, 139.76],
                    "start": "2027-03-21", "end": "2027-03-24",
                    "theme": "arrival and old Tokyo", "day_trips": ["Kamakura"],
                },
                {
                    "place": "Kyoto", "nights": 4, "coords": [35.01, 135.77],
                    "start": "2027-03-24", "end": "2027-03-28",
                    "theme": "temples and markets", "day_trips": ["Nara", "Uji"],
                },
            ],
            "legs": [{
                "from": "Tokyo", "to": "Kyoto", "mode": "rail",
                "minutes": 140, "travel_day": True,
            }],
        }, title="Tokyo to Kyoto")
        for phrase in (
            "<svg", "City ledger", "Tokyo", "Kyoto", "3 nights",
            "2027-03-21 → 2027-03-24", "Kamakura", "Nara · Uji",
            "RAIL · 2 h 20 min · travel day", "OpenStreetMap contributors",
            "ENTRY · Tokyo Narita", "EXIT · Kansai Airport",
            'data-city-label="Tokyo"', 'data-city-label="Kyoto"',
            "Tokyo · 3 nights", "Schematic geographic view",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, svg)

    def test_without_coordinates_it_is_an_order_strip_not_a_fake_map(self) -> None:
        svg = route_svg({
            "stops": [
                {"place": "Lisbon", "nights": 4},
                {"place": "Porto", "nights": 3},
            ],
            "legs": [{"from": "Lisbon", "to": "Porto", "mode": "rail", "minutes": 180, "travel_day": True}],
        })
        self.assertIn("ordered journey", svg)
        self.assertNotIn("OpenStreetMap contributors", svg)
        self.assertIn('data-city-label="Lisbon"', svg)
        self.assertIn('data-city-label="Porto"', svg)

    def test_each_inline_svg_gets_a_unique_arrow_marker(self) -> None:
        first = route_svg({"stops": [{"place": "A", "nights": 2}, {"place": "B", "nights": 2}]}, title="A")
        second = route_svg({"stops": [{"place": "A", "nights": 2}, {"place": "C", "nights": 2}]}, title="C")
        self.assertNotEqual(
            first.split('id="', 1)[1].split('"', 1)[0],
            second.split('id="', 1)[1].split('"', 1)[0],
        )


if __name__ == "__main__":
    unittest.main()
