"""Passes versus point-to-point — the one transport decision a script should make.

A rail pass, a city card or a multi-day transit pass is arithmetic, not taste. It
only works if every input is dated and sourced, so this module refuses to produce a
verdict from an undated price: an undated pass price is how a traveller ends up
believing a saving that expired.

The verdict includes the cases that make passes lose: excluded services (paid again
in full), supplements and seat reservations the pass does not cover, and the
possibility that the two options are too close for the numbers to decide — in which
case the plan says so and the decision moves to flexibility.
"""

from __future__ import annotations

from datetime import datetime

CLOSE_MARGIN_ABS = 20.0
CLOSE_MARGIN_PCT = 0.05


class PassMathError(ValueError):
    """A missing or undated input — no verdict can be honest without it."""


def _money(item: dict, label: str) -> tuple[float, str, str]:
    price = item.get("price") or item.get("fare") or {}
    amount = price.get("amount")
    currency = price.get("currency")
    as_of = price.get("as_of")
    if amount is None:
        raise PassMathError(f"{label}: no amount")
    if not currency:
        raise PassMathError(f"{label}: no currency")
    if not as_of:
        raise PassMathError(f"{label}: no as_of — a verdict needs dated prices")
    try:
        datetime.strptime(str(as_of)[:10], "%Y-%m-%d")
    except ValueError:
        raise PassMathError(f"{label}: as_of must be an ISO date (YYYY-MM-DD), got {as_of!r}") from None
    if not (price.get("source") or item.get("source")):
        raise PassMathError(f"{label}: no source — an unattributed price cannot decide anything")
    return float(amount), str(currency), str(as_of)


def assess(legs: list[dict], offer: dict) -> dict:
    """Compare one pass offer against buying the legs.

    `offer` is: {name, price{amount,currency,as_of,source}, valid_days,
    covers[leg ids or operator names], excludes[leg ids],
    supplements{leg id: amount}, seat_reservation_required[leg ids],
    seat_reservation_fee{amount,currency,as_of,source}}.
    """
    if not legs:
        raise PassMathError("no legs to price")
    currencies = set()
    point_to_point = 0.0
    point_dates: set[str] = set()
    for leg in legs:
        amount, currency, as_of = _money(leg, f"leg {leg.get('id', '?')}")
        currencies.add(currency)
        point_to_point += amount
        point_dates.add(as_of)
    pass_amount, pass_currency, pass_as_of = _money(offer, f"pass {offer.get('name', '?')}")
    currencies.add(pass_currency)
    if len(currencies) != 1:
        raise PassMathError(f"mixed currencies {sorted(currencies)} — convert deliberately and record the rate")

    covers = set(offer.get("covers") or [])
    excludes = set(offer.get("excludes") or [])
    supplements = offer.get("supplements") or {}
    reservation_fee = offer.get("seat_reservation_fee") or {}
    reservation_needed = set(offer.get("seat_reservation_required") or [])

    # A fee is money like anything else here. It used to be added as a bare number, so a
    # 800 JPY reservation fee on a EUR pass was charged as 800 EUR — per reserved leg,
    # which is enough to flip the verdict this module exists to produce.
    reservation_total = 0.0
    if reservation_fee:
        # The documented shape is flat (`{amount, currency, as_of, source}`); a nested
        # `price` is accepted too, because that is how every other amount in this file
        # arrives and a caller should not have to remember which one is which.
        fee = reservation_fee if "price" in reservation_fee else {"price": reservation_fee}
        fee_amount, fee_currency, _ = _money(fee, "seat reservation fee")
        if fee_currency != pass_currency:
            raise PassMathError(
                f"the seat reservation fee is in {fee_currency} and the pass in {pass_currency}"
                " — convert deliberately and record the rate")
        reservation_total = fee_amount
    pass_total = pass_amount
    covered, bought_separately = [], []
    for leg in legs:
        lid = leg.get("id") or f"{leg.get('from')}->{leg.get('to')}"
        operator = leg.get("operator")
        is_covered = (lid in covers or (operator and operator in covers)) and lid not in excludes
        if not is_covered:
            amount, _, _ = _money(leg, f"leg {lid}")
            pass_total += amount
            bought_separately.append(lid)
            continue
        covered.append(lid)
        if lid in supplements:
            pass_total += float(supplements[lid])
        if lid in reservation_needed and reservation_fee:
            pass_total += reservation_total

    difference = point_to_point - pass_total
    floor = max(CLOSE_MARGIN_ABS, min(point_to_point, pass_total) * CLOSE_MARGIN_PCT)
    if abs(difference) <= floor:
        verdict = "too close to call — decide on flexibility"
    elif difference > 0:
        verdict = "pass wins"
    else:
        verdict = "point-to-point wins"

    return {
        "offer": offer.get("name"),
        "currency": pass_currency,
        "point_to_point_total": round(point_to_point, 2),
        "pass_total": round(pass_total, 2),
        "difference": round(difference, 2),
        "verdict": verdict,
        "covered_legs": covered,
        "bought_separately": bought_separately,
        "pass_price_as_of": pass_as_of,
        "leg_prices_as_of": sorted(point_dates),
        "notes": [
            "excluded legs are paid in full on top of the pass" if bought_separately else "every priced leg is covered",
            f"{len(reservation_needed)} leg(s) need a seat reservation" if reservation_needed else "no seat reservations required",
        ],
    }


def ranked(legs: list[dict], offers: list[dict]) -> list[dict]:
    """Assess several offers and order them cheapest first."""
    results = [assess(legs, offer) for offer in offers]
    return sorted(results, key=lambda r: r["pass_total"])
