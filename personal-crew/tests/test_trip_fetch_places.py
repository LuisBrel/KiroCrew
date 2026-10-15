"""Rates, guide context and points of interest: offline, bounded, attributed."""

from __future__ import annotations

import json
import sys
import unittest
import urllib.error
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))

from tripdesk import fetch  # noqa: E402

FX_PAYLOAD = json.dumps({"amount": 1.0, "base": "EUR", "date": "2026-10-15",
                         "rates": {"GBP": 0.8461, "USD": 1.1208}}).encode("utf-8")
WIKI_PAYLOAD = json.dumps({
    "title": "Lisbon",
    "extract": "Lisbon is the capital of Portugal, on the Tagus estuary.",
    "content_urls": {"desktop": {"page": "https://en.wikivoyage.org/wiki/Lisbon"}},
}).encode("utf-8")
OVERPASS_PAYLOAD = json.dumps({"version": 0.6, "elements": [
    {"type": "node", "id": 1, "lat": 38.71, "lon": -9.14, "tags": {"tourism": "museum", "name": "Museu X"}},
    {"type": "node", "id": 2, "lat": 38.712, "lon": -9.141, "tags": {"tourism": "museum"}},
]}).encode("utf-8")


class FakeOpener:
    def __init__(self, responses, record=False):
        self.responses = list(responses)
        self.calls = 0
        self.urls: list[str] = []
        self.record = record

    def __call__(self, url: str):
        self.calls += 1
        if self.record:
            self.urls.append(url)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class FxTests(unittest.TestCase):
    def test_rates_come_back_with_the_publishers_own_date(self) -> None:
        opener = FakeOpener([(200, FX_PAYLOAD)], record=True)
        table = fetch.fx_rates("EUR", ("USD", "GBP"), opener=opener, sleep=lambda _s: None)
        self.assertEqual(table["base"], "EUR")
        self.assertEqual(table["date"], "2026-10-15")
        self.assertEqual(table["rates"]["USD"], 1.1208)
        self.assertIn("EUR", opener.urls[0])

    def test_a_bad_base_or_no_symbols_is_refused_before_any_request(self) -> None:
        opener = FakeOpener([])
        with self.assertRaises(fetch.FetchError):
            fetch.fx_rates("EURO", ("USD",), opener=opener, sleep=lambda _s: None)
        with self.assertRaises(fetch.FetchError):
            fetch.fx_rates("EUR", (), opener=opener, sleep=lambda _s: None)
        self.assertEqual(opener.calls, 0)

    def test_a_rate_table_without_rates_is_a_failure(self) -> None:
        opener = FakeOpener([(200, b'{"amount": 1.0}')])
        with self.assertRaises(fetch.FetchError):
            fetch.fx_rates("EUR", ("USD",), opener=opener, sleep=lambda _s: None)


class WikivoyageTests(unittest.TestCase):
    def test_a_summary_carries_its_licence(self) -> None:
        opener = FakeOpener([(200, WIKI_PAYLOAD)])
        summary = fetch.wikivoyage_summary("Lisbon", opener=opener, sleep=lambda _s: None)
        self.assertIn("capital of Portugal", summary["extract"])
        self.assertEqual(summary["url"], "https://en.wikivoyage.org/wiki/Lisbon")
        self.assertIn("CC BY-SA", summary["licence"])
        self.assertIn("never use it for a price or an hour", summary["licence"])

    def test_an_empty_title_is_refused(self) -> None:
        with self.assertRaises(fetch.FetchError):
            fetch.wikivoyage_summary("   ", opener=FakeOpener([]), sleep=lambda _s: None)

    def test_a_summary_without_an_extract_is_a_failure(self) -> None:
        opener = FakeOpener([(200, b'{"title": "Lisbon"}')])
        with self.assertRaises(fetch.FetchError):
            fetch.wikivoyage_summary("Lisbon", opener=opener, sleep=lambda _s: None)


class PoiTests(unittest.TestCase):
    def test_overpass_never_gets_a_browser_agent(self) -> None:
        # Measured 2026-10-15: a browser UA gets HTTP 406 from Overpass, while a page
        # fetch wants a browser UA. The two must not be the same string.
        self.assertEqual(fetch.user_agent_for(fetch.OVERPASS.format(query="q")), fetch.OVERPASS_UA)
        self.assertEqual(fetch.user_agent_for("https://example.org/page"), fetch.UA)
        self.assertNotEqual(fetch.OVERPASS_UA, fetch.UA)
        self.assertIn("tripdesk", fetch.OVERPASS_UA)

    def test_named_pois_come_back_with_odbl_attribution(self) -> None:
        opener = FakeOpener([(200, OVERPASS_PAYLOAD)], record=True)
        found = fetch.pois(38.71, -9.14, radius_m=500, opener=opener, sleep=lambda _s: None)
        self.assertEqual(len(found), 1, "a POI with no name is not a place a plan can name")
        self.assertEqual(found[0]["name"], "Museu X")
        self.assertIn("OpenStreetMap", found[0]["attribution"])
        self.assertIn("ODbL", found[0]["attribution"])
        self.assertIn("overpass-api.de", opener.urls[0])
        self.assertIn("38.7", opener.urls[0] or "")

    def test_the_bounding_box_widens_with_the_radius(self) -> None:
        small = fetch._bbox(38.71, -9.14, 400)
        large = fetch._bbox(38.71, -9.14, 1600)
        self.assertLess(large[0], small[0])
        self.assertGreater(large[2], small[2])
        self.assertAlmostEqual(small[0], 38.71 - 400 / 111320.0, places=6)

    def test_an_absurd_limit_or_radius_is_refused_before_any_request(self) -> None:
        opener = FakeOpener([])
        with self.assertRaises(fetch.FetchError):
            fetch.pois(38.71, -9.14, limit=500, opener=opener, sleep=lambda _s: None)
        with self.assertRaises(fetch.FetchError):
            fetch.pois(38.71, -9.14, radius_m=99_999, opener=opener, sleep=lambda _s: None)
        self.assertEqual(opener.calls, 0)

    def test_a_busy_service_is_retried_twice_then_reported(self) -> None:
        errors = [urllib.error.HTTPError("u", 502, "bad gateway", {}, None) for _ in range(3)]
        opener = FakeOpener(errors)
        with self.assertRaises(fetch.FetchError) as caught:
            fetch.pois(38.71, -9.14, opener=opener, sleep=lambda _s: None)
        self.assertIn("502", str(caught.exception))
        self.assertEqual(opener.calls, 3)

    def test_a_silent_service_times_out_and_says_so(self) -> None:
        opener = FakeOpener([TimeoutError("read timed out"), TimeoutError("read timed out"), TimeoutError("read timed out")])
        with self.assertRaises(fetch.FetchError) as caught:
            fetch.pois(38.71, -9.14, opener=opener, sleep=lambda _s: None)
        self.assertIn("timed out", str(caught.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
