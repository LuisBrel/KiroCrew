"""One parser for a story's publish date, shared by the fetchers, the pipeline and the brief.

``parse_published`` returns an aware UTC datetime, or None when the source gave
nothing usable. It never invents a date and never falls back to fetch time, so
None means "the source did not say": the brief then shows the story's change
state ("new this run") instead of an age.

Accepted: an aware or naive datetime, a UTC ``time.struct_time`` (what
feedparser puts in ``*_parsed``), an epoch number, an ISO 8601 string (``Z`` or
an offset) and an RFC 2822 string (RSS ``pubDate``). A naive value is read as
UTC, as feeds without an offset are by convention.
"""

from __future__ import annotations

import calendar
import math
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime


def parse_published(value: object) -> datetime | None:
    """The publish moment as an aware UTC datetime, or None."""
    try:
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, time.struct_time):
            parsed = datetime.fromtimestamp(calendar.timegm(value), tz=UTC)
        elif isinstance(value, (int, float)):
            if not math.isfinite(value):
                return None
            parsed = datetime.fromtimestamp(value, tz=UTC)
        elif isinstance(value, str) and value.strip():
            text = value.strip()
            try:
                parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
            except ValueError:
                parsed = parsedate_to_datetime(text)
        else:
            return None
    except (TypeError, ValueError, OverflowError, OSError, IndexError):
        return None
    if parsed is None:
        return None
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).astimezone(UTC)


def published_iso(value: object) -> str | None:
    """``parse_published`` as an ISO string (``...+00:00``) for JSON payloads, or None."""
    parsed = parse_published(value)
    return parsed.isoformat() if parsed is not None else None
