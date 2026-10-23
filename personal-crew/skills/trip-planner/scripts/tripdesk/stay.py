"""Somewhere to sleep, compared across types — the arithmetic and the trade-offs.

A hostel bed, a private room, an apartment and a hotel room are not the same product
and are not priced the same way: one is per person per night, one per room per night,
one per stay with a cleaning fee, and one adds a city tax at the door. Sorting them by
the headline number compares nothing.

So a candidate must state its **basis** before it can be compared at all, and this
module then puts every one of them on the same footing: the effective cost for *this*
party over *these* nights, per person and per night, with the fees that exist and the
rules that disqualify. The verdict is not "the cheapest" — it is the cheapest that
satisfies the stated preferences, plus a plain statement of what the cheaper option
gives up and what the kitchen is worth against the food line.
"""

from __future__ import annotations

from datetime import datetime

KINDS = ("hotel", "hostel", "hostel-private", "private-room", "apartment", "aparthotel",
         "guesthouse", "b&b", "homestay", "camping")
BASES = ("per_stay", "per_person", "per_night", "per_person_per_night")
SHARED_ROOM_KINDS = ("hostel", "camping", "homestay")


class StayError(ValueError):
    """A candidate that cannot be compared as stated."""


def candidate(kind: str, name: str, *, price: dict, basis: str, nights: int, party: int,
              fees: dict | None = None, deposit: dict | None = None, kitchen: bool = False,
              min_nights: int | None = None, cancellation: str | None = None,
              private: bool | None = None, url: str | None = None,
              evidence: list[str] | None = None, provider: str | None = None,
              room_type: str | None = None, beds: str | None = None,
              distance: str | None = None, included: list[str] | None = None,
              rating: str | float | None = None, book_url: str | None = None,
              terms_url: str | None = None, price_complete: bool | None = None,
              image: dict | None = None) -> dict:
    """One stay, with everything needed to compare it to a different kind of stay."""
    if kind not in KINDS:
        raise StayError(f"kind must be one of {KINDS}, got {kind!r}")
    if basis not in BASES:
        raise StayError(
            f"{name}: basis must be one of {BASES}, got {basis!r} — a stay whose basis is "
            "unknown cannot be compared against a differently priced stay")
    if int(nights) < 1 or int(party) < 1:
        raise StayError(f"{name}: nights and party must both be at least 1")
    amount = (price or {}).get("amount")
    currency = (price or {}).get("currency")
    if amount is None or not currency:
        raise StayError(f"{name}: a price needs an amount and a currency")
    as_of = (price or {}).get("as_of")
    if not as_of:
        raise StayError(f"{name}: a price needs as_of (the day it was read)")
    try:
        datetime.strptime(str(as_of)[:10], "%Y-%m-%d")
    except ValueError:
        # An unparseable date used to be accepted and then dropped from `stays.json`
        # entirely, so the comparison lost the day it was priced on without saying so.
        raise StayError(f"{name}: as_of must be an ISO date (YYYY-MM-DD), got {as_of!r}") from None
    for label, item in (("fee", fees), ("deposit", deposit)):
        if item and item.get("currency") and item["currency"] != currency:
            raise StayError(f"{name}: the {label} is in {item['currency']}, the price in {currency}")
    if min_nights is not None and int(min_nights) > int(nights):
        raise StayError(f"{name}: needs {min_nights} nights, this stay is {nights}")
    if evidence is not None and not isinstance(evidence, list):
        # A bare string used to be stored as-is and then iterated per character: the page
        # printed "s (missing), r (missing), …" and the gate did not notice.
        raise StayError(f"{name}: evidence must be a list of evidence ids")
    if evidence and not all(isinstance(item, str) for item in evidence):
        raise StayError(f"{name}: every evidence id must be text")
    if private is None:
        # A dorm is shared unless the candidate says otherwise; a hotel room is not.
        private = kind not in SHARED_ROOM_KINDS
    return {
        "kind": kind, "name": name, "price": dict(price), "basis": basis,
        "nights": int(nights), "party": int(party), "fees": dict(fees or {}),
        "deposit": dict(deposit or {}), "kitchen": bool(kitchen), "min_nights": min_nights,
        "cancellation": cancellation, "private": bool(private), "url": url,
        "evidence": list(evidence or []),
        "provider": provider, "room_type": room_type, "beds": beds,
        "distance": distance, "included": list(included or []),
        "rating": rating, "book_url": book_url, "terms_url": terms_url,
        "price_complete": price_complete, "image": dict(image or {}),
    }


def effective(cand: dict) -> dict:
    """What this stay actually costs this party over these nights, and per unit."""
    amount = float(cand["price"]["amount"])
    currency = cand["price"]["currency"]
    basis = cand["basis"]
    if basis == "per_stay":
        subtotal = amount
    elif basis == "per_person":
        subtotal = amount * cand["party"]
    elif basis == "per_night":
        subtotal = amount * cand["nights"]
    else:  # per_person_per_night
        subtotal = amount * cand["party"] * cand["nights"]
    fees = float((cand.get("fees") or {}).get("amount") or 0)
    deposit = float((cand.get("deposit") or {}).get("amount") or 0)
    total = subtotal + fees
    return {
        "subtotal": round(subtotal, 2),
        "fees": round(fees, 2),
        "deposit": round(deposit, 2),
        "total": round(total, 2),
        "per_person": round(total / cand["party"], 2),
        "per_night": round(total / cand["nights"], 2),
        "per_person_per_night": round(total / (cand["party"] * cand["nights"]), 2),
        "currency": currency,
        "basis": basis,
    }


def compare(candidates: list[dict], *, currency: str | None = None) -> dict:
    """Every candidate on one footing, cheapest first, in one currency."""
    if not candidates:
        raise StayError("nothing to compare")
    currencies = {c["price"]["currency"] for c in candidates}
    if currency:
        currencies.add(currency)
    if len(currencies) != 1:
        raise StayError(f"mixed currencies {sorted(currencies)} — convert deliberately and record the rate")
    # One stay, one length, one party. `effective()` prices each candidate with its own
    # nights and party, so a 7-night flat ranked inside a 4-night comparison is not a
    # cheaper stay — it is a different stay, and the per-night column said so while the
    # header, `stays.json` and the page kept the first candidate's numbers.
    nights = {int(c["nights"]) for c in candidates}
    party = {int(c["party"]) for c in candidates}
    if len(nights) != 1 or len(party) != 1:
        raise StayError(
            f"candidates disagree about the stay they price ({sorted(nights)} night(s), "
            f"party {sorted(party)}) — price them for the same stay or compare them one at a time")
    rows = []
    for cand in candidates:
        rows.append({**{k: cand[k] for k in (
                           "kind", "name", "private", "kitchen", "url", "evidence",
                           "provider", "room_type", "beds", "distance", "included",
                           "rating", "book_url", "terms_url", "price_complete", "image")},
                     "effective": effective(cand), "cancellation": cand.get("cancellation")})
    rows.sort(key=lambda row: row["effective"]["total"])
    for index, row in enumerate(rows, 1):
        row["rank"] = index
    return {"currency": list(currencies)[0], "nights": next(iter(nights)),
            "party": next(iter(party)), "rows": rows,
            "spread": round(rows[-1]["effective"]["total"] - rows[0]["effective"]["total"], 2)}


def _food_note(rows: list[dict], food_saving_per_person_per_day: float | None) -> list[str]:
    if not food_saving_per_person_per_day:
        return []
    with_kitchen = [r for r in rows if r["kitchen"]]
    if not with_kitchen:
        return []
    return [
        f"a kitchen is worth about {food_saving_per_person_per_day:g} per person per day against the "
        f"food line — {len(with_kitchen)} of {len(rows)} candidates have one"
    ]


def verdict(comparison: dict, *, preferences: dict | None = None,
            food_saving_per_person_per_day: float | None = None) -> dict:
    """Which one to take, and what the cheaper choice gives up.

    `preferences` may carry `private` (a shared room is out), `kitchen`,
    `max_per_night` in the comparison's currency, `require_price_complete`, and
    `require_free_cancellation`.
    """
    preferences = preferences or {}
    rows = list(comparison["rows"])
    disqualified: list[dict] = []

    def qualifies(row: dict) -> tuple[bool, str]:
        if preferences.get("private") and not row["private"]:
            return False, "a shared room was ruled out"
        if preferences.get("kitchen") and not row["kitchen"]:
            return False, "no kitchen"
        if preferences.get("require_price_complete") and row.get("price_complete") is not True:
            return False, "the full stay total is not known"
        if preferences.get("require_free_cancellation") and "free cancellation" not in str(
            row.get("cancellation") or ""
        ).casefold():
            return False, "a free-cancellation rate was not confirmed"
        cap = preferences.get("max_per_night")
        if cap is not None and row["effective"]["per_night"] > float(cap):
            return False, f"over the {cap:g} a night cap"
        return True, ""

    eligible = []
    for row in rows:
        ok, why = qualifies(row)
        if ok:
            eligible.append(row)
        else:
            disqualified.append({"name": row["name"], "kind": row["kind"], "why": why})

    if not eligible:
        # The same shape the chosen path returns. A caller reads `why`, `notes` and
        # `caveat` whether or not anything qualified; a missing key here was a KeyError
        # in the CLI and, worse, a plan that kept showing its previous shortlist.
        return {"choice": None, "why": "nothing satisfied the stated preferences",
                "reason": "nothing satisfied the stated preferences",
                "eligible": 0, "disqualified": disqualified, "rows": rows,
                "notes": ["every candidate was ruled out — relax a preference, or price a stay that meets it"],
                "caveat": "a cheapest is not a best: read the notes, and read the cancellation terms before paying"}

    cheapest = eligible[0]
    overall_cheapest = rows[0]
    notes = []
    if overall_cheapest is not cheapest:
        gap = round(cheapest["effective"]["total"] - overall_cheapest["effective"]["total"], 2)
        notes.append(
            f"{overall_cheapest['name']} ({overall_cheapest['kind']}) is {gap:g} cheaper than the choice, "
            f"and was ruled out because: "
            + next((d['why'] for d in disqualified if d['name'] == overall_cheapest['name']), 'it does not meet the preferences'))
    notes.extend(_food_note(eligible, food_saving_per_person_per_day))
    if any(row.get("price_complete") is not True for row in eligible):
        notes.append(
            "one or more totals are card totals only: open the fee breakdown before treating "
            "the ranking as a final payable price"
        )
    # The note is about the *room*, not the kind: a hostel that sells a private twin
    # is private, and saying otherwise would be a false warning.
    if any(not row["private"] for row in eligible):
        notes.append("a shared room means a shared room: the saving is real and so is the noise")
    dearest = eligible[-1]
    if dearest is not cheapest:
        notes.append(
            f"the dearest eligible option costs {round(dearest['effective']['total'] - cheapest['effective']['total'], 2):g} "
            f"more for the stay ({dearest['name']}, {dearest['kind']})")
    return {
        "choice": {"name": cheapest["name"], "kind": cheapest["kind"], "url": cheapest["url"],
                   "provider": cheapest.get("provider"), "room_type": cheapest.get("room_type"),
                   "beds": cheapest.get("beds"), "distance": cheapest.get("distance"),
                   "included": cheapest.get("included"), "rating": cheapest.get("rating"),
                   "book_url": cheapest.get("book_url"), "terms_url": cheapest.get("terms_url"),
                   "price_complete": cheapest.get("price_complete"),
                   "image": cheapest.get("image") or {},
                   "effective": cheapest["effective"], "evidence": cheapest["evidence"],
                   "cancellation": cheapest.get("cancellation")},
        "why": "the cheapest that satisfies the stated preferences",
        "eligible": len(eligible),
        "disqualified": disqualified,
        "notes": notes,
        "rows": rows,
        "caveat": "a cheapest is not a best: read the notes, and read the cancellation terms before paying",
    }
