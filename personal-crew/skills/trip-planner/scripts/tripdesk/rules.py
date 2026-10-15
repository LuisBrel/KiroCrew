"""Rules that change on a date, and the dates they leave uncovered.

Entry rules, tax-refund mechanics and validity windows change between the day a
plan is written and the day a traveller flies. A single "current" rule is therefore
always a bug waiting for a date to expose it: rules are stored as versions with
`valid_from` / `valid_to`, and a plan resolves the version that applies to the
traveller's own dates.

An uncovered date is reported, never papered over with the nearest version.
"""

from __future__ import annotations

from datetime import datetime

from .evidence import resolve_rule


class RuleError(ValueError):
    """A malformed rule set."""


def rule(key: str, versions: list[dict]) -> dict:
    if not key:
        raise RuleError("a rule needs a key")
    if not versions:
        raise RuleError(f"rule {key}: no versions")
    for version in versions:
        if not version.get("value"):
            raise RuleError(f"rule {key}: a version without a value")
        if not version.get("source"):
            raise RuleError(f"rule {key}: a version without a source")
        for edge in ("valid_from", "valid_to"):
            stamp = version.get(edge)
            if stamp in (None, ""):
                continue
            if not is_iso_day(stamp):
                # A date nobody can parse becomes a version that covers every date, which is
                # the one failure this module exists to prevent: "01/11/2026" is not a
                # valid_to, it is a rule that silently covers the whole trip.
                raise RuleError(f"rule {key}: {edge} must be an ISO date (YYYY-MM-DD), got {stamp!r}")
    return {"key": key, "versions": versions}


def is_iso_day(value) -> bool:
    """Whether a value is an ISO `YYYY-MM-DD` date — the only shape a rule window takes."""
    try:
        datetime.strptime(str(value or "").strip()[:10], "%Y-%m-%d")
    except ValueError:
        return False
    return True


def resolve(rule_set: dict, on_date: str) -> dict | None:
    """The version in force on a date, or None when no version covers it."""
    for version in rule_set.get("versions") or []:
        matched = resolve_rule(version, on_date)
        if matched is not None:
            return {**matched, "key": rule_set.get("key"), "on_date": on_date}
    return None


def coverage_gaps(rule_set: dict, dates: list[str]) -> list[str]:
    """Dates with no version in force — each one is a hole to report."""
    return [d for d in dates if resolve(rule_set, d) is None]


def timeline(rule_sets: list[dict], dates: list[str]) -> dict:
    """What applies on each date, per rule, plus the gaps across the whole trip."""
    table: list[dict] = []
    gaps: dict[str, list[str]] = {}
    for date in dates:
        row = {"date": date, "rules": {}}
        for rule_set in rule_sets:
            version = resolve(rule_set, date)
            key = rule_set.get("key")
            if version is None:
                gaps.setdefault(key, []).append(date)
                row["rules"][key] = None
            else:
                row["rules"][key] = version.get("value")
        table.append(row)
    return {"table": table, "gaps": gaps, "ok": not gaps}
