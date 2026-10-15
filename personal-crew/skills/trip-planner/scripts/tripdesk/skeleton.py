"""The route skeleton — nights, order, entry and exit.

The skeleton is built and agreed before any day is planned, because the two
mistakes that ruin a trip are structural: too many stops, and a city reached on the
day it is closed or on the day the traveller is asleep.

The rules below are deliberately arithmetic. A checker cannot judge taste, but it
can refuse a one-night stop reached by a four-hour train.
"""

from __future__ import annotations

MIN_NIGHTS = 2
MIN_NIGHTS_AFTER_LONG_LEG = 3
LONG_LEG_MINUTES = 120
TRAVEL_DAY_MINUTES = 180
SHAPES = ("single_base", "multi_city", "open_jaw")


def _int(value, default: int = 0) -> int:
    """A whole number from a value that may not be one.

    A workspace file is hand-edited, so `int(stop["nights"])` is a `TypeError` waiting for a
    dict — one of the 42 crash sites a mutation sweep found in the gate and the renderer.
    """
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def stop(place: str, nights: int, *, arrival_day_light: bool = True, tz: str | None = None) -> dict:
    return {"place": place, "nights": int(nights), "arrival_day_light": bool(arrival_day_light), "tz": tz}


def leg(
    origin: str,
    destination: str,
    *,
    mode: str,
    minutes: int,
    arrival_anchor: bool = False,
    tz_offset: str | None = None,
) -> dict:
    return {
        "from": origin,
        "to": destination,
        "mode": mode,
        "minutes": int(minutes),
        "arrival_anchor": bool(arrival_anchor),
        "tz_offset": tz_offset,
        "travel_day": int(minutes) >= TRAVEL_DAY_MINUTES,
    }


def empty(shape: str, entry: str, exit_: str, origin: str | None = None) -> dict:
    """A skeleton. `origin` is home, which is not a stop but may start a leg."""
    return {"shape": shape, "entry": entry, "exit": exit_, "origin": origin, "stops": [], "legs": []}


def nights_total(skeleton: dict) -> int:
    stops = skeleton.get("stops")
    if not isinstance(stops, list):
        return 0
    return sum(_int(s.get("nights")) for s in stops if isinstance(s, dict))


def travel_days(skeleton: dict) -> int:
    legs = skeleton.get("legs")
    if not isinstance(legs, list):
        return 0
    return sum(1 for l in legs if isinstance(l, dict) and _int(l.get("minutes")) >= TRAVEL_DAY_MINUTES)


def validate(skeleton: dict) -> list[str]:
    """Every problem that makes the skeleton unusable. Empty list means usable."""
    problems: list[str] = []
    shape = skeleton.get("shape")
    stops = skeleton.get("stops")
    stops = stops if isinstance(stops, list) else []
    legs = skeleton.get("legs")
    legs = legs if isinstance(legs, list) else []

    if shape not in SHAPES:
        problems.append(f"shape must be one of {SHAPES}, got {shape!r}")
    if not stops:
        return problems + ["a skeleton needs at least one stop"]

    stops = [s for s in (stops if isinstance(stops, list) else []) if isinstance(s, dict)]
    if shape == "single_base" and len(stops) > 1:
        problems.append("single_base means one stop; use multi_city or open_jaw")
    if shape in ("multi_city", "open_jaw") and len(stops) < 2:
        problems.append(f"{shape} needs at least two stops")
    if shape == "open_jaw" and skeleton.get("entry") == skeleton.get("exit"):
        problems.append("open_jaw needs different entry and exit points")

    if not stops:
        return problems + ["the skeleton has no stops"]
    if not isinstance(stops[0], dict):
        return problems + ["every stop must be an object"]
    if not stops[0].get("arrival_day_light"):
        problems.append("the arrival day must be light: no anchor on the first day")

    # Every leg that arrives somewhere, not just the last one written: the nights rule is
    # about the journey that *got there*, and a short final hop into a city used to mask
    # a ten-hour arrival earlier in the same list ("Lisbon has 2 nights; 3 needed" became
    # silence once the trip returned to Lisbon).
    legs_into: dict[str, list[dict]] = {}
    for item in (legs if isinstance(legs, list) else []):
        if not isinstance(item, dict):
            problems.append("every leg must be an object")
            continue
        legs_into.setdefault(str(item.get("to")), []).append(item)
        if not item.get("tz_offset"):
            problems.append(f"leg {item.get('from')} -> {item.get('to')} has no time zone offset")
        if _int(item.get("minutes")) >= TRAVEL_DAY_MINUTES and not item.get("travel_day"):
            problems.append(f"leg {item.get('from')} -> {item.get('to')} is long enough to absorb a day and is not marked as one")
        if _int(item.get("minutes")) >= TRAVEL_DAY_MINUTES and item.get("arrival_anchor"):
            problems.append(f"leg {item.get('from')} -> {item.get('to')} lands on an anchor: nothing timed after a long transfer")

    places = [str(s.get("place")) for s in stops if isinstance(s, dict)]
    origin = skeleton.get("origin")
    for item in legs:
        if not isinstance(item, dict):
            continue
        starts_at_origin = origin is not None and str(item.get("from")) == str(origin)
        if (not starts_at_origin and str(item.get("from")) not in places) or str(item.get("to")) not in places:
            problems.append(f"leg {item.get('from')} -> {item.get('to')} names a place that is not a stop")

    for index, item in enumerate(stops):
        if not isinstance(item, dict):
            continue
        nights = _int(item.get("nights"))
        inbound = max(
            (leg for leg in legs_into.get(str(item.get("place")), [])),
            key=lambda leg: _int(leg.get("minutes")),
            default=None,
        )
        needed = MIN_NIGHTS
        if inbound and _int(inbound.get("minutes")) >= LONG_LEG_MINUTES:
            needed = MIN_NIGHTS_AFTER_LONG_LEG
        if nights < needed:
            problems.append(f"{item.get('place')} has {nights} night(s); {needed} needed")
        if index == 0 and nights < MIN_NIGHTS:
            problems.append(f"{item.get('place')} is the arrival stop and needs at least {MIN_NIGHTS} nights")

    if skeleton.get("departure_day_is_last_night"):
        problems.append("the last night must be before the departure day, not on it")

    return problems


def summary(skeleton: dict) -> dict:
    return {
        "shape": skeleton.get("shape"),
        "stops": len(skeleton.get("stops") or []),
        "nights": nights_total(skeleton),
        "legs": len(skeleton.get("legs") or []),
        "travel_days": travel_days(skeleton),
        "usable": not validate(skeleton),
    }
