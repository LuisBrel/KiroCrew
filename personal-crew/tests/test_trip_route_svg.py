"""The route atlas keeps geography, transfers and city context in one offline SVG."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from render_route_svg import route_svg, route_stops_with_date_windows  # noqa: E402
from render_trip_artifact import _route_stop_cards  # noqa: E402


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

    def test_ledger_wraps_long_theme_and_all_day_trip_names_inside_the_card(self) -> None:
        svg = route_svg({
            "stops": [{
                "place": "Tokyo",
                "nights": 6,
                "coords": [35.68, 139.76],
                "start": "2027-03-21",
                "end": "2027-03-27",
                "theme": (
                    "A first Japan trip with serious anime, food, craft and "
                    "neighbourhood depth across several districts"
                ),
                "day_trips": ["Chichibu", "Oarai", "Kamakura", "Enoshima"],
            }],
        }, title="Tokyo")
        self.assertIn('height="132"', svg)
        self.assertIn(
            'data-day-trips="Day trips: Chichibu · Oarai · Kamakura · Enoshima"',
            svg,
        )
        self.assertIn("neighbourhood depth across several", svg)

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

    def test_arrival_dates_and_nights_fill_route_date_windows(self) -> None:
        skeleton = {
            "stops": [
                {"place": "Tokyo", "nights": 4},
                {"place": "Hakone", "nights": 2},
            ],
            "legs": [
                {
                    "from": "Barcelona", "to": "Tokyo", "mode": "air",
                    "minutes": 1110, "arrival_date": "2027-03-21",
                },
                {
                    "from": "Tokyo", "to": "Hakone", "mode": "rail",
                    "minutes": 100, "arrival_date": "2027-03-25",
                },
            ],
        }
        stops = route_stops_with_date_windows(skeleton)
        self.assertEqual(stops[0]["start"], "2027-03-21")
        self.assertEqual(stops[0]["end"], "2027-03-25")
        self.assertEqual(stops[1]["start"], "2027-03-25")
        self.assertEqual(stops[1]["end"], "2027-03-27")
        html = _route_stop_cards(stops)
        self.assertIn("2027-03-21 → 2027-03-25", html)
        self.assertIn("2027-03-25 → 2027-03-27", html)
        self.assertNotIn("dates not recorded", html)

    def test_route_date_windows_stay_unrecorded_without_a_supported_start(self) -> None:
        stops = route_stops_with_date_windows({
            "stops": [{"place": "Tokyo", "nights": 4}],
            "legs": [{"from": "Barcelona", "to": "Tokyo", "mode": "air"}],
        })
        self.assertNotIn("start", stops[0])
        self.assertNotIn("end", stops[0])
        self.assertIn("dates not recorded", _route_stop_cards(stops))

    def test_each_inline_svg_gets_a_unique_arrow_marker(self) -> None:
        first = route_svg({"stops": [{"place": "A", "nights": 2}, {"place": "B", "nights": 2}]}, title="A")
        second = route_svg({"stops": [{"place": "A", "nights": 2}, {"place": "C", "nights": 2}]}, title="C")
        self.assertNotEqual(
            first.split('id="', 1)[1].split('"', 1)[0],
            second.split('id="', 1)[1].split('"', 1)[0],
        )

    def test_route_summary_counts_day_trip_leads_not_ambiguous_transfer_flags(self) -> None:
        svg = route_svg({
            "stops": [
                {"place": "Tokyo", "nights": 3, "day_trips": ["Kamakura", "Nikko"]},
                {"place": "Kyoto", "nights": 4, "day_trips": ["Uji"]},
            ],
            "legs": [{"from": "Tokyo", "to": "Kyoto", "mode": "rail", "minutes": 140}],
        })
        self.assertIn("2 stops · 7 nights · 3 day-trip leads", svg)
        self.assertNotIn("0 travel days", svg)

    def test_a_malformed_day_trip_value_is_not_counted_character_by_character(self) -> None:
        svg = route_svg({
            "stops": [{"place": "Tokyo", "nights": 3, "day_trips": "Kamakura"}],
            "legs": [],
        })
        self.assertIn("1 stop · 3 nights · 0 day-trip leads", svg)

    def test_a_multi_stop_atlas_leaves_transfers_to_the_table(self) -> None:
        stops = [
            {"place": "A", "nights": 2, "coords": [35.0, 139.0]},
            {"place": "B", "nights": 2, "coords": [35.1, 139.2]},
            {"place": "C", "nights": 2, "coords": [35.0, 135.8]},
            {"place": "D", "nights": 2, "coords": [34.7, 135.5]},
            {"place": "E", "nights": 2, "coords": [34.4, 132.5]},
        ]
        legs = [
            {"from": left["place"], "to": right["place"], "mode": "rail", "minutes": 180,
             "travel_day": True}
            for left, right in zip(stops, stops[1:])
        ]
        svg = route_svg({"stops": stops, "legs": legs}, title="Long route")
        self.assertIn("City ledger", svg)
        self.assertNotIn(">RAIL ·", svg)


if __name__ == "__main__":
    unittest.main()
