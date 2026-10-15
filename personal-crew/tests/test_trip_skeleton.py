"""The skeleton rules: nights, travel days, open jaw, arrival day."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))

from tripdesk import skeleton as sk  # noqa: E402


def two_city(leg_minutes: int = 140, kyoto_nights: int = 3, **kwargs) -> dict:
    skel = sk.empty("multi_city", "Tokyo", "Osaka")
    skel["stops"] = [sk.stop("Tokyo", 4), sk.stop("Kyoto", kyoto_nights)]
    skel["legs"] = [sk.leg("Tokyo", "Kyoto", mode="rail", minutes=leg_minutes, tz_offset="+09:00", **kwargs)]
    return skel


class SkeletonTests(unittest.TestCase):
    def test_a_sane_multi_city_skeleton_passes(self) -> None:
        self.assertEqual(sk.validate(two_city()), [])

    def test_one_night_is_refused(self) -> None:
        skel = two_city(leg_minutes=60, kyoto_nights=1)
        self.assertTrue(any("1 night" in p for p in sk.validate(skel)))

    def test_a_long_leg_needs_three_nights(self) -> None:
        skel = two_city(leg_minutes=140, kyoto_nights=2)
        self.assertTrue(any("3 needed" in p for p in sk.validate(skel)))

    def test_an_arrival_anchor_after_a_long_transfer_is_refused(self) -> None:
        skel = two_city(leg_minutes=200, arrival_anchor=True)
        problems = sk.validate(skel)
        self.assertTrue(any("lands on an anchor" in p for p in problems))
        # the constructor marks a long leg as absorbing a day; strip that and it must complain
        skel["legs"][0]["travel_day"] = False
        self.assertTrue(any("absorb" in p for p in sk.validate(skel)))

    def test_a_leg_without_a_time_zone_offset_is_refused(self) -> None:
        skel = two_city()
        skel["legs"][0]["tz_offset"] = None
        self.assertTrue(any("time zone offset" in p for p in sk.validate(skel)))

    def test_the_arrival_day_must_be_light(self) -> None:
        skel = two_city()
        skel["stops"][0]["arrival_day_light"] = False
        self.assertTrue(any("arrival day must be light" in p for p in sk.validate(skel)))

    def test_open_jaw_needs_two_different_endpoints(self) -> None:
        skel = two_city()
        skel["shape"] = "open_jaw"
        skel["entry"] = skel["exit"] = "Tokyo"
        self.assertTrue(any("different entry and exit" in p for p in sk.validate(skel)))
        skel["exit"] = "Osaka"
        self.assertEqual([p for p in sk.validate(skel) if "entry" in p], [])

    def test_single_base_means_one_stop(self) -> None:
        skel = two_city()
        skel["shape"] = "single_base"
        self.assertTrue(any("single_base means one stop" in p for p in sk.validate(skel)))

    def test_multi_city_needs_two_stops(self) -> None:
        skel = two_city()
        skel["stops"] = skel["stops"][:1]
        self.assertTrue(any("at least two stops" in p for p in sk.validate(skel)))

    def test_the_last_night_cannot_be_the_departure_day(self) -> None:
        skel = two_city()
        skel["departure_day_is_last_night"] = True
        self.assertTrue(any("before the departure day" in p for p in sk.validate(skel)))

    def test_a_leg_naming_a_place_that_is_not_a_stop_is_refused(self) -> None:
        skel = two_city()
        skel["legs"][0]["to"] = "Nara"
        self.assertTrue(any("not a stop" in p for p in sk.validate(skel)))

    def test_an_inbound_leg_may_start_at_the_declared_origin(self) -> None:
        skel = two_city()
        skel["origin"] = "Barcelona"
        skel["legs"].insert(1, sk.leg("Barcelona", "Tokyo", mode="air", minutes=900, tz_offset="+01:00 → +09:00"))
        self.assertEqual([p for p in sk.validate(skel) if "not a stop" in p], [])

    def test_a_leg_from_an_undeclared_place_is_still_refused(self) -> None:
        skel = two_city()
        skel["origin"] = "Barcelona"
        skel["legs"].append(sk.leg("Madrid", "Kyoto", mode="air", minutes=60, tz_offset="+01:00"))
        self.assertTrue(any("Madrid -> Kyoto" in p for p in sk.validate(skel)))

    def test_summary_counts_nights_and_travel_days(self) -> None:
        skel = two_city(leg_minutes=200)
        summary = sk.summary(skel)
        self.assertEqual(summary["nights"], 7)
        self.assertEqual(summary["travel_days"], 1)
        self.assertTrue(summary["usable"])
        self.assertFalse(sk.summary(two_city(leg_minutes=140, kyoto_nights=2))["usable"])


class LongArrivalTests(unittest.TestCase):
    """The nights rule follows the journey that got there, not the last leg written."""

    def _skeleton(self) -> dict:
        skel = sk.empty("multi_city", "Lisbon", "Lisbon")
        skel["stops"] = [
            {"place": "Lisbon", "nights": 2, "tz": "Europe/Lisbon", "arrival_day_light": True},
            {"place": "Sintra", "nights": 2, "tz": "Europe/Lisbon"},
            {"place": "Lisbon", "nights": 2, "tz": "Europe/Lisbon"},
        ]
        skel["legs"] = [
            {"from": "home", "to": "Lisbon", "mode": "air", "minutes": 1000, "tz_offset": "+00:00", "travel_day": True},
            {"from": "Lisbon", "to": "Sintra", "mode": "rail", "minutes": 40, "tz_offset": "+00:00"},
            {"from": "Sintra", "to": "Lisbon", "mode": "rail", "minutes": 40, "tz_offset": "+00:00"},
        ]
        return skel

    def test_a_long_arrival_is_not_masked_by_a_later_short_hop_into_the_same_place(self) -> None:
        problems = sk.validate(self._skeleton())
        self.assertTrue(any("Lisbon has 2 night(s); 3 needed" in p for p in problems), problems)

    def test_the_same_place_reached_by_a_short_hop_only_keeps_two_nights(self) -> None:
        skel = self._skeleton()
        skel["legs"][0]["minutes"] = 100
        skel["legs"][0]["travel_day"] = False
        problems = [p for p in sk.validate(skel) if "Lisbon has" in p]
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
