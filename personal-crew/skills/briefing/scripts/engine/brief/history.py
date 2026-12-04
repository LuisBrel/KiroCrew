"""Cross-run dedupe for the live brief: show only new or changed stories.

Each run file stores only the stories it SHOWED (new or updated). Comparing a run
with just the one before it therefore made an unchanged story flip-flop: hidden
in run 2 (it matched run 1), absent from run 2's file, so "new" again in run 3.
The fix is to compare against the union of every run inside a window
(``WINDOW_DAYS``), latest occurrence winning.

Pure functions over JSON-shaped dicts: no network, no agent-core import, so the
behaviour is testable offline.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

WINDOW_DAYS = 7

History = list[tuple[datetime, Path, dict]]


def canonical_key(item: dict[str, object]) -> str:
    """A stable identity: the URL without tracking parameters, else the normalised title."""
    source_ref = str(item.get("source_ref") or "").strip()
    if source_ref:
        parts = urlsplit(source_ref)
        if parts.scheme and parts.netloc:
            query = [(k, v) for k, v in parse_qsl(parts.query)
                     if not k.casefold().startswith(("utm_", "fbclid", "gclid"))]
            return "url:" + urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(),
                                        parts.path.rstrip("/"), urlencode(query), ""))
    title = re.sub(r"\W+", " ", str(item.get("title") or "").casefold()).strip()
    return "title:" + title


def fingerprint(item: dict[str, object]) -> tuple[str, str]:
    return (str(item.get("title") or "").strip().casefold(),
            str(item.get("summary") or "").strip().casefold())


def stamp_of(data: dict[str, object]) -> datetime:
    """Parse a stored run timestamp as timezone-aware.

    Older runs wrote `datetime.now().isoformat()` (no offset), newer runs write
    `datetime.now().astimezone()`. Comparing the two raised TypeError and took the
    pipeline down from 2026-09-12; naive stamps are read as local time.
    """
    stamp = datetime.fromisoformat(str(data.get("generated_at", "")))
    if stamp.tzinfo is None:
        stamp = stamp.astimezone()
    return stamp


def load_history(out_dir: Path, *, now: datetime, window_days: int = WINDOW_DAYS) -> History:
    """Every readable earlier run inside the window, oldest first.

    Call it BEFORE writing the new run: an existing file with today's slot name is
    the earlier same-slot run, and it counts (it used to be skipped, so a second
    run of a slot on one day re-showed everything the first had shown).
    """
    cutoff = now - timedelta(days=max(1, window_days))
    runs: History = []
    for path in out_dir.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            stamp = stamp_of(data)
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and isinstance(data.get("brief"), dict) and stamp >= cutoff:
            runs.append((stamp, path, data))
    runs.sort(key=lambda entry: entry[0])
    return runs


def _news_of(data: dict) -> list[dict]:
    brief = data.get("brief") or {}
    news = brief.get("news", []) if isinstance(brief, dict) else []
    other = brief.get("other_news", []) if isinstance(brief, dict) and data.get("slot") == "Personal Crew Radar" else []
    return [item for item in list(news or []) + list(other or []) if isinstance(item, dict)]


def compare_with_history(current: list[dict[str, object]], history: History,
                         ) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Return (visible stories, change summary) against every run in ``history``."""
    if not history:
        visible = [dict(item, change_status="new") for item in current]
        return visible, {"basis": "first retained run", "new": len(visible), "updated": 0,
                         "unchanged": 0, "not_returned": []}

    previous_by_key: dict[str, dict] = {}
    for _stamp, _path, data in history:  # oldest first: the latest occurrence wins
        for item in _news_of(data):
            previous_by_key[canonical_key(item)] = item

    visible: list[dict[str, object]] = []
    unchanged: list[str] = []
    new_count = updated_count = 0
    current_keys: set[str] = set()
    for item in current:
        key = canonical_key(item)
        current_keys.add(key)
        old = previous_by_key.get(key)
        if old is None:
            new_count += 1
            visible.append(dict(item, change_status="new"))
        elif fingerprint(item) != fingerprint(old) or (item.get("matched_topics") and not old.get("matched_topics")):
            updated_count += 1
            visible.append(dict(item, change_status="updated", previous_summary=old.get("summary", "")))
        else:
            unchanged.append(str(item.get("title") or "untitled"))

    latest = history[-1][2]
    not_returned = [str(item.get("title") or "untitled") for item in _news_of(latest)
                    if canonical_key(item) not in current_keys]
    first = str(history[0][2].get("generated_at") or "earliest run")
    return visible, {
        "basis": f"{len(history)} run(s) since {first}",
        "window_days": WINDOW_DAYS,
        "new": new_count,
        "updated": updated_count,
        "unchanged": len(unchanged),
        "unchanged_titles": unchanged[:50],
        "not_returned": not_returned[:50],
    }
