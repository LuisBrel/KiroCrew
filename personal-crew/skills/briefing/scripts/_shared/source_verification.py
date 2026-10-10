# Generated from personal-crew lib/source_verification/__init__.py.
# Refresh with personal-crew lib/sync_source_verification.py.

"""Pure, network-free primitives shared by source-ledger validators.

The package deliberately knows nothing about a skill's rule IDs or user-facing
messages.  Skill validators map these primitives to their own contracts.
"""

from __future__ import annotations

import datetime as _dt
import re
from pathlib import PurePosixPath
from urllib.parse import urlsplit

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HTTP_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
_DRIVE_PATH_RE = re.compile(r"^[A-Za-z]:")


def parse_iso_date(value):
    """Return a ``date`` for a strict ISO date, otherwise ``None``."""
    if not isinstance(value, str) or not ISO_DATE_RE.match(value):
        return None
    try:
        return _dt.datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def is_safe_http_url(value):
    """Accept HTTP(S) URLs without embedded credentials."""
    if not isinstance(value, str) or not _HTTP_URL_RE.match(value):
        return False
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme.lower() in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


def is_safe_relative_path(value):
    """Accept a relative POSIX path without traversal or drive prefixes."""
    if not isinstance(value, str) or not value.strip() or "\\" in value:
        return False
    normalized = value.strip()
    path = PurePosixPath(normalized)
    return (
        not normalized.startswith("/")
        and not _DRIVE_PATH_RE.match(normalized)
        and ".." not in path.parts
        and normalized != "."
    )


def age_days(as_of, retrieved_at):
    """Return ``as_of - retrieved_at`` in days, or ``None`` for bad dates."""
    left = parse_iso_date(as_of)
    right = parse_iso_date(retrieved_at)
    if left is None or right is None:
        return None
    return (left - right).days


def is_fresh(as_of, retrieved_at, max_age_days):
    """Return whether a retrieval is on/before ``as_of`` and within its window."""
    age = age_days(as_of, retrieved_at)
    return (
        age is not None
        and isinstance(max_age_days, int)
        and not isinstance(max_age_days, bool)
        and 0 <= age <= max_age_days
    )


def extract_iso_dates(text):
    """Return strict ISO-date tokens found in arbitrary text."""
    if not isinstance(text, str):
        return []
    return re.findall(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)", text)


__all__ = [
    "ISO_DATE_RE",
    "age_days",
    "extract_iso_dates",
    "is_fresh",
    "is_safe_http_url",
    "is_safe_relative_path",
    "parse_iso_date",
]
