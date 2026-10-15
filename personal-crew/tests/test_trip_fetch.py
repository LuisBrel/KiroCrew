"""The keyless fetchers: offline, bounded, and honest about failure."""

from __future__ import annotations

import json
import sys
import unittest
import urllib.error
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))

from tripdesk import fetch  # noqa: E402

HOLIDAY_PAYLOAD = json.dumps([
    {"date": "2027-01-01", "localName": "Ano Novo", "name": "New Year", "global": True, "counties": None},
    {"date": "2027-04-25", "localName": "Dia da Liberdade", "name": "Freedom Day", "global": True, "counties": None},
]).encode("utf-8")

CLIMATE_PAYLOAD = json.dumps({
    "temperature_2m_mean_units": "°C",
    "precipitation_sum_units": "mm",
    "monthly": {
        "time": ["2015-01-01", "2015-03-01", "2016-01-01", "2016-03-01"],
        "temperature_2m_mean": [11.5, 14.0, 12.5, 15.0],
        "precipitation_sum": [100.0, 60.0, 120.0, 70.0],
    },
}).encode("utf-8")


class FakeOpener:
    def __init__(self, responses):    # responses: list of (status, body) or an exception
        self.responses = list(responses)
        self.calls = 0

    def __call__(self, url: str):
        self.calls += 1
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class HolidayTests(unittest.TestCase):
    def test_holidays_are_returned_as_the_endpoint_states_them(self) -> None:
        opener = FakeOpener([(200, HOLIDAY_PAYLOAD)])
        items = fetch.holidays("PT", 2027, opener=opener, sleep=lambda _s: None)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["date"], "2027-01-01")
        self.assertEqual(items[0]["name"], "Ano Novo")
        self.assertIn("/2027/PT", fetch.HOLIDAYS.format(year=2027, country="PT"))

    def test_a_bad_country_code_is_refused_before_any_request(self) -> None:
        opener = FakeOpener([])
        with self.assertRaises(fetch.FetchError):
            fetch.holidays("P", 2027, opener=opener, sleep=lambda _s: None)
        self.assertEqual(opener.calls, 0)

    def test_a_rate_limit_is_retried_twice_and_then_reported(self) -> None:
        errors = [urllib.error.HTTPError("u", 429, "too many", {}, None) for _ in range(3)]
        opener = FakeOpener(errors)
        with self.assertRaises(fetch.FetchError) as caught:
            fetch.holidays("PT", 2027, opener=opener, sleep=lambda _s: None)
        self.assertIn("429", str(caught.exception))
        self.assertEqual(opener.calls, 3, "one attempt plus the two allowed retries")

    def test_a_retry_can_succeed(self) -> None:
        opener = FakeOpener([urllib.error.HTTPError("u", 503, "busy", {}, None), (200, HOLIDAY_PAYLOAD)])
        items = fetch.holidays("PT", 2027, opener=opener, sleep=lambda _s: None)
        self.assertEqual(len(items), 2)
        self.assertEqual(opener.calls, 2)

    def test_an_unreadable_body_is_reported_not_guessed(self) -> None:
        opener = FakeOpener([(200, b"<html>not json</html>")])
        with self.assertRaises(fetch.FetchError):
            fetch.holidays("PT", 2027, opener=opener, sleep=lambda _s: None)


class ClimateTests(unittest.TestCase):
    def test_month_normals_average_the_years_asked_for(self) -> None:
        opener = FakeOpener([(200, CLIMATE_PAYLOAD)])
        normals = fetch.climate_normals(38.7, -9.1, "2015-01-01", "2016-12-31", opener=opener, sleep=lambda _s: None)
        january = fetch.month_summary(normals, 1)
        self.assertEqual(january["samples"], 2)
        self.assertEqual(january["mean_temperature"], 12.0)
        self.assertEqual(january["precipitation_total"], 220.0)
        self.assertEqual(normals["units"]["temperature_2m_mean"], "°C")

    def test_a_month_with_no_samples_says_so(self) -> None:
        opener = FakeOpener([(200, CLIMATE_PAYLOAD)])
        normals = fetch.climate_normals(38.7, -9.1, "2015-01-01", "2016-12-31", opener=opener, sleep=lambda _s: None)
        self.assertEqual(fetch.month_summary(normals, 7)["samples"], 0)

    def test_a_missing_monthly_block_is_a_failure(self) -> None:
        opener = FakeOpener([(200, b'{"latitude": 38.7}')])
        with self.assertRaises(fetch.FetchError):
            fetch.climate_normals(38.7, -9.1, "2015-01-01", "2016-12-31", opener=opener, sleep=lambda _s: None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
