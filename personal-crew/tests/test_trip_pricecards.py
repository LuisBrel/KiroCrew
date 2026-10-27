"""Price cards: the search prepared for the user, and never a price in it."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
CLI = SCRIPTS / "trip.py"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import pricecards  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"
CURRENCY_AMOUNT = re.compile(r"(?:€|\$|£|¥)\s?\d|\b(?:EUR|USD|JPY|GBP)\s?\d")


class PriceCardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        from tripdesk import workspace

        data = workspace.load(SLUG)
        self.text = pricecards.build(SLUG, data["request"], data["skeleton"], data["plan"], data["options"])

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_it_names_the_party_the_dates_and_the_route(self) -> None:
        self.assertIn("Barcelona", self.text)
        self.assertIn("2027-03-21", self.text)
        self.assertIn("2027-03-28", self.text)
        self.assertIn("adult", self.text)

    def test_it_has_one_lodging_card_per_stop(self) -> None:
        self.assertIn("## Lodging — Tokyo", self.text)
        self.assertIn("## Lodging — Kyoto", self.text)

    def test_it_carries_no_price_at_all(self) -> None:
        self.assertIsNone(
            CURRENCY_AMOUNT.search(self.text),
            "a price card with a number in it is a guess with a layout",
        )

    def test_it_says_what_to_read_and_where_the_number_goes(self) -> None:
        self.assertIn("owner-read", self.text)
        self.assertIn("taxes and fees are included", self.text)
        self.assertIn("sponsored row is not a ranking result", self.text)

    def test_it_prepares_a_multi_site_comparison(self) -> None:
        for site in ("Google Flights", "Opodo", "Skyscanner", "Booking.com", "Airbnb"):
            self.assertIn(site, self.text)
        self.assertIn("Prime/member price", self.text)
        self.assertIn("cleaning and service fees", self.text)

    def test_it_states_that_a_block_is_the_end_of_the_attempt(self) -> None:
        self.assertIn("prove you are human", self.text)
        self.assertIn("works around it", self.text)

    def test_the_cli_writes_the_file(self) -> None:
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(
            [sys.executable, "-B", str(CLI), "pricecards", SLUG],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        written = self.root / payload["pricecards"]
        self.assertTrue(written.is_file())
        self.assertIsNone(CURRENCY_AMOUNT.search(written.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
