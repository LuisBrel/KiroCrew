"""Reusable traveller preferences shared across trip workspaces.

Only stable planning preferences belong here. Passport numbers, payment details,
credentials and other identity secrets are never accepted. The file lives under
the app's git-ignored data directory and is written atomically with mode 0600.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path

from . import paths

PROFILE_NAME = "_planner-profile.json"
MAX_BYTES = 64 * 1024
STRING_FIELDS = {
    "home_airport",
    "seat_preference",
    "baggage_preference",
    "dietary_needs",
    "accessibility",
    "pace",
    "stay_preferences",
    "notes",
}
LIST_FIELDS = {"loyalty_programmes"}
ALLOWED_FIELDS = STRING_FIELDS | LIST_FIELDS | {"passport_expiry"}


class PreferenceError(ValueError):
    """A preference profile that is unsafe or cannot be used."""


def profile_path() -> Path:
    return paths.trips_dir() / PROFILE_NAME


def _clean_string(value, field: str, *, limit: int = 240) -> str:
    if not isinstance(value, str):
        raise PreferenceError(f"{field} must be a string")
    cleaned = " ".join(value.split())
    if len(cleaned) > limit:
        raise PreferenceError(f"{field} must be at most {limit} characters")
    return cleaned


def _validate(raw) -> dict:
    if not isinstance(raw, dict):
        raise PreferenceError("preferences must be a JSON object")
    unknown = sorted(set(raw) - ALLOWED_FIELDS)
    if unknown:
        raise PreferenceError(
            "unknown preference field(s): " + ", ".join(unknown)
            + ". Never store passport numbers, payment details or credentials"
        )
    values = {}
    for field in STRING_FIELDS:
        if field not in raw:
            continue
        value = _clean_string(raw[field], field)
        if value:
            values[field] = value
    airport = values.get("home_airport")
    if airport and (len(airport) != 3 or not airport.isalpha() or airport.upper() != airport):
        raise PreferenceError("home_airport must be a three-letter uppercase IATA code")
    for field in LIST_FIELDS:
        if field not in raw:
            continue
        value = raw[field]
        if not isinstance(value, list):
            raise PreferenceError(f"{field} must be a list")
        if len(value) > 20:
            raise PreferenceError(f"{field} may contain at most 20 entries")
        cleaned = [_clean_string(entry, f"{field} entry", limit=120) for entry in value]
        values[field] = [entry for entry in cleaned if entry]
    expiry = raw.get("passport_expiry")
    if expiry is not None:
        if not isinstance(expiry, str):
            raise PreferenceError("passport_expiry must be an ISO date string")
        try:
            date.fromisoformat(expiry)
        except ValueError as exc:
            raise PreferenceError("passport_expiry must be an ISO date such as 2031-08-14") from exc
        values["passport_expiry"] = expiry
    return values


def load() -> dict | None:
    path = profile_path()
    if not path.is_file():
        return None
    if path.stat().st_size > MAX_BYTES:
        raise PreferenceError(f"{path.name} is larger than {MAX_BYTES} bytes")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PreferenceError(f"{path.name} is unreadable: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise PreferenceError(f"{path.name} must use schema 1")
    preferences = _validate(data.get("preferences") or {})
    return {
        "schema": 1,
        "updated_at": str(data.get("updated_at") or ""),
        "preferences": preferences,
        "path": "$DATA/trips/" + PROFILE_NAME,
    }


def save(source: str | Path) -> dict:
    path = Path(source).expanduser()
    if not path.is_file():
        raise PreferenceError(f"preference file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise PreferenceError(f"preference file is larger than {MAX_BYTES} bytes")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PreferenceError(f"preference file is unreadable: {exc}") from exc
    if isinstance(payload, dict) and "preferences" in payload:
        payload = payload.get("preferences")
    preferences = _validate(payload)
    record = {
        "schema": 1,
        "updated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "preferences": preferences,
    }
    target = profile_path()
    target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.chmod(0o600)
    temporary.replace(target)
    return {
        **record,
        "path": "$DATA/trips/" + PROFILE_NAME,
    }
