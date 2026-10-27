"""Price cards: the search prepared for a person to run themselves.

For a site whose terms forbid automated access, or one that blocks the read, the
honest route is not a workaround — it is to hand the user a card: exactly what to
search, what to read off the page, and where the number goes when they read it. The
price then enters the plan as `owner-read`, which is more trustworthy than a scrape
anyway (their own session, their own member rate).

A card never contains a price. A card containing a number would be a guess with a
layout, which is the one thing this whole skill exists to avoid.
"""

from __future__ import annotations

MODES = {"rail": "train", "coach": "coach", "ferry": "ferry", "air": "flight", "drive": "drive"}


def _party(request: dict) -> str:
    party = request.get("party") or []
    adults = len([p for p in party if "adult" in str((p or {}).get("label", "")).lower()]) or len(party)
    return f"{adults} adult{'s' if adults != 1 else ''}"


def build(slug: str, request: dict, skeleton: dict, plan: dict, options: dict | None = None) -> str:
    """One markdown file: a card per search the plan needs."""
    request = request or {}
    skeleton = skeleton or {}
    departure = str(request.get("departure") or "the departure point")
    dates = (
        f"{request.get('date_start')} → {request.get('date_end')}"
        if request.get("date_kind") == "fixed"
        else f"{request.get('window_earliest')} → {request.get('window_latest')}"
    )
    party = _party(request)
    stops = [s for s in skeleton.get("stops") or [] if isinstance(s, dict)]
    entry = skeleton.get("entry") or (stops[0]["place"] if stops else "the destination")

    out = [
        f"# Price cards — {slug}",
        "",
        "These are the searches this plan needs and could not read for itself. Run each",
        "one, read the number off the page, and say it back: it is recorded as",
        "`owner-read`, with the day you read it, and it replaces the estimate in the plan.",
        "",
        f"Party: {party} · Dates: {dates} · Departure: {departure}",
        "",
    ]

    out += [
        "## Flight — round trip",
        f"- Search: {departure} → {entry}, out {dates.split(' → ')[0]}, back {dates.split(' → ')[-1]}, {party}",
        "- Where: compare Google Flights, Opodo and Skyscanner, then open the airline's own site for finalists",
        "- Read each site separately: the fare, the currency, the traveller basis, what it includes (bags? seat?), and the change/refund terms",
        "- Watch out: a headline fare is usually one adult, no bag. Set the same traveller count everywhere; Opodo separates a Prime/member price from the normal price, and Skyscanner may lead with sponsored placements.",
        "",
    ]

    for leg in plan.get("legs") or skeleton.get("legs") or []:
        if not isinstance(leg, dict):
            continue
        mode = str(leg.get("mode") or "")
        if mode == "air":
            continue
        out += [
            f"## {MODES.get(mode, mode).title()} — {leg.get('from')} → {leg.get('to')}",
            f"- Where: the operator's own site for that {MODES.get(mode, mode)}",
            f"- Read: the fare for {party}, the date, the departure and arrival times with the zone, and whether a seat reservation is extra",
            "- Watch out: passes and cards are not fares — a city card is usually a payment method, not a discount",
            "",
        ]

    for stop in stops:
        nights = int(stop.get("nights") or 0)
        out += [
            f"## Lodging — {stop.get('place')}",
            f"- Search: {stop.get('place')}, {nights} night{'s' if nights != 1 else ''}, {party}",
            "- Where: compare Booking.com and Airbnb, then open the property's direct page for finalists",
            "- Price the kinds you would accept, not one of them, and say which each figure is"
            " for: a dorm bed (`hostel`, per person per night), a private room in a hostel"
            " (`hostel-private`) or in someone's home (`private-room`), a hotel room (`hotel`, per"
            " room per night), an apartment (`apartment`, per stay, plus cleaning and service"
            " fees), or one of the rest (`aparthotel`, `guesthouse`, `b&b`, `homestay`,"
            " `camping`) — a card from an unfiltered search may not be the kind you asked for",
            "- Read on each site: the total for the stay, whether taxes and fees are included, the cancellation deadline, and the room/bedding for the party",
            "- Watch out: a sponsored row is not a ranking result, a per-night figure is not the stay total, and Airbnb's cleaning and service fees may appear only after its card total",
            "",
        ]

    out += [
        "## When a site blocks you",
        "",
        "Some sites refuse automated reads (their terms, or a bot check). That is expected:",
        "nothing here works around it. Read the page yourself and say the number back — it",
        "is recorded as `owner-read`, which is the better number anyway. If a page asks you",
        "to prove you are human, that is the end of the automated attempt, not a puzzle.",
        "",
    ]
    if options and options.get("alternatives"):
        out += ["## What each number settles", ""]
        for alt in options["alternatives"]:
            out.append(f"- {alt.get('summary')}")
        out.append("")
    return "\n".join(out)
