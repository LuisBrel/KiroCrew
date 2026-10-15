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

import math
from datetime import UTC, datetime, timedelta


def _parse_stamp(value) -> datetime | None:
    """An ISO date or datetime, or nothing. A stamp nobody can read is not a date."""
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return stamp.replace(tzinfo=UTC) if stamp.tzinfo is None else stamp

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
    if retrieved_at is not None and _parse_stamp(retrieved_at) is None:
        # An unparseable stamp used to become `inf` days old inside the gate: it looked
        # stale in Python and printed as `Infinity`, which is not JSON. Refuse it here,
        # where the writer can still fix it.
        raise ValueError(f"retrieved_at must be an ISO date or datetime, got {retrieved_at!r}")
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


def _categories(profile: dict) -> dict:
    """The category map as an object. A list or a string here is `{}`, not a crash."""
    cats = (profile or {}).get("categories")
    return cats if isinstance(cats, dict) else {}


def missing(profile: dict) -> list[str]:
    cats = _categories(profile)
    out = []
    for name in REQUIRED_CATEGORIES:
        item = cats.get(name)
        if not isinstance(item, dict) or not item.get("value"):
            out.append(name)
    return out


def unknown(profile: dict) -> list[str]:
    cats = _categories(profile)
    out = []
    for name in REQUIRED_CATEGORIES:
        item = cats.get(name)
        value = item.get("value", "") if isinstance(item, dict) else ""
        if str(value).strip().lower() == "unknown":
            out.append(name)
    return out


def undated(profile: dict) -> list[str]:
    """Entries with no source or no read date — a claim nobody can check."""
    cats = _categories(profile)
    out = []
    for name in REQUIRED_CATEGORIES:
        item = cats.get(name)
        if name not in cats:
            continue
        if not isinstance(item, dict) or not item.get("source") or not item.get("retrieved_at"):
            out.append(name)
    return out


def stale(profile: dict, now: datetime | None = None) -> dict[str, float]:
    """Category -> age in days, for entries past their TTL."""
    now = now or datetime.now(UTC)
    cats = profile.get("categories") or {}
    out: dict[str, float] = {}
    if not isinstance(cats, dict):
        return out
    for name, ttl in TTL_DAYS.items():
        item = cats.get(name)
        item = item if isinstance(item, dict) else {}
        stamp = item.get("retrieved_at")
        if not stamp:
            continue
        read_at = _parse_stamp(stamp)
        if read_at is None:
            out[name] = float("inf")
            continue
        age = (now - read_at).total_seconds() / 86400.0
        if age > ttl:
            out[name] = round(age, 1)
    return out


def stale_critical(profile: dict, now: datetime | None = None) -> list[str]:
    ages = stale(profile, now=now)
    ahead = set(future_categories(profile, now=now))
    return sorted({n for n in CRITICAL if ages.get(n, 0) > TTL_DAYS[n] or n in ahead})


def future_categories(profile: dict, now: datetime | None = None) -> list[str]:
    """Categories dated ahead of today. A read that has not happened is not a fresh read.

    Computed as an age, a future stamp is negative and every TTL comparison is
    `age > ttl`, so a profile read "next year" passed fx, entry, passport and tax-refund
    freshness without a word — the four categories that decide what a traveller may do.
    """
    now = now or datetime.now(UTC)
    cats = profile.get("categories") or {}
    out = set()
    if not isinstance(cats, dict):
        return out
    for name, item in cats.items():
        read_at = _parse_stamp((item or {}).get("retrieved_at") if isinstance(item, dict) else None)
        if read_at and read_at > now + timedelta(minutes=5):
            out.add(name)
    return sorted(out)


def unparsable(profile: dict) -> list[str]:
    """Categories whose read date cannot be parsed — named, never an `Infinity`."""
    cats = profile.get("categories")
    if not isinstance(cats, dict):
        return []
    out = []
    for name, item in cats.items():
        stamp = item.get("retrieved_at") if isinstance(item, dict) else None
        if stamp and _parse_stamp(stamp) is None:
            out.append(name)
    return sorted(out)


def completeness(profile: dict, now: datetime | None = None) -> dict:
    """The coverage gate: everything `check` needs, in one dict."""
    stale_all = stale(profile, now=now)
    bad_stamps = unparsable(profile)
    ahead = future_categories(profile, now=now)
    # `inf` is the internal marker for an unparseable stamp; it never leaves this
    # function, because `Infinity` is not JSON and every caller here is a machine.
    ages = {name: age for name, age in stale_all.items() if math.isfinite(age)}
    return {
        "destination": profile.get("destination"),
        "missing": missing(profile),
        "unknown": unknown(profile),
        "undated": undated(profile),
        "unparsable": bad_stamps,
        "dated_in_the_future": ahead,
        "stale": ages,
        "stale_critical": stale_critical(profile, now=now),
        "ok": not (missing(profile) or undated(profile) or bad_stamps or ahead
                   or stale_critical(profile, now=now)),
    }
