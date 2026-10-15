"""The destination profile — what makes Trip Desk work for any country.

Nothing in the engine hardcodes a country. A profile is built per destination and
holds one entry per required category: a value, the source it came from, and the day
it was read. The completeness gate is what stops a plan silently omitting the
things a traveller needs — cash culture, emergency numbers, entry rules.

Two distinctions matter, and they are the opposite of each other:

* **missing** — the category is absent. Always a defect.
* **unknown** — the category is present and says `unknown`, with a reason. A finding,
  not a defect: the plan can proceed and the reader can see the hole.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

REQUIRED_CATEGORIES: tuple[str, ...] = (
    "currency",
    "fx",
    "language",
    "script",
    "plugs",
    "voltage",
    "entry",
    "passport_validity",
    "tax_refund",
    "payments",
    "transit_card",
    "tipping",
    "driving",
    "emergency_numbers",
    "seasonal_hazards",
    "reservation_platforms",
    "official_sources",
)

# How long an entry may stand before it must be re-read. Days.
TTL_DAYS: dict[str, int] = {
    "fx": 7,
    "currency": 30,
    "entry": 30,
    "passport_validity": 30,
    "tax_refund": 30,
    "payments": 60,
    "transit_card": 180,
    "driving": 180,
    "emergency_numbers": 365,
    "plugs": 3650,
    "voltage": 3650,
    "language": 3650,
    "script": 3650,
    "tipping": 365,
    "seasonal_hazards": 365,
    "reservation_platforms": 180,
    "official_sources": 365,
}

# Categories whose staleness is a hard failure rather than a label: an entry rule,
# a money rule or an exchange rate that is out of date changes what a traveller can
# actually do, and a labelled-but-wrong rule is worse than a missing one.
CRITICAL = ("fx", "entry", "passport_validity", "tax_refund", "payments")


def empty(destination: str, country_codes: list[str] | None = None) -> dict:
    return {
        "destination": destination,
        "country_codes": list(country_codes or []),
        "updated_at": None,
        "categories": {},
    }


def entry(
    value: str,
    *,
    source: str,
    url: str | None = None,
    retrieved_at: str | None = None,
    reason: str | None = None,
    valid_from: str | None = None,
    valid_to: str | None = None,
) -> dict:
    """One category entry. An `unknown` value must carry its reason."""
    if not value or not str(value).strip():
        raise ValueError("a category entry needs a value (use 'unknown' with a reason)")
    if str(value).strip().lower() == "unknown" and not reason:
        raise ValueError("an unknown entry must carry a reason")
    if not source or not source.strip():
        raise ValueError("a category entry needs a source")
    return {
        "value": str(value).strip(),
        "source": source.strip(),
        "url": url or None,
        "retrieved_at": retrieved_at or datetime.now(UTC).replace(microsecond=0).isoformat(),
        "reason": reason,
        "valid_from": valid_from,
        "valid_to": valid_to,
    }


def set_category(profile: dict, name: str, value: dict) -> dict:
    if name not in REQUIRED_CATEGORIES:
        raise KeyError(f"unknown category: {name!r} (add it to REQUIRED_CATEGORIES first)")
    profile.setdefault("categories", {})[name] = value
    profile["updated_at"] = datetime.now(UTC).replace(microsecond=0).isoformat()
    return profile


def missing(profile: dict) -> list[str]:
    cats = profile.get("categories") or {}
    return [name for name in REQUIRED_CATEGORIES if name not in cats or not (cats[name] or {}).get("value")]


def unknown(profile: dict) -> list[str]:
    cats = profile.get("categories") or {}
    return [n for n in REQUIRED_CATEGORIES if str((cats.get(n) or {}).get("value", "")).strip().lower() == "unknown"]


def undated(profile: dict) -> list[str]:
    """Entries with no source or no read date — a claim nobody can check."""
    cats = profile.get("categories") or {}
    return [
        n
        for n in REQUIRED_CATEGORIES
        if n in cats and (not (cats[n] or {}).get("source") or not (cats[n] or {}).get("retrieved_at"))
    ]


def stale(profile: dict, now: datetime | None = None) -> dict[str, float]:
    """Category -> age in days, for entries past their TTL."""
    now = now or datetime.now(UTC)
    cats = profile.get("categories") or {}
    out: dict[str, float] = {}
    for name, ttl in TTL_DAYS.items():
        item = cats.get(name) or {}
        stamp = item.get("retrieved_at")
        if not stamp:
            continue
        try:
            read_at = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        except ValueError:
            out[name] = float("inf")
            continue
        if read_at.tzinfo is None:
            read_at = read_at.replace(tzinfo=UTC)
        age = (now - read_at).total_seconds() / 86400.0
        if age > ttl:
            out[name] = round(age, 1)
    return out


def stale_critical(profile: dict, now: datetime | None = None) -> list[str]:
    ages = stale(profile, now=now)
    return [n for n in CRITICAL if ages.get(n, 0) > TTL_DAYS[n]]


def completeness(profile: dict, now: datetime | None = None) -> dict:
    """The coverage gate: everything `check` needs, in one dict."""
    stale_all = stale(profile, now=now)
    return {
        "destination": profile.get("destination"),
        "missing": missing(profile),
        "unknown": unknown(profile),
        "undated": undated(profile),
        "stale": stale_all,
        "stale_critical": stale_critical(profile, now=now),
        "ok": not (missing(profile) or undated(profile) or stale_critical(profile, now=now)),
    }
