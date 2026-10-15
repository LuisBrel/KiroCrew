"""Licensed images, and the retention report.

An image in a plan is a published work, so the rule is absolute: no licence, no
image. `record()` refuses a file it cannot attribute, and the renderer will not embed
one that has no recorded licence — which means the artifact can only ever contain
images whose terms are written down beside them.

The second half of this module is the retention report. The app's storage policy
forbids automatic pruning, so this reports and never deletes: which trips are older
than the keep-window and which media folders are over the cap. Deleting is the
user's decision, made with the report in hand.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

KEEP_TRIPS = 10
MEDIA_CAP_BYTES = 50 * 1024 * 1024
LICENCES = ("CC0", "CC-BY", "CC-BY-SA", "public-domain", "vendor-permission", "own-work")
ATTRIBUTION_FILE = "attribution.jsonl"


class LicenceError(ValueError):
    """An image that cannot be attributed, or a licence nobody recognised."""


def record(slug: str, filename: str, *, licence: str, source_url: str, author: str | None = None,
           title: str | None = None, retrieved_at: str | None = None) -> dict:
    """Record an image's licence beside it. Refuses anything unattributable."""
    if licence not in LICENCES:
        raise LicenceError(f"licence must be one of {LICENCES}, got {licence!r}")
    if not str(source_url or "").strip():
        raise LicenceError("an image needs the page it came from")
    if licence not in ("CC0", "public-domain", "own-work") and not str(author or "").strip():
        raise LicenceError(f"{licence} requires the author to be named")
    entry = {
        "file": str(filename),
        "licence": licence,
        "author": author,
        "title": title,
        "source_url": str(source_url).strip(),
        "retrieved_at": retrieved_at or datetime.now(UTC).replace(microsecond=0).isoformat(),
    }
    return entry


def path_for(app_data: Path, slug: str) -> Path:
    return Path(app_data) / "trips" / slug / "media" / ATTRIBUTION_FILE


def load(app_data: Path, slug: str) -> list[dict]:
    target = path_for(app_data, slug)
    if not target.is_file():
        return []
    out = []
    for line in target.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def append(app_data: Path, slug: str, entry: dict) -> Path:
    target = path_for(app_data, slug)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return target


def licensed_images(app_data: Path, slug: str) -> dict[str, dict]:
    """filename -> its record, and only for files that actually exist on disk."""
    media_dir = Path(app_data) / "trips" / slug / "media"
    out: dict[str, dict] = {}
    for record_entry in load(app_data, slug):
        name = str(record_entry.get("file") or "")
        if name and (media_dir / name).is_file():
            out[name] = record_entry
    return out


def dir_size(path: Path) -> int:
    if not path.is_dir():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def retention_report(app_data: Path, *, keep_trips: int = KEEP_TRIPS,
                     media_cap_bytes: int = MEDIA_CAP_BYTES) -> dict:
    """What exceeds the keep-window or the media cap. Reports; never deletes."""
    trips_dir = Path(app_data) / "trips"
    if not trips_dir.is_dir():
        return {"trips": 0, "keep": keep_trips, "beyond_keep": [], "over_media_cap": [], "total_media_bytes": 0}
    entries = []
    for trip in sorted(p for p in trips_dir.iterdir() if p.is_dir()):
        stamp = trip.stat().st_mtime
        entries.append({
            "slug": trip.name,
            "modified": datetime.fromtimestamp(stamp, tz=UTC).replace(microsecond=0).isoformat(),
            "media_bytes": dir_size(trip / "media"),
            "has_partial": (trip / "PARTIAL.md").is_file(),
        })
    entries.sort(key=lambda e: e["modified"], reverse=True)
    return {
        "trips": len(entries),
        "keep": keep_trips,
        "beyond_keep": [e["slug"] for e in entries[keep_trips:]] if len(entries) > keep_trips else [],
        "over_media_cap": [e["slug"] for e in entries if e["media_bytes"] > media_cap_bytes],
        "total_media_bytes": sum(e["media_bytes"] for e in entries),
        "entries": entries,
        "note": "report only: nothing here is deleted, and an upcoming trip is never a candidate",
    }
