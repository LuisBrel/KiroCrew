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

from .paths import trip_dir

KEEP_TRIPS = 10
MEDIA_CAP_BYTES = 50 * 1024 * 1024
LICENCES = ("CC0", "CC-BY", "CC-BY-SA", "public-domain", "vendor-permission", "own-work")
ATTRIBUTION_FILE = "attribution.jsonl"
# The artifact inlines an image as a data URI, so the page carries the file's bytes: an
# 8 MiB image is already a 10 MiB source file, and a page that size stops being readable
# offline on a phone. The cap is per image; the report in this module covers the total.
MAX_IMAGE_BYTES = 8 * 1024 * 1024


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
    """The attribution file, with the slug checked the way every other path is.

    `paths.trip_dir` refuses a slug containing a separator or a leading dot; building this
    path by hand skipped that guard, so any caller that was not the CLI — which now checks
    the workspace first — could write outside the app's data root.
    """
    return Path(app_data) / "trips" / trip_dir(slug).name / "media" / ATTRIBUTION_FILE


def admit(app_data: Path, slug: str, filename: str) -> str:
    """Bring an image into the trip's own `media/` folder; return the name to record.

    A record is a promise that the artifact can inline the file, so the file has to be
    there: the named file must exist, be small enough to inline, and end up inside
    `<trip>/media/` under its own name. A file elsewhere is copied in rather than
    recorded as an absolute path the renderer would silently drop — which is what used
    to happen, and it turned a `recorded` line into an image that never appeared.
    """
    source = Path(filename).expanduser()
    if not source.is_file():
        raise LicenceError(f"no such image file: {source}")
    size = source.stat().st_size
    if size > MAX_IMAGE_BYTES:
        raise LicenceError(
            f"{source.name} is {size} bytes, over the {MAX_IMAGE_BYTES} byte cap for an image "
            "that is inlined in a self-contained page — resize it before recording it")
    target_dir = Path(app_data) / "trips" / slug / "media"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    if source.resolve() != target.resolve():
        if target.is_file() and target.read_bytes() != source.read_bytes():
            raise LicenceError(
                f"{target.name} is already in media/ with different content — rename the file "
                "before recording it, or the credit would describe the wrong image")
        target.write_bytes(source.read_bytes())
    return target.name


def record_image(app_data: Path, slug: str, filename: str, *, licence: str, source_url: str,
                 author: str | None = None, title: str | None = None,
                 retrieved_at: str | None = None) -> dict:
    """Admit the file, then keep exactly one record per image name.

    Re-recording the same image replaces its earlier line: two lines would leave the
    licence of an image to whichever happened to be written last.
    """
    name = admit(app_data, slug, filename)
    entry = record(slug, name, licence=licence, source_url=source_url, author=author,
                   title=title, retrieved_at=retrieved_at)
    existing = [row for row in load(app_data, slug) if str(row.get("file") or "") != name]
    target = path_for(app_data, slug)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in existing + [entry]),
                      encoding="utf-8")
    return entry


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
    """filename -> its record, for files that exist on disk and state their licence.

    The licence is checked here as well as at `record` time, because the absolute rule
    is about the image that gets *published*: a line written before the rule existed, or
    edited by hand, must not become an inlined picture with an empty credit.
    """
    media_dir = Path(app_data) / "trips" / slug / "media"
    out: dict[str, dict] = {}
    for record_entry in load(app_data, slug):
        name = str(record_entry.get("file") or "")
        if name and record_entry.get("licence") and (media_dir / name).is_file():
            out[name] = record_entry
    return out


def missing_images(app_data: Path, slug: str) -> list[dict]:
    """Recorded images whose file is gone — reported, never silently dropped.

    A missing file used to vanish: the picture was not inlined and its licence went with
    it, so nothing on the page said a credited image had been part of the plan.
    """
    media_dir = Path(app_data) / "trips" / slug / "media"
    return [
        entry for entry in load(app_data, slug)
        if str(entry.get("file") or "") and not (media_dir / str(entry["file"])).is_file()
    ]


def unlicensed_images(app_data: Path, slug: str) -> list[dict]:
    """Recorded images whose file is present but whose licence is not recorded.

    `licensed_images` skips them, which is right — and was silent, so a picture the plan
    had already counted on disappeared from the page with nothing said.
    """
    media_dir = Path(app_data) / "trips" / slug / "media"
    return [
        entry for entry in load(app_data, slug)
        if str(entry.get("file") or "") and not entry.get("licence")
        and (media_dir / str(entry["file"])).is_file()
    ]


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
