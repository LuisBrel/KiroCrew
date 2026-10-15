"""Pass versus point-to-point: the arithmetic, and the refusals that keep it honest."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))

from tripdesk import passmath  # noqa: E402

AS_OF = "2026-10-15"


def leg(lid: str, amount: float, *, operator: str = "JR", as_of: str = AS_OF, currency: str = "EUR", source: str = "operator") -> dict:
    return {
        "id": lid,
        "from": "A",
        "to": "B",
        "operator": operator,
        "price": {"amount": amount, "currency": currency, "as_of": as_of, "source": source, "terms": "reserved seat", "total_included": ["seat"]},
    }


def offer(name: str, amount: float, **kw) -> dict:
    base = {
        "name": name,
        "price": {"amount": amount, "currency": "EUR", "as_of": AS_OF, "source": "operator site"},
        "covers": ["l1", "l2", "l3"],
        "excludes": [],
        "supplements": {},
        "seat_reservation_required": [],
    }
    base.update(kw)
    return base


class PassMathTests(unittest.TestCase):
    def test_a_pass_that_beats_the_legs_wins(self) -> None:
        legs = [leg("l1", 120), leg("l2", 110), leg("l3", 90)]
        result = passmath.assess(legs, offer("7-day pass", 200))
        self.assertEqual(result["verdict"], "pass wins")
        self.assertEqual(result["point_to_point_total"], 320.0)
        self.assertEqual(result["pass_total"], 200.0)

    def test_point_to_point_wins_when_the_pass_is_dearer(self) -> None:
        legs = [leg("l1", 60), leg("l2", 55), leg("l3", 40)]
        result = passmath.assess(legs, offer("7-day pass", 300))
        self.assertEqual(result["verdict"], "point-to-point wins")

    def test_a_close_call_says_so_instead_of_picking(self) -> None:
        legs = [leg("l1", 50), leg("l2", 50)]
        result = passmath.assess(legs, offer("pass", 98, covers=["l1", "l2"]))
        self.assertEqual(result["verdict"], "too close to call — decide on flexibility")

    def test_an_excluded_leg_is_paid_in_full_on_top(self) -> None:
        legs = [leg("l1", 50), leg("l2", 400)]
        result = passmath.assess(legs, offer("regional pass", 80, covers=["l1"], excludes=["l2"]))
        self.assertEqual(result["pass_total"], 480.0)
        self.assertEqual(result["point_to_point_total"], 450.0)
        self.assertEqual(result["bought_separately"], ["l2"])
        self.assertEqual(result["verdict"], "point-to-point wins")

    def test_supplements_and_seat_fees_are_counted(self) -> None:
        legs = [leg("l1", 100), leg("l2", 100)]
        result = passmath.assess(
            legs,
            offer(
                "pass",
                120,
                supplements={"l1": 25},
                seat_reservation_required=["l2"],
                seat_reservation_fee={"amount": 8, "currency": "EUR", "as_of": AS_OF, "source": "operator"},
            ),
        )
        self.assertEqual(result["pass_total"], 153.0)
        self.assertTrue(any("seat reservation" in n for n in result["notes"]))

    def test_an_undated_pass_price_is_refused(self) -> None:
        legs = [leg("l1", 100)]
        bad = offer("pass", 80, covers=["l1"])
        del bad["price"]["as_of"]
        with self.assertRaises(passmath.PassMathError):
            passmath.assess(legs, bad)

    def test_an_unattributed_price_is_refused(self) -> None:
        legs = [leg("l1", 100)]
        bad = offer("pass", 80, covers=["l1"])
        del bad["price"]["source"]
        with self.assertRaises(passmath.PassMathError):
            passmath.assess(legs, bad)

    def test_mixed_currencies_are_refused_rather_than_silently_added(self) -> None:
        legs = [leg("l1", 100, currency="JPY"), leg("l2", 100, currency="EUR")]
        with self.assertRaises(passmath.PassMathError):
            passmath.assess(legs, offer("pass", 80))

    def test_ranked_orders_offers_by_their_total(self) -> None:
        legs = [leg("l1", 200), leg("l2", 200)]
        results = passmath.ranked(legs, [offer("dear", 500, covers=["l1", "l2"]), offer("cheap", 100, covers=["l1", "l2"])])
        self.assertEqual([r["offer"] for r in results], ["cheap", "dear"])


class FeeCurrencyTests(unittest.TestCase):
    """A reservation fee is money. It used to be added as a bare number."""

    def _legs(self) -> list[dict]:
        return [leg("l1", 100), leg("l2", 100)]

    def test_a_fee_in_another_currency_is_refused_rather_than_added(self) -> None:
        offer_with_fee = offer("pass", 40, covers=["l1", "l2"], seat_reservation_required=["l1"],
                               seat_reservation_fee={"amount": 800, "currency": "JPY",
                                                     "as_of": AS_OF, "source": "operator"})
        with self.assertRaises(passmath.PassMathError) as caught:
            passmath.assess(self._legs(), offer_with_fee)
        self.assertIn("seat reservation fee is in JPY", str(caught.exception))

    def test_a_fee_in_the_pass_currency_is_counted_once_per_reserved_leg(self) -> None:
        offer_with_fee = offer("pass", 40, covers=["l1", "l2"], seat_reservation_required=["l1"],
                               seat_reservation_fee={"amount": 5, "currency": "EUR",
                                                     "as_of": AS_OF, "source": "operator"})
        result = passmath.assess(self._legs(), offer_with_fee)
        self.assertEqual(result["pass_total"], 45.0)
        self.assertEqual(result["verdict"], "pass wins")

    def test_a_fee_with_no_currency_is_refused_like_every_other_amount(self) -> None:
        offer_with_fee = offer("pass", 40, covers=["l1", "l2"], seat_reservation_required=["l1"],
                               seat_reservation_fee={"amount": 5, "as_of": AS_OF, "source": "operator"})
        with self.assertRaises(passmath.PassMathError):
            passmath.assess(self._legs(), offer_with_fee)


if __name__ == "__main__":
    unittest.main(verbosity=2)
