"""Comparing the shortlist, and recording which one was chosen.

Two alternatives at different lengths and prices are not comparable by their totals
alone, so the ranking states the same facts for each: the total, the same figure per
person and per day, what the price includes, and what the terms are. A shortlist that
is never chosen between is not a checkpoint, it is decoration — so the plan records
the choice, and says why in its own words.

Nothing here pretends a cheaper option is a better one: the ranking sorts by cost and
prints the trade-off; the reason is the writer's, and it has to be written down.
"""

from __future__ import annotations


class CompareError(ValueError):
    """A shortlist or a choice that cannot be ranked or recorded."""


def _price_of(alt: dict) -> dict:
    total = alt.get("total")
    price = (total or {}).get("price") if isinstance(total, dict) else total
    if not isinstance(price, dict) or price.get("amount") is None:
        raise CompareError(f"{alt.get('id') or alt.get('summary') or 'an alternative'}: no total price")
    if not price.get("currency"):
        raise CompareError(f"{alt.get('id')}: the total has no currency")
    return price


def rank(alternatives: list[dict], *, party: int = 1, nights: int = 1) -> dict:
    """Every alternative on one footing, cheapest first."""
    if len(alternatives) < 2:
        raise CompareError("a shortlist needs at least two alternatives to choose between")
    if int(party) < 1:
        raise CompareError("party must be at least 1")
    nights = max(1, int(nights))
    currencies = {_price_of(alt)["currency"] for alt in alternatives}
    if len(currencies) != 1:
        raise CompareError(
            f"mixed currencies {sorted(currencies)} — convert deliberately and record the rate")

    rows = []
    for alt in alternatives:
        price = _price_of(alt)
        amount = float(price["amount"])
        rows.append({
            "id": alt.get("id"), "summary": alt.get("summary"),
            "total": round(amount, 2),
            "per_person": round(amount / int(party), 2),
            "per_day": round(amount / nights, 2),
            "currency": price["currency"],
            "terms": price.get("terms"),
            "total_included": price.get("total_included") or [],
            "evidence": list(alt.get("evidence") or []),
        })
    rows.sort(key=lambda row: row["total"])
    for index, row in enumerate(rows, 1):
        row["rank"] = index
    return {"currency": rows[0]["currency"], "party": int(party), "nights": nights,
            "rows": rows, "spread": round(rows[-1]["total"] - rows[0]["total"], 2),
            "cheapest": rows[0]["id"], "dearest": rows[-1]["id"]}


def choice_for(ranking: dict, choice_id: str) -> dict:
    """The chosen row, or a refusal naming what was available."""
    for row in ranking["rows"]:
        if row["id"] == choice_id:
            return row
    raise CompareError(
        f"no alternative with id {choice_id!r} (available: "
        + ", ".join(str(r["id"]) for r in ranking["rows"]) + ")")


def record(plan: dict, ranking: dict, choice_id: str, why: str, *, at: str | None = None) -> dict:
    """Record the choice in the plan. A choice without a reason is refused."""
    if not str(why or "").strip():
        raise CompareError("a choice needs a reason: say why this one, in your own words")
    row = choice_for(ranking, choice_id)
    plan["chosen"] = {
        "id": row["id"], "summary": row["summary"], "total": row["total"],
        "currency": row["currency"], "why": str(why).strip(), "at": at,
        "cheaper_than_chosen": [
            {"id": r["id"], "summary": r["summary"], "total": r["total"]}
            for r in ranking["rows"] if r["total"] < row["total"]
        ],
    }
    return plan
