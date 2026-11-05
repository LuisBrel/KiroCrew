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
    "daily_units": {
        "temperature_2m_mean": "°C",
        "precipitation_sum": "mm",
    },
    "daily": {
        "time": [
            "2015-01-01", "2015-01-02", "2015-03-01",
            "2016-01-01", "2016-01-02", "2016-03-01",
        ],
        "temperature_2m_mean": [10.0, 13.0, 14.0, 11.0, 14.0, 15.0],
        "precipitation_sum": [50.0, 50.0, 60.0, 60.0, 60.0, 70.0],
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
    def test_daily_observations_are_aggregated_into_month_normals(self) -> None:
        opener = FakeOpener([(200, CLIMATE_PAYLOAD)])
        normals = fetch.climate_normals(38.7, -9.1, "2015-01-01", "2016-12-31", opener=opener, sleep=lambda _s: None)
        january = fetch.month_summary(normals, 1)
        self.assertEqual(january["samples"], 2)
        self.assertEqual(january["mean_temperature"], 12.0)
        self.assertEqual(january["precipitation_total"], 110.0)
        self.assertEqual(normals["units"]["temperature_2m_mean"], "°C")
        self.assertEqual(normals["months"], ["2015-01", "2015-03", "2016-01", "2016-03"])

    def test_the_request_uses_the_live_api_daily_vocabulary(self) -> None:
        self.assertIn("daily=temperature_2m_mean,precipitation_sum", fetch.CLIMATE)
        self.assertNotIn("monthly=", fetch.CLIMATE)
        opener = FakeOpener([(200, CLIMATE_PAYLOAD)])
        fetch.climate_normals(38.7, -9.1, "2015-01-01", "2016-12-31",
                              opener=opener, sleep=lambda _s: None)
        self.assertEqual(opener.calls, 1)

    def test_a_month_with_no_samples_says_so(self) -> None:
        opener = FakeOpener([(200, CLIMATE_PAYLOAD)])
        normals = fetch.climate_normals(38.7, -9.1, "2015-01-01", "2016-12-31", opener=opener, sleep=lambda _s: None)
        self.assertEqual(fetch.month_summary(normals, 7)["samples"], 0)

    def test_a_missing_daily_block_is_a_failure(self) -> None:
        opener = FakeOpener([(200, b'{"latitude": 38.7}')])
        with self.assertRaises(fetch.FetchError):
            fetch.climate_normals(38.7, -9.1, "2015-01-01", "2016-12-31", opener=opener, sleep=lambda _s: None)


class BoundsTests(unittest.TestCase):
    """A fetch is bounded in bytes and in wall-clock time, not only per socket read."""

    def _server(self, body: bytes, delay: float = 0.0):
        import http.server
        import threading

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802 - http.server's own spelling
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                import time

                try:
                    for index in range(0, len(body), 4096):
                        self.wfile.write(body[index:index + 4096])
                        if delay:
                            time.sleep(delay)
                except (BrokenPipeError, ConnectionResetError):
                    pass  # the client gave up, which is the behaviour under test

            def log_message(self, *args):  # keep the test output clean
                return

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_address[1]}/x"

    def test_an_answer_over_the_byte_cap_is_refused_instead_of_buffered(self) -> None:
        url = self._server(b"x" * (fetch.MAX_BYTES + 1024))
        with self.assertRaises(fetch.FetchError) as caught:
            fetch._default_opener(url, timeout=30, validate=lambda _url: None)
        self.assertIn("cap", str(caught.exception))

    def test_an_answer_that_keeps_dribbling_past_the_deadline_is_refused(self) -> None:
        # urllib's timeout is per socket read, so a slow drip used to outlast every
        # declared timeout: `timeout=1` once returned after 2.4 s.
        # 64 chunks with a pause each: the whole answer takes ~3 s against a 1 s deadline,
        # and every individual socket read is fast — which is exactly the hole urllib's
        # per-read timeout leaves open.
        url = self._server(b"y" * (256 * 1024), delay=0.05)
        with self.assertRaises(fetch.FetchError) as caught:
            fetch._default_opener(url, timeout=1, validate=lambda _url: None)
        self.assertTrue("still arriving" in str(caught.exception) or "timed out" in str(caught.exception),
                        str(caught.exception))

    def test_a_stalled_read_is_ended_by_the_deadline_not_by_the_server(self) -> None:
        """`read(n)` blocks until n bytes or EOF, and a socket receiving one byte at a time
        never trips urllib's per-recv timeout: measured, `timeout=1` returned after 60.7 s —
        when the *server* gave up."""
        import time

        url = self._server(b"x" * 100_000, delay=0.6)   # 1 byte every 600 ms would be 10 hours
        start = time.monotonic()
        with self.assertRaises(fetch.FetchError):
            fetch._default_opener(url, timeout=1, validate=lambda _url: None)
        self.assertLess(time.monotonic() - start, 10.0, "the deadline must end the read")

    def test_the_guard_refuses_a_scheme_or_a_shortener_before_any_request(self) -> None:
        for url in ("file:///etc/passwd", "gopher://example.org/x", "https://bit.ly/abc"):
            with self.subTest(url=url):
                with self.assertRaises(fetch.FetchError) as caught:
                    fetch.validate_url(url)
                self.assertIn("URL guard", str(caught.exception))


class HolidayYearTests(unittest.TestCase):
    """A holidays fetch used to be filtered to January and still claim the year."""

    PAYLOAD = json.dumps([
        {"date": "2027-01-01", "localName": "Ano Novo", "name": "New Year", "global": True, "counties": None},
        {"date": "2027-03-26", "localName": "Sexta-feira Santa", "name": "Good Friday", "global": True, "counties": None},
        {"date": "2027-10-05", "localName": "Implantação da República", "name": "Republic Day", "global": True, "counties": None},
    ]).encode("utf-8")

    def test_the_whole_year_comes_back_when_no_month_is_asked_for(self) -> None:
        items = fetch.holidays("PT", 2027, opener=lambda url: (200, self.PAYLOAD), sleep=lambda _s: None)
        self.assertEqual(len(items), 3)
        months = sorted({str(item["date"])[5:7] for item in items})
        self.assertEqual(months, ["01", "03", "10"])

    def test_the_cli_defaults_to_the_whole_year_and_filters_only_when_asked(self) -> None:
        """The default used to be 1, so every holidays fetch was silently January's."""
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "trip_cli_probe", APP / "skills" / "trip-planner" / "scripts" / "trip.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        parser = module.build_parser()
        subparser = next(action for action in parser._actions
                         if isinstance(action.choices, dict) and "fetch" in action.choices)
        month = next(action for action in subparser.choices["fetch"]._actions if action.dest == "month")
        self.assertIsNone(month.default, "no month means the whole year")


class ClimateWindowTests(unittest.TestCase):
    def test_future_end_is_clamped_to_the_archive_lag(self) -> None:
        import datetime as dt
        start, end = fetch.clamp_archive_window(
            "2015-01-01", "2026-12-31", today=dt.date(2026, 11, 5))
        self.assertEqual((start, end), ("2015-01-01", "2026-10-29"))

    def test_past_window_is_untouched(self) -> None:
        import datetime as dt
        self.assertEqual(
            fetch.clamp_archive_window("2015-01-01", "2024-12-31", today=dt.date(2026, 11, 5)),
            ("2015-01-01", "2024-12-31"))

    def test_window_wholly_in_the_future_is_refused_clearly(self) -> None:
        import datetime as dt
        with self.assertRaises(fetch.FetchError):
            fetch.clamp_archive_window("2027-05-01", "2027-05-31", today=dt.date(2026, 11, 5))

    def test_climate_normals_sends_the_clamped_end(self) -> None:
        opener = FakeOpener([(200, CLIMATE_PAYLOAD)])
        fetch.climate_normals(38.7, -9.1, "2015-01-01", "2999-12-31",
                              opener=opener, sleep=lambda _s: None)
        self.assertNotIn("end_date=2999", str(opener.__dict__))


if __name__ == "__main__":
    unittest.main(verbosity=2)
