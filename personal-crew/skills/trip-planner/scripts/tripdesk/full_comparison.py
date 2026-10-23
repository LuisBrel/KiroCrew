"""Validation for a shortlist of complete, comparable trip plans.

The original shortlist compared totals. A full comparison also carries a route,
highlights, providers and a research-coverage matrix for each plan. The mode is
opt-in so existing workspaces keep their old contract while new country-scale
trips can require three genuinely different plans.
"""

from __future__ import annotations

from . import skeleton as skeleton_mod

FULL_MODE = "full_routes"
COVERAGE_CATEGORIES = {
    "getting_there": "Getting there",
    "intercity_transport": "Between cities",
    "lodging": "Lodging",
    "activities": "Things to do",
    "events": "Events and tickets",
    "food": "Food and reservations",
    "local_transport": "Local transport",
    "entry_and_money": "Entry and money",
    "safety_health_access": "Safety, health and access",
    "availability_booking": "Availability and booking routes",
}


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _ids(value) -> list[str]:
    entry = _dict(value)
    found = entry.get("evidence") or entry.get("sources") or []
    if isinstance(found, str):
        return [found]
    if not isinstance(found, list):
        return []
    return [str(item) for item in found]


def _nights(value) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def is_full(options: dict | None, plan: dict | None, request: dict | None) -> bool:
    options = _dict(options)
    plan = _dict(plan)
    request = _dict(request)
    comparison = _dict(options.get("comparison"))
    research = _dict(plan.get("research"))
    return (
        comparison.get("mode") == FULL_MODE
        or request.get("comparison_mode") == FULL_MODE
        or research.get("required") is True
    )


def route_signature(route: dict | None) -> tuple:
    """The actual endpoints, city order and nights."""
    route = _dict(route)
    return (
        str(route.get("entry") or ""),
        str(route.get("exit") or ""),
        tuple(
            (str(stop.get("place") or ""), _nights(stop.get("nights")))
            for stop in _list(route.get("stops"))
            if isinstance(stop, dict)
        ),
    )


def _resolve_ids(
    entry: dict,
    where: str,
    known_ids: set[str],
    errors: list[str],
    *,
    required: bool = True,
) -> None:
    ids = _ids(entry)
    if required and not ids:
        errors.append(f"{where}: no evidence id")
        return
    for evidence_id in ids:
        if evidence_id not in known_ids:
            errors.append(f"{where}: evidence id {evidence_id} does not exist")


def _validate_alternative(
    alt: dict,
    index: int,
    known_ids: set[str],
    errors: list[str],
) -> None:
    where = f"comparison plan {alt.get('label') or alt.get('id') or index + 1}"
    if not str(alt.get("id") or "").strip():
        errors.append(f"{where}: no id")
    if not str(alt.get("label") or "").strip():
        errors.append(f"{where}: no label")
    if not str(alt.get("summary") or "").strip():
        errors.append(f"{where}: no summary")
    if not str(alt.get("best_for") or "").strip():
        errors.append(f"{where}: no 'best_for' statement")
    if not any(str(item).strip() for item in _list(alt.get("tradeoffs"))):
        errors.append(f"{where}: no tradeoffs recorded")

    route = alt.get("route")
    if not isinstance(route, dict):
        errors.append(f"{where}: no route object")
    else:
        errors.extend(f"{where}: route: {problem}" for problem in skeleton_mod.validate(route))

    stops = {
        str(stop.get("place") or ""): _nights(stop.get("nights"))
        for stop in _list((route or {}).get("stops"))
        if isinstance(stop, dict)
    }
    cities = _list(alt.get("cities"))
    if not cities:
        errors.append(f"{where}: no city cards")
    seen_cities: set[str] = set()
    for city_index, raw in enumerate(cities):
        if not isinstance(raw, dict):
            errors.append(f"{where}: city {city_index + 1} must be an object")
            continue
        name = str(raw.get("name") or "").strip()
        city_where = f"{where}/city {name or city_index + 1}"
        if not name:
            errors.append(f"{city_where}: no name")
            continue
        if name in seen_cities:
            errors.append(f"{city_where}: city appears twice")
        seen_cities.add(name)
        if name not in stops:
            errors.append(f"{city_where}: city is not a stop in this plan's route")
        elif raw.get("nights") is not None and int(raw.get("nights") or 0) != stops[name]:
            errors.append(
                f"{city_where}: states {raw.get('nights')} nights, route says {stops[name]}"
            )
        for key in ("hook", "pitch", "best_for"):
            if not str(raw.get(key) or "").strip():
                errors.append(f"{city_where}: no {key}")
        known_for = [str(item).strip() for item in _list(raw.get("known_for")) if str(item).strip()]
        if len(known_for) < 3:
            errors.append(f"{city_where}: record at least three things it is known for")
        activities = _list(raw.get("activities"))
        if len(activities) < 2:
            errors.append(f"{city_where}: record at least two activity links or checks")
        for activity_index, activity in enumerate(activities):
            if not isinstance(activity, dict):
                errors.append(f"{city_where}/activity {activity_index + 1}: must be an object")
                continue
            activity_where = f"{city_where}/activity {activity.get('name') or activity_index + 1}"
            for key in ("name", "why"):
                if not str(activity.get(key) or "").strip():
                    errors.append(f"{activity_where}: no {key}")
            if activity.get("url") and not str(activity["url"]).startswith(("http://", "https://")):
                errors.append(f"{activity_where}: url must be public http(s)")
            _resolve_ids(activity, activity_where, known_ids, errors)
        for nearby_index, nearby in enumerate(_list(raw.get("nearby"))):
            if not isinstance(nearby, dict):
                errors.append(f"{city_where}/nearby {nearby_index + 1}: must be an object")
                continue
            nearby_where = f"{city_where}/nearby {nearby.get('name') or nearby_index + 1}"
            for key in ("name", "why"):
                if not str(nearby.get(key) or "").strip():
                    errors.append(f"{nearby_where}: no {key}")
            if nearby.get("url") and not str(nearby["url"]).startswith(("http://", "https://")):
                errors.append(f"{nearby_where}: url must be public http(s)")
            _resolve_ids(nearby, nearby_where, known_ids, errors)
        image = raw.get("image")
        image_where = f"{city_where}/image"
        if not isinstance(image, dict):
            errors.append(f"{image_where}: record a licensed file or a public image/source link")
        else:
            if not str(image.get("alt") or "").strip():
                errors.append(f"{image_where}: no alt text")
            if not image.get("file") and not image.get("source_url"):
                errors.append(f"{image_where}: needs an embedded file or a source link")
            if image.get("file") and "/" in str(image["file"]):
                errors.append(f"{image_where}: file must be a name inside the trip's media/")
            if image.get("source_url") and not str(image["source_url"]).startswith(("http://", "https://")):
                errors.append(f"{image_where}: source_url must be public http(s)")
    missing_cities = set(stops) - seen_cities
    if missing_cities:
        errors.append(f"{where}: city cards missing for {', '.join(sorted(missing_cities))}")

    highlights = _list(alt.get("highlights"))
    if len(highlights) < 3:
        errors.append(f"{where}: record at least three researched highlights")
    for item_index, raw in enumerate(highlights):
        if not isinstance(raw, dict):
            errors.append(f"{where}: highlight {item_index + 1} must be an object")
            continue
        label = raw.get("name") or item_index + 1
        item_where = f"{where}/highlight {label}"
        for key in ("name", "category", "why"):
            if not str(raw.get(key) or "").strip():
                errors.append(f"{item_where}: no {key}")
        _resolve_ids(raw, item_where, known_ids, errors)
        cost = raw.get("cost")
        if cost is not None:
            if not isinstance(cost, dict):
                errors.append(f"{item_where}: cost must be an object")
            elif cost and not all(cost.get(key) for key in ("amount", "currency", "as_of")):
                errors.append(f"{item_where}: a cost needs amount, currency and as_of")
        provider = raw.get("provider")
        if provider is not None and not isinstance(provider, dict):
            errors.append(f"{item_where}: provider must be an object")

    providers = _list(alt.get("providers"))
    if not providers:
        errors.append(f"{where}: no service providers recorded")
    provider_categories: set[str] = set()
    for provider_index, raw in enumerate(providers):
        if not isinstance(raw, dict):
            errors.append(f"{where}: provider {provider_index + 1} must be an object")
            continue
        label = raw.get("name") or provider_index + 1
        item_where = f"{where}/provider {label}"
        for key in ("category", "name", "what"):
            if not str(raw.get(key) or "").strip():
                errors.append(f"{item_where}: no {key}")
        provider_categories.add(str(raw.get("category") or ""))
        if not raw.get("url") and not raw.get("source"):
            errors.append(f"{item_where}: no url or source")
        _resolve_ids(raw, item_where, known_ids, errors)
    missing = {"transport", "lodging", "activity"} - provider_categories
    if missing:
        errors.append(
            f"{where}: provider coverage is missing {', '.join(sorted(missing))}"
        )


def _validate_research(plan: dict, known_ids: set[str], errors: list[str]) -> None:
    research = plan.get("research")
    if not isinstance(research, dict):
        errors.append("plan: full comparison requires research coverage")
        return
    if not str(research.get("scan_notes") or "").strip():
        errors.append("plan/research: no scan_notes")
    coverage = research.get("coverage")
    if not isinstance(coverage, dict):
        errors.append("plan/research: coverage must be an object")
        coverage = {}
    for category, label in COVERAGE_CATEGORIES.items():
        entry = coverage.get(category)
        if not isinstance(entry, dict):
            errors.append(f"plan/research: {label} ({category}) was not recorded")
            continue
        status = str(entry.get("status") or "")
        if status not in ("checked", "blocked", "not_applicable"):
            errors.append(
                f"plan/research/{category}: status must be checked, blocked or not_applicable"
            )
            continue
        if status == "checked":
            _resolve_ids(entry, f"plan/research/{category}", known_ids, errors)
        elif status == "blocked":
            gaps = [str(g).strip() for g in _list(entry.get("gaps")) if str(g).strip()]
            if not gaps:
                errors.append(f"plan/research/{category}: a blocked category needs its gap stated")
        elif not str(entry.get("why") or "").strip():
            errors.append(f"plan/research/{category}: not_applicable needs a reason")

    providers = _list(research.get("providers"))
    if not providers:
        errors.append("plan/research: no providers considered")
    for index, raw in enumerate(providers):
        if not isinstance(raw, dict):
            errors.append(f"plan/research/provider {index + 1}: must be an object")
            continue
        label = raw.get("name") or index + 1
        where = f"plan/research/provider {label}"
        for key in ("category", "name", "what"):
            if not str(raw.get(key) or "").strip():
                errors.append(f"{where}: no {key}")
        if not raw.get("url") and not raw.get("source"):
            errors.append(f"{where}: no url or source")
        _resolve_ids(raw, where, known_ids, errors)


def problems(
    options: dict | None,
    plan: dict | None,
    request: dict | None,
    known_ids: set[str],
) -> list[str]:
    """Every defect in a full-route comparison; empty for the legacy shortlist."""
    options, plan, request = _dict(options), _dict(plan), _dict(request)
    if not is_full(options, plan, request):
        return []
    errors: list[str] = []
    comparison = _dict(options.get("comparison"))
    alternatives = [alt for alt in _list(options.get("alternatives")) if isinstance(alt, dict)]
    try:
        minimum = int(comparison.get("minimum_plans") or 3)
    except (TypeError, ValueError):
        errors.append("options/comparison: minimum_plans must be a number")
        minimum = 3
    minimum = max(3, min(4, minimum))
    if len(alternatives) < minimum:
        errors.append(
            f"options/comparison: {len(alternatives)} plans recorded; {minimum} required"
        )

    ids = [str(alt.get("id") or "") for alt in alternatives]
    if len(ids) != len(set(ids)):
        errors.append("options/comparison: plan ids must be unique")
    signatures = [route_signature(_dict(alt.get("route"))) for alt in alternatives]
    if len(alternatives) >= 2 and len(set(signatures)) < len(alternatives):
        errors.append(
            f"options/comparison: all {len(alternatives)} plans need genuinely different "
            "entry/exit points, city order or nights"
        )
    for index, alt in enumerate(alternatives):
        _validate_alternative(alt, index, known_ids, errors)
    _validate_research(plan, known_ids, errors)
    return errors
