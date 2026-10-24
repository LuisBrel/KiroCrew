"""Comparing somewhere to sleep across types: the arithmetic, and the trade-offs."""

from __future__ import annotations

import json
import os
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
from tripdesk import stay  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"
AS_OF = "2026-10-15"


def price(amount: float, currency: str = "EUR") -> dict:
    return {"amount": amount, "currency": currency, "as_of": AS_OF, "source": "read in this pass"}


class CandidateTests(unittest.TestCase):
    def test_a_candidate_needs_a_known_kind(self) -> None:
        with self.assertRaises(stay.StayError):
            stay.candidate("spaceship", "X", price=price(100), basis="per_stay", nights=3, party=2)

    def test_a_candidate_without_a_basis_cannot_be_compared(self) -> None:
        with self.assertRaises(stay.StayError) as caught:
            stay.candidate("hostel", "Dorm", price=price(30), basis="", nights=3, party=2)
        self.assertIn("basis must be one of", str(caught.exception))

    def test_a_price_needs_a_currency_and_a_date(self) -> None:
        with self.assertRaises(stay.StayError):
            stay.candidate("hotel", "H", price={"amount": 100}, basis="per_stay", nights=3, party=2)
        with self.assertRaises(stay.StayError):
            stay.candidate("hotel", "H", price={"amount": 100, "currency": "EUR"}, basis="per_stay", nights=3, party=2)

    def test_a_fee_in_another_currency_is_refused(self) -> None:
        with self.assertRaises(stay.StayError) as caught:
            stay.candidate("apartment", "A", price=price(400), basis="per_stay", nights=4, party=2,
                           fees={"amount": 60, "currency": "USD", "note": "cleaning"})
        self.assertIn("the fee is in USD", str(caught.exception))

    def test_a_minimum_stay_longer_than_the_trip_is_refused(self) -> None:
        with self.assertRaises(stay.StayError) as caught:
            stay.candidate("apartment", "A", price=price(400), basis="per_stay", nights=3, party=2, min_nights=5)
        self.assertIn("needs 5 nights", str(caught.exception))

    def test_a_dorm_is_shared_unless_it_says_otherwise(self) -> None:
        dorm = stay.candidate("hostel", "Dorm bed", price=price(30), basis="per_person_per_night", nights=3, party=2)
        private = stay.candidate("hostel-private", "Private room", price=price(80), basis="per_night", nights=3, party=2)
        self.assertFalse(dorm["private"])
        self.assertTrue(private["private"])

    def test_a_private_room_is_a_room_to_itself(self) -> None:
        room = stay.candidate("private-room", "Room in a home", price=price(60), basis="per_night",
                              nights=3, party=2)
        self.assertTrue(room["private"])
        for kind in stay.SHARED_ROOM_KINDS:
            with self.subTest(kind=kind):
                cand = stay.candidate(kind, "Shared", price=price(30), basis="per_night", nights=3, party=2)
                self.assertFalse(cand["private"], f"{kind} must start shared, not private")
        stated = stay.candidate("hostel", "Private twin", price=price(70), basis="per_night",
                                nights=3, party=2, private=True)
        self.assertTrue(stated["private"], "a listing that says private is private")

    def test_a_candidate_keeps_its_listing_photo_link(self) -> None:
        image = {
            "url": "https://example.org/listing",
            "alt": "Private room with a desk",
            "credit": "Listing photo",
        }
        room = stay.candidate(
            "private-room", "Room in a home", price=price(60), basis="per_night",
            nights=3, party=2, image=image,
        )
        self.assertEqual(room["image"], image)
        result = stay.verdict(stay.compare([room]))
        self.assertEqual(result["choice"]["image"], image)


class EffectiveCostTests(unittest.TestCase):
    def test_every_basis_lands_on_the_same_footing(self) -> None:
        cases = {
            "per_stay": (400, "per_stay"),
            "per_person": (200, "per_person"),
            "per_night": (100, "per_night"),
            "per_person_per_night": (50, "per_person_per_night"),
        }
        for label, (amount, basis) in cases.items():
            with self.subTest(basis=basis):
                cand = stay.candidate("hotel", label, price=price(amount), basis=basis, nights=4, party=2)
                result = stay.effective(cand)
                self.assertEqual(result["subtotal"], 400.0)
                self.assertEqual(result["per_person"], 200.0)
                self.assertEqual(result["per_night"], 100.0)
                self.assertEqual(result["per_person_per_night"], 50.0)

    def test_fees_are_counted_and_a_deposit_is_only_reported(self) -> None:
        cand = stay.candidate("apartment", "A", price=price(400), basis="per_stay", nights=4, party=2,
                              fees={"amount": 60, "currency": "EUR", "note": "cleaning"},
                              deposit={"amount": 200, "currency": "EUR", "note": "refundable"})
        result = stay.effective(cand)
        self.assertEqual(result["total"], 460.0)
        self.assertEqual(result["fees"], 60.0)
        self.assertEqual(result["deposit"], 200.0)


class CompareTests(unittest.TestCase):
    def build(self) -> list[dict]:
        return [
            stay.candidate("hostel", "LX Hostel", price=price(310), basis="per_stay", nights=4, party=2),
            stay.candidate("apartment", "Campo de Ourique", price=price(329), basis="per_stay", nights=4, party=2),
            stay.candidate("hotel", "Hotel INN Rossio", price=price(378), basis="per_stay", nights=4, party=2),
        ]

    def test_the_cheapest_comes_first_and_each_row_is_ranked(self) -> None:
        comparison = stay.compare(self.build())
        self.assertEqual([row["rank"] for row in comparison["rows"]], [1, 2, 3])
        self.assertEqual(comparison["rows"][0]["name"], "LX Hostel")
        self.assertEqual(comparison["spread"], 68.0)

    def test_mixed_currencies_are_refused_rather_than_added(self) -> None:
        built = self.build()
        built.append(stay.candidate("hotel", "USD deal", price=price(500, "USD"), basis="per_stay", nights=4, party=2))
        with self.assertRaises(stay.StayError):
            stay.compare(built)

    def test_candidates_that_price_a_different_stay_are_refused(self) -> None:
        """A 7-night flat ranked inside a 4-night comparison is a different stay, not a
        cheaper one — and the header carried the first candidate's nights either way."""
        with self.assertRaises(stay.StayError) as caught:
            stay.compare([
                stay.candidate("apartment", "Four nights", price=price(400), basis="per_stay", nights=4, party=2),
                stay.candidate("apartment", "Seven nights", price=price(700), basis="per_stay", nights=7, party=2),
            ])
        self.assertIn("disagree about the stay", str(caught.exception))
        with self.assertRaises(stay.StayError):
            stay.compare([
                stay.candidate("hotel", "For two", price=price(400), basis="per_stay", nights=4, party=2),
                stay.candidate("hotel", "For three", price=price(420), basis="per_stay", nights=4, party=3),
            ])

    def test_a_candidates_file_without_nights_or_party_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            candidates = root / "no-nights.json"
            candidates.write_text(json.dumps({
                "party": 2, "currency": "EUR",
                "candidates": [{"kind": "hotel", "name": "H", "basis": "per_stay", "price": price(400)}],
            }), encoding="utf-8")
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run([sys.executable, "-B", str(CLI), "stay", SLUG, "--candidates", str(candidates)],
                                    capture_output=True, text=True, env=env, cwd=str(APP))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("must state nights", json.loads(result.stdout)["error"])

    def test_nothing_to_compare_is_refused(self) -> None:
        with self.assertRaises(stay.StayError):
            stay.compare([])


class VerdictTests(unittest.TestCase):
    def build(self) -> dict:
        return stay.compare([
            stay.candidate("hostel", "Dorm bed", price=price(25), basis="per_person_per_night", nights=4, party=2),
            stay.candidate("hostel-private", "Private twin", price=price(70), basis="per_night", nights=4, party=2),
            stay.candidate("apartment", "Flat with kitchen", price=price(400), basis="per_stay", nights=4, party=2,
                           kitchen=True, fees={"amount": 45, "currency": "EUR", "note": "cleaning"}),
            stay.candidate("hotel", "Hotel", price=price(520), basis="per_stay", nights=4, party=2),
        ])

    def test_with_no_preferences_the_cheapest_wins(self) -> None:
        result = stay.verdict(self.build())
        self.assertEqual(result["choice"]["name"], "Dorm bed")
        self.assertTrue(any("shared room means a shared room" in note for note in result["notes"]))

    def test_a_private_room_in_a_home_competes_with_a_hotel_room(self) -> None:
        comparison = stay.compare([
            stay.candidate("hostel", "Dorm bed", price=price(25), basis="per_person_per_night", nights=4, party=2),
            stay.candidate("private-room", "Room in a home", price=price(45), basis="per_night", nights=4, party=2),
            stay.candidate("hotel", "Hotel", price=price(120), basis="per_night", nights=4, party=2),
        ])
        result = stay.verdict(comparison, preferences={"private": True})
        self.assertEqual(result["choice"]["kind"], "private-room")
        self.assertEqual(result["choice"]["effective"]["total"], 180.0)
        self.assertEqual([row["kind"] for row in result["disqualified"]], ["hostel"])

    def test_a_private_room_rules_the_dorm_out_and_says_what_it_cost(self) -> None:
        result = stay.verdict(self.build(), preferences={"private": True})
        self.assertEqual(result["choice"]["name"], "Private twin")
        self.assertTrue(any(d["name"] == "Dorm bed" and "shared room" in d["why"] for d in result["disqualified"]))
        self.assertTrue(any("Dorm bed" in note and "cheaper than the choice" in note for note in result["notes"]))

    def test_a_kitchen_preference_leaves_only_the_flat(self) -> None:
        result = stay.verdict(self.build(), preferences={"kitchen": True})
        self.assertEqual(result["choice"]["name"], "Flat with kitchen")
        self.assertEqual(result["eligible"], 1)

    def test_a_nightly_cap_disqualifies_by_price(self) -> None:
        result = stay.verdict(self.build(), preferences={"max_per_night": 100, "private": True})
        totals = {row["name"]: row["effective"]["per_night"] for row in result["rows"]}
        self.assertGreater(totals["Hotel"], 100)
        self.assertTrue(any(d["name"] == "Hotel" and "cap" in d["why"] for d in result["disqualified"]))

    def test_the_food_line_is_named_when_a_kitchen_helps(self) -> None:
        result = stay.verdict(self.build(), preferences={"kitchen": True},
                              food_saving_per_person_per_day=20)
        self.assertTrue(any("kitchen is worth about 20" in note for note in result["notes"]))

    def test_nothing_eligible_is_stated_not_guessed(self) -> None:
        result = stay.verdict(self.build(), preferences={"kitchen": True, "max_per_night": 10})
        self.assertIsNone(result["choice"])
        self.assertIn("nothing satisfied", result["reason"])
        # The same shape the chosen path returns, so a caller never reads a missing key.
        for key in ("why", "notes", "caveat", "disqualified", "rows", "eligible"):
            with self.subTest(key=key):
                self.assertIn(key, result)
        self.assertEqual(result["eligible"], 0)

    def test_the_caveat_says_a_cheapest_is_not_a_best(self) -> None:
        self.assertIn("not a best", stay.verdict(self.build())["caveat"])

    def test_an_incomplete_card_total_cannot_win_a_complete_total_search(self) -> None:
        comparison = stay.compare([
            stay.candidate("apartment", "Airbnb card total", price=price(240),
                           basis="per_stay", nights=4, party=2, price_complete=False),
            stay.candidate("hotel", "Hotel with taxes and fees", price=price(418),
                           basis="per_stay", nights=4, party=2, price_complete=True),
        ])
        result = stay.verdict(comparison, preferences={"require_price_complete": True})
        self.assertEqual(result["choice"]["name"], "Hotel with taxes and fees")
        self.assertTrue(any(
            row["name"] == "Airbnb card total" and "full stay total" in row["why"]
            for row in result["disqualified"]
        ))

    def test_an_unknown_cancellation_cannot_win_a_free_cancellation_search(self) -> None:
        comparison = stay.compare([
            stay.candidate("apartment", "Card total, terms unread", price=price(240),
                           basis="per_stay", nights=4, party=2,
                           cancellation="cancellation not read"),
            stay.candidate("hotel", "Free-cancellation hotel", price=price(418),
                           basis="per_stay", nights=4, party=2,
                           cancellation="free cancellation"),
        ])
        result = stay.verdict(comparison, preferences={"require_free_cancellation": True})
        self.assertEqual(result["choice"]["name"], "Free-cancellation hotel")
        self.assertTrue(any(
            row["name"] == "Card total, terms unread" and "free-cancellation" in row["why"]
            for row in result["disqualified"]
        ))


class CliTests(unittest.TestCase):
    def test_the_cli_compares_a_candidates_file_and_refuses_a_missing_basis(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            candidates = root / "candidates.json"
            candidates.write_text(json.dumps({
                "nights": 4, "party": 2, "currency": "EUR",
                "preferences": {"private": True},
                "candidates": [
                    {"kind": "hostel", "name": "LX Hostel", "basis": "per_stay", "price": price(310)},
                    {"kind": "apartment", "name": "Flat", "basis": "per_stay", "price": price(329), "kitchen": True},
                    {"kind": "hotel", "name": "Hotel", "basis": "per_stay", "price": price(378)},
                ],
            }), encoding="utf-8")
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run([sys.executable, "-B", str(CLI), "stay", SLUG, "--candidates", str(candidates)],
                                    capture_output=True, text=True, env=env, cwd=str(APP))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["table"][0]["name"], "LX Hostel")
            self.assertIsNotNone(payload["verdict"]["choice"])

            candidates.write_text(json.dumps({
                "nights": 4, "party": 2,
                "candidates": [{"kind": "hotel", "name": "No basis", "price": price(378)}],
            }), encoding="utf-8")
            refused = subprocess.run([sys.executable, "-B", str(CLI), "stay", SLUG, "--candidates", str(candidates)],
                                     capture_output=True, text=True, env=env, cwd=str(APP))
            self.assertEqual(refused.returncode, 1)
            self.assertIn("basis", json.loads(refused.stdout)["error"])

    def test_nothing_eligible_is_a_gate_refusal_not_a_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            candidates = root / "candidates.json"
            candidates.write_text(json.dumps({
                "nights": 4, "party": 2, "currency": "EUR", "preferences": {"kitchen": True},
                "candidates": [{"kind": "hostel", "name": "Dorm", "basis": "per_stay", "price": price(310)}],
            }), encoding="utf-8")
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run([sys.executable, "-B", str(CLI), "stay", SLUG, "--candidates", str(candidates)],
                                    capture_output=True, text=True, env=env, cwd=str(APP))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            payload = json.loads(result.stdout)
            self.assertFalse(payload["ok"])
            self.assertIn("nothing satisfied", payload["error"])
            written = json.loads((root / "data" / "trips" / SLUG / "stays.json").read_text(encoding="utf-8"))
            self.assertIsNone(written["choice"])


class CityGroupTests(unittest.TestCase):
    def test_multiple_cities_are_compared_and_rendered_side_by_side(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            candidates = root / "city-stays.json"
            candidates.write_text(json.dumps({
                "stays": [
                    {
                        "plan_id": "opt-fast", "city": "Tokyo",
                        "checkin": "2027-03-21", "checkout": "2027-03-25",
                        "nights": 4, "party": 2, "currency": "EUR",
                        "preferences": {"private": True},
                        "candidates": [
                            {"kind": "hotel", "name": "Tokyo Hotel", "provider": "Booking",
                             "basis": "per_stay", "price": price(420),
                             "book_url": "https://example.org/tokyo-hotel",
                             "included": ["taxes"], "evidence": ["src_0001"]},
                            {"kind": "hostel-private", "name": "Tokyo Hostel Room",
                             "basis": "per_stay", "price": price(300),
                             "book_url": "https://example.org/tokyo-hostel",
                             "evidence": ["src_0001"]},
                            {"kind": "apartment", "name": "Tokyo Flat", "basis": "per_stay",
                             "price": price(390), "fees": {"amount": 40, "currency": "EUR"},
                             "kitchen": True, "terms_url": "https://example.org/tokyo-terms",
                             "evidence": ["src_0001"]},
                        ],
                    },
                    {
                        "plan_id": "opt-slow", "city": "Kyoto",
                        "checkin": "2027-03-25", "checkout": "2027-03-29",
                        "nights": 4, "party": 2, "currency": "EUR",
                        "candidates": [
                            {"kind": "hotel", "name": "Kyoto Hotel", "basis": "per_stay",
                             "price": price(520), "evidence": ["src_0001"]},
                            {"kind": "b&b", "name": "Kyoto B&B", "basis": "per_stay",
                             "price": price(470), "evidence": ["src_0001"]},
                            {"kind": "hostel", "name": "Kyoto Dorm",
                             "basis": "per_person_per_night", "price": price(30),
                             "evidence": ["src_0001"]},
                        ],
                    },
                ],
            }), encoding="utf-8")
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"),
                   "PYTHONDONTWRITEBYTECODE": "1"}
            result = subprocess.run(
                [sys.executable, "-B", str(CLI), "stay", SLUG, "--candidates", str(candidates)],
                capture_output=True, text=True, env=env, cwd=str(APP),
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            payload = json.loads(result.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual([group["city"] for group in payload["city_groups"]],
                             ["Tokyo", "Kyoto"])
            written = json.loads((root / "data" / "trips" / SLUG / "stays.json").read_text())
            self.assertEqual(written["schema"], 2)
            self.assertEqual(len(written["stays"]), 2)
            self.assertEqual(
                [group["plan_id"] for group in written["stays"]],
                ["opt-fast", "opt-slow"],
            )
            tripfix.use_temp_data(root)
            from render_trip_artifact import render

            rendered = render(SLUG, edition="full", _approval_verified=True)
            html = (root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")
            self.assertEqual(rendered["stay_cities"], 2)
            for phrase in ("Places to stay, by city", "Tokyo · 4 night(s)",
                           "Kyoto · 4 night(s)", "Tokyo Hostel Room", "Kyoto B&amp;B",
                           "Book / search", "Terms"):
                self.assertIn(phrase, html)
            self.assertIn('data-testid="chosen-stay"', html)
            self.assertIn("stay-verdict", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
