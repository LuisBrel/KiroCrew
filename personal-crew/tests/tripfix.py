"""A complete, valid Trip Desk workspace for tests — and helpers to break it.

Every mutation helper breaks exactly one invariant, so a test can assert that the
checker names that invariant and nothing else. The fixture is deliberately a
multi-city trip with two days and two compared options: it exercises the parts a
single-city fixture would leave untested.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

TODAY = datetime.now(UTC).replace(microsecond=0).isoformat()


def use_temp_data(root: Path) -> None:
    """Point the engine's data root at a temp directory.

    `paths.data_dir()` reads this per call, so setting it is enough — no module
    reloading, and an already-imported module cannot hold a stale root.
    """
    os.environ["TRIPDESK_DATA_DIR"] = str(Path(root) / "data")


def _profile() -> dict:
    from tripdesk import profile as profile_mod

    prof = profile_mod.empty("Japan", ["JP"])
    for name in profile_mod.REQUIRED_CATEGORIES:
        profile_mod.set_category(prof, name, profile_mod.entry(f"{name} value", source="official source", url="https://example.org/x"))
    return prof


def build(root: Path, slug: str = "kyoto-and-tokyo-2027-03") -> str:
    """Write a complete workspace that passes `check`."""
    use_temp_data(root)
    from tripdesk import skeleton as skeleton_mod
    from tripdesk import workspace
    from tripdesk.evidence import EvidenceLog

    request = {
        "slug": slug,
        "created_at": TODAY,
        "departure": "Barcelona",
        "date_kind": "fixed",
        "date_start": "2027-03-21",
        "date_end": "2027-03-28",
        "party": [{"label": "adult 1", "age": 39}],
        "budget": {"amount": 3200, "currency": "EUR", "basis": "per_person"},
        "destination_kind": "fixed",
        "destination": "Japan",
        "route_shape": "multi_city",
        "vibe": "balanced",
    }
    workspace.write(slug, "request.json", request)
    workspace.write(slug, "profile.json", _profile())

    skel = skeleton_mod.empty("multi_city", "Tokyo", "Osaka")
    skel["stops"] = [skeleton_mod.stop("Tokyo", 4, tz="Asia/Tokyo"), skeleton_mod.stop("Kyoto", 3, tz="Asia/Tokyo")]
    skel["legs"] = [skeleton_mod.leg("Tokyo", "Kyoto", mode="rail", minutes=140, tz_offset="+09:00")]
    workspace.write(slug, "skeleton.json", skel)

    log = EvidenceLog(workspace.dir_for(slug) / "sources.jsonl")
    flight = log.add(
        claim="Barcelona to Tokyo, one stop, two adults",
        url="https://example.org/flight",
        source="airline",
        kind="fetched",
        price={"amount": 1240, "currency": "EUR", "as_of": TODAY, "terms": "non-refundable", "total_included": ["taxes", "1 bag"]},
    )
    rail = log.add(
        claim="Tokyo to Kyoto, reserved seat",
        url="https://example.org/rail",
        source="rail operator",
        kind="fetched",
        price={"amount": 94, "currency": "EUR", "as_of": TODAY, "terms": "refundable before departure", "total_included": ["seat"]},
    )
    venue = log.add(
        claim="Casa Kyoto opens Thursday to Sunday, kitchen closes 21:30",
        url="https://example.org/venue",
        source="venue's own site",
        kind="fetched",
    )
    owner_read = log.owner_read(
        claim="the fare the owner read in their own browser, logged in",
        url="https://example.org/owner-looked-here",
        source="owner's browser",
        price={"amount": 1198, "currency": "EUR", "as_of": TODAY, "terms": "member rate", "total_included": ["taxes", "1 bag"]},
    )
    blocked = log.blocked(url="https://example.org/blocked", source="booking.com", reason="bot check")
    log.save()

    options = {
        "alternatives": [
            {
                "id": "opt-tokyo-kyoto",
                "summary": "Tokyo 4, Kyoto 3, rail between",
                "total": {"price": {"amount": 2860, "currency": "EUR", "as_of": TODAY, "terms": "refundable hotel rate", "total_included": ["flight", "rail", "7 nights", "food estimate"]}},
                "evidence": [flight["id"], rail["id"]],
            },
            {
                "id": "opt-kyoto-only",
                "summary": "Kyoto only, day trips",
                "total": {"price": {"amount": 2440, "currency": "EUR", "as_of": TODAY, "terms": "refundable hotel rate", "total_included": ["flight", "7 nights", "food estimate"]}},
                "evidence": [flight["id"]],
            },
        ]
    }
    workspace.write(slug, "options.json", options)

    def day(date: str, name: str, swap: str | None) -> dict:
        def variant(kind: str) -> dict:
            item = {
                "name": f"{name} ({kind})",
                "kind": "dinner",
                "address": "Rua Y 2",
                "start": "19:30",
                "minutes": 90,
                "cost": {"amount": 58, "currency": "EUR", "as_of": TODAY},
                "evidence": [venue["id"]],
                "booking": {"route": "phone", "language": "Japanese", "no_show": "100% on the day"},
            }
            if kind == "chill":
                item["unverified"] = True      # exercises the label end to end
            return {"items": [item]}

        alternate = {"swaps_with": swap, "reason": "rain: the indoor day moves here"} if swap else {"indoor_only": True, "reason": "nothing outdoors"}
        return {"date": date, "place": name, "hard_end": "22:30", "variants": {k: variant(k) for k in ("chill", "balanced", "active")}, "weather_alternate": alternate}

    plan = {
        "days": [
            day("2027-03-22", "Tokyo", "2027-03-23"),
            day("2027-03-23", "Tokyo", "2027-03-22"),
            day("2027-03-25", "Kyoto", "2027-03-26"),
            day("2027-03-26", "Kyoto", "2027-03-25"),
        ],
        "legs": [
            {
                "from": "Tokyo",
                "to": "Kyoto",
                "mode": "rail",
                "depart": "2027-03-25T09:03+09:00",
                "arrive": "2027-03-25T11:23+09:00",
                "arrival_date": "2027-03-25",
                "tz_offset": "+09:00",
                "price": {"amount": 94, "currency": "EUR", "as_of": TODAY, "terms": "refundable", "total_included": ["seat"]},
            }
        ],
        "budget": {
            "lines": [
                {"category": "flights", "amount": 1240, "currency": "EUR", "evidence": [flight["id"]]},
                {
                    "category": "lodging",
                    "amount": 980,
                    "currency": "EUR",
                    "estimate": True,
                    "basis": "seven nights at the mid-point of the rates read for the two cities",
                },
            ],
            "total": {"amount": 2860, "currency": "EUR", "per_person": 2860, "per_day": 409},
            "unknown_spend": "card FX spread and ATM fees are not knowable from here",
        },
        "chosen": {
            "id": "opt-tokyo-kyoto",
            "summary": "Tokyo 4, Kyoto 3, rail between",
            "total": 2860,
            "currency": "EUR",
            "why": "two cities, and the rail leg is what the plan is built around",
            "at": TODAY,
            "cheaper_than_chosen": [],
        },
        "pitch": [
            {"sentence": "Tokyo first, because the flight lands there and the rail pass maths favours the westbound direction.", "evidence": [flight["id"]]},
            {"sentence": "Seven nights, four in Tokyo and three in Kyoto.", "evidence": [rail["id"]]},
            {"sentence": "The fare the owner read in their own browser is the better number for this route.", "evidence": [owner_read["id"]]},
        ],
    }
    workspace.write(slug, "plan.json", plan)
    return slug


def add_full_comparison(root: Path, slug: str = "kyoto-and-tokyo-2027-03") -> None:
    """Turn the fixture into the 0.5 full-route comparison used by the decision board."""
    use_temp_data(root)
    from tripdesk import workspace

    data = workspace.load(slug)
    ids = [record["id"] for record in data["evidence"].all()]
    flight, rail, venue = ids[0], ids[1], ids[2]
    options = data["options"]
    base_total = {
        "currency": "EUR",
        "as_of": TODAY,
        "terms": "refundable hotel rate; fare conditions read",
        "total_included": ["flight", "rail where shown", "lodging", "food estimate"],
    }

    def route(shape: str, entry: str, exit_: str, stops: list[tuple[str, int]], legs: list[dict]) -> dict:
        return {
            "shape": shape,
            "origin": "Barcelona",
            "entry": entry,
            "exit": exit_,
            "departure_day_is_last_night": False,
            "stops": [
                {"place": place, "nights": nights, "arrival_day_light": index == 0, "tz": "Asia/Tokyo"}
                for index, (place, nights) in enumerate(stops)
            ],
            "legs": legs,
        }

    def highlight(name: str, category: str, area: str, why: str) -> dict:
        return {
            "name": name,
            "category": category,
            "area": area,
            "why": why,
            "evidence": [venue],
        }

    def providers(activity: str) -> list[dict]:
        return [
            {"category": "transport", "name": "Airline", "url": "https://example.org/flight",
             "what": "fare and baggage", "evidence": [flight]},
            {"category": "lodging", "name": "Casa Kyoto", "url": "https://example.org/venue",
             "what": "room rate and cancellation terms", "evidence": [venue]},
            {"category": "activity", "name": activity, "url": "https://example.org/venue",
             "what": "hours and booking route", "evidence": [venue]},
        ]

    def city(name: str, nights: int, hook: str, pitch: str, known: list[str]) -> dict:
        return {
            "name": name,
            "nights": nights,
            "hook": hook,
            "pitch": pitch,
            "best_for": f"Travellers who want {hook.lower()}",
            "known_for": known,
            "activities": [
                {
                    "name": f"{name} signature walk",
                    "why": f"A researched first look at {name}.",
                    "url": "https://example.org/venue",
                    "evidence": [venue],
                },
                {
                    "name": f"{name} food stop",
                    "why": "A low-commitment food option.",
                    "url": "https://example.org/venue",
                    "evidence": [venue],
                },
            ],
            "image": {
                "source_url": f"https://example.org/city/{name.lower()}",
                "alt": f"Licensed city photo of {name}",
            },
        }

    alternatives = [
        {
            "id": "opt-tokyo-kyoto",
            "label": "Classic first trip",
            "summary": "Tokyo then Kyoto by rail",
            "best_for": "A first visit that wants both the capital and the old capital.",
            "total": {"price": {**base_total, "amount": 2860}},
            "evidence": [flight, rail],
            "route": route(
                "multi_city", "Tokyo", "Osaka",
                [("Tokyo", 4), ("Kyoto", 3)],
                [{"from": "Tokyo", "to": "Kyoto", "mode": "rail", "minutes": 140,
                  "tz_offset": "+09:00", "travel_day": False, "arrival_anchor": False}],
            ),
            "highlights": [
                highlight("Senso-ji at opening", "culture", "Asakusa", "A quieter first morning before the shopping streets fill."),
                highlight("Tokyo neighbourhood food walk", "food", "Yanaka", "Small-scale streets and a low-commitment evening."),
                highlight("Fushimi Inari early", "outdoors", "Kyoto", "The shrine works best before the first tour groups."),
            ],
            "cities": [
                city("Tokyo", 4, "Neon scale beside quiet lanes",
                     "Use Tokyo as the high-energy opening act.", ["senso-ji", "food", "museums"]),
                city("Kyoto", 3, "Temples, craft and old streets",
                     "Use Kyoto for a slower second half.", ["shrine walks", "markets", "craft"]),
            ],
            "providers": providers("Guided shrine walk"),
            "tradeoffs": ["One hotel change", "The cheapest flight has a long connection"],
        },
        {
            "id": "opt-kyoto-slow",
            "label": "One-base slow trip",
            "summary": "Kyoto for the full week, with Nara and Osaka as day trips",
            "best_for": "A calmer trip with no hotel changes and more room for food and craft.",
            "total": {"price": {**base_total, "amount": 2490, "total_included": ["flight", "7 nights", "food estimate"]}},
            "evidence": [flight, venue],
            "route": route(
                "single_base", "Kyoto", "Kyoto",
                [("Kyoto", 7)],
                [{"from": "Barcelona", "to": "Kyoto", "mode": "air", "minutes": 1050,
                  "tz_offset": "+01:00 → +09:00", "travel_day": True, "arrival_anchor": False}],
            ),
            "highlights": [
                highlight("Nishiki market and knife shops", "food", "Kyoto", "A compact food and craft half-day."),
                highlight("Nara deer park and Todai-ji", "day trip", "Nara", "A full but low-planning day outside the city."),
                highlight("Philosopher’s Path", "walk", "Kyoto", "A flexible morning with an easy early exit."),
            ],
            "cities": [
                city("Kyoto", 7, "One unpacking and deep local rhythm",
                     "Stay put and use the city as a base for day trips.",
                     ["temples", "markets", "day trips"]),
            ],
            "providers": providers("Kyoto craft workshop"),
            "tradeoffs": ["No Tokyo", "Day trips add rail cost and early starts"],
        },
        {
            "id": "opt-tokyo-osaka",
            "label": "City contrast",
            "summary": "Tokyo then Osaka, with Kyoto as a day trip",
            "best_for": "Nightlife, food variety and a deliberately faster urban pace.",
            "total": {"price": {**base_total, "amount": 3010}},
            "evidence": [flight, rail, venue],
            "route": route(
                "open_jaw", "Tokyo", "Osaka",
                [("Tokyo", 3), ("Osaka", 4)],
                [{"from": "Tokyo", "to": "Osaka", "mode": "rail", "minutes": 155,
                  "tz_offset": "+09:00", "travel_day": False, "arrival_anchor": False}],
            ),
            "highlights": [
                highlight("Kuromon market breakfast", "food", "Osaka", "A lively morning with no timed entry."),
                highlight("Osaka food and neon walk", "food", "Dotonbori", "An evening that stays flexible."),
                highlight("Kyoto east-side day", "culture", "Kyoto", "A focused day trip with two nearby anchors."),
            ],
            "cities": [
                city("Tokyo", 3, "Fast first city energy",
                     "Open with Tokyo, then change tempo.", ["nightlife", "food", "neighbourhoods"]),
                city("Osaka", 4, "Food-first and informal",
                     "Finish with a louder, easier-going food city.",
                     ["street food", "nightlife", "markets"]),
            ],
            "providers": providers("Osaka food tour"),
            "tradeoffs": ["Fastest pace", "Three bases make luggage handling worse"],
        },
    ]
    options["comparison"] = {
        "mode": "full_routes",
        "minimum_plans": 3,
        "question": "Which shape of Japan trip fits best?",
    }
    options["alternatives"] = alternatives
    workspace.write(slug, "options.json", options)

    plan = data["plan"]
    plan["research"] = {
        "required": True,
        "scan_notes": "Seven lanes were checked; events were blocked by the venue calendar, so the plan keeps that gap visible.",
        "coverage": {
            "getting_there": {"status": "checked", "evidence": [flight]},
            "intercity_transport": {"status": "checked", "evidence": [rail]},
            "lodging": {"status": "checked", "evidence": [venue]},
            "activities": {"status": "checked", "evidence": [venue]},
            "events": {"status": "blocked", "gaps": ["The venue calendar requires a browser session we did not read."]},
            "food": {"status": "checked", "evidence": [venue]},
            "local_transport": {"status": "checked", "evidence": [rail]},
            "entry_and_money": {"status": "checked", "evidence": [flight]},
            "safety_health_access": {"status": "checked", "evidence": [venue]},
            "availability_booking": {"status": "checked", "evidence": [venue]},
        },
        "providers": providers("Local guide"),
    }
    plan["chosen"] = {
        "id": "opt-tokyo-kyoto",
        "summary": "Tokyo then Kyoto by rail",
        "total": 2860,
        "currency": "EUR",
        "why": "The two-city route covers the traveller's strongest interests with one manageable transfer.",
        "at": TODAY,
        "cheaper_than_chosen": [
            {"id": "opt-kyoto-slow", "summary": "One-base slow trip", "total": 2490}
        ],
    }
    workspace.write(slug, "plan.json", plan)

    stay_groups = []
    for alt in alternatives:
        plan_id = alt["id"]
        for stop in alt["route"]["stops"]:
            city = stop["place"]
            nights = int(stop["nights"])
            hotel_total = 105 * nights
            options = [
                {
                    "kind": "hotel",
                    "name": f"{city} complete-total hotel",
                    "channel": "direct",
                    "room_type": "private twin",
                    "cancellation": "free cancellation until two days before arrival",
                    "price_complete": True,
                    "included": ["taxes", "fees"],
                    "evidence": [venue],
                },
                {
                    "kind": "apartment",
                    "name": f"{city} apartment with kitchen",
                    "channel": "Airbnb",
                    "room_type": "entire apartment",
                    "cancellation": "free cancellation on the listing",
                    "kitchen": True,
                    "price_complete": False,
                    "included": ["card total only; cleaning fee unread"],
                    "evidence": [venue],
                },
                {
                    "kind": "hostel-private",
                    "name": f"{city} private hostel room",
                    "channel": "Booking.com",
                    "room_type": "private double, shared bathroom",
                    "cancellation": "cancellation terms not yet read",
                    "price_complete": True,
                    "included": ["taxes and fees"],
                    "evidence": [venue],
                },
            ]
            for index, option in enumerate(options):
                amount = hotel_total + (index * 17)
                option.update({
                    "basis": "per_stay",
                    "price": {"amount": amount, "currency": "EUR", "as_of": TODAY},
                    "total": amount,
                    "per_person": round(amount / 2, 2),
                    "per_night": round(amount / nights, 2),
                    "per_person_per_night": round(amount / (2 * nights), 2),
                    "private": True,
                    "url": f"https://example.org/stay/{city.lower()}/{index}",
                    "book_url": f"https://example.org/book/{city.lower()}/{index}",
                    "terms_url": f"https://example.org/terms/{city.lower()}/{index}",
                })
            choice = {
                **options[0],
                "effective": {
                    "total": hotel_total,
                    "per_person": round(hotel_total / 2, 2),
                    "per_night": round(hotel_total / nights, 2),
                    "per_person_per_night": round(hotel_total / (2 * nights), 2),
                },
            }
            stay_groups.append({
                "plan_id": plan_id,
                "city": city,
                "checkin": TODAY[:10],
                "checkout": TODAY[:10],
                "nights": nights,
                "party": 2,
                "currency": "EUR",
                "preferences": {"private": True, "require_complete_price": True},
                "candidates": options,
                "choice": choice,
                "why": "the cheapest complete private total in the fixture",
                "notes": ["Airbnb-style totals stay labelled when the fee breakdown is unread"],
                "disqualified": [],
            })
    (workspace.dir_for(slug) / "stays.json").write_text(
        json.dumps({"schema": 2, "slug": slug, "as_of": TODAY, "stays": stay_groups},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


# --------------------------------------------------------------- break it on purpose


def _mutate(root: Path, slug: str, name: str, fn) -> None:
    use_temp_data(root)
    from tripdesk import workspace

    path = workspace.dir_for(slug) / name
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def drop_request_field(root: Path, slug: str, key: str) -> None:
    _mutate(root, slug, "request.json", lambda d: d.pop(key, None))


def drop_profile_category(root: Path, slug: str, name: str) -> None:
    _mutate(root, slug, "profile.json", lambda d: d["categories"].pop(name, None))


def make_profile_stale(root: Path, slug: str, name: str, retrieved_at: str = "2020-01-01T00:00:00+00:00") -> None:
    _mutate(root, slug, "profile.json", lambda d: d["categories"][name].update({"retrieved_at": retrieved_at}))


def drop_day_variant(root: Path, slug: str, index: int, variant: str) -> None:
    _mutate(root, slug, "plan.json", lambda d: d["days"][index]["variants"].pop(variant, None))


def drop_weather_alternate(root: Path, slug: str, index: int) -> None:
    _mutate(root, slug, "plan.json", lambda d: d["days"][index].pop("weather_alternate", None))


def drop_leg_fields(root: Path, slug: str, key: str) -> None:
    _mutate(root, slug, "plan.json", lambda d: d["legs"][0].pop(key, None))


def drop_unknown_spend(root: Path, slug: str) -> None:
    _mutate(root, slug, "plan.json", lambda d: d["budget"].pop("unknown_spend", None))


def drop_chosen(root: Path, slug: str) -> None:
    _mutate(root, slug, "plan.json", lambda d: d.pop("chosen", None))


def blank_chosen_why(root: Path, slug: str) -> None:
    _mutate(root, slug, "plan.json", lambda d: d["chosen"].update({"why": ""}))


def unprovenance_a_budget_line(root: Path, slug: str, index: int = 1) -> None:
    """Strip a budget line's evidence and its estimate flag: an unsourced number."""
    def strip(data: dict) -> None:
        line = data["budget"]["lines"][index]
        line.pop("evidence", None)
        line.pop("estimate", None)
        line.pop("basis", None)

    _mutate(root, slug, "plan.json", strip)


def drop_budget_line_currency(root: Path, slug: str, index: int = 0) -> None:
    _mutate(root, slug, "plan.json", lambda d: d["budget"]["lines"][index].pop("currency", None))


def break_item_evidence(root: Path, slug: str) -> None:
    _mutate(root, slug, "plan.json", lambda d: d["days"][0]["variants"]["chill"]["items"][0].update({"evidence": ["src_9999"]}))


def drop_option_total_terms(root: Path, slug: str, index: int = 0) -> None:
    _mutate(root, slug, "options.json", lambda d: d["alternatives"][index]["total"]["price"].pop("terms", None))


def undate_a_price(root: Path, slug: str) -> None:
    _mutate(root, slug, "options.json", lambda d: d["alternatives"][0]["total"]["price"].pop("as_of", None))
