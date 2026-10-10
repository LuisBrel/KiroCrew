"""The user's YouTube channel list: ``<app>/data/briefing/youtube-channels.json``.

A shared contract with the dashboard page that edits the list. The schema lives
in ``references/youtube-channels.schema.json``; both sides validate against it.

    {"schema": 1, "channels": [{"handle": "@x" | null, "channel_id": "UC..." | null,
      "url": "https://www.youtube.com/@x", "name": "...", "enabled": true,
      "added_at": "<ISO>", "source": "default" | "luis"}]}

Rules this module enforces:

* every entry has a handle or a channel id, both well formed; no duplicates;
  at most ``MAX_CHANNELS`` entries;
* the first time, the file is seeded from ``config/source-registry.yaml``.
  After that the file IS the list: a channel Luis removed never comes back
  from the registry;
* a missing parent folder or an unreadable or invalid file falls back to the
  registry defaults with a warning, never a crash, and an invalid file is never
  overwritten (it is the user's data);
* every write is atomic (temp file in the same folder, then rename), UTF-8, LF.

The fetcher may write back a channel id it resolved from a handle
(``record_resolved``), so later runs skip the channel-page read.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = 1
MAX_CHANNELS = 100
HANDLE_RE = re.compile(r"^@[A-Za-z0-9._-]{3,30}$")
CHANNEL_ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
SOURCES = ("default", "luis")
_FIELDS = ("handle", "channel_id", "url", "name", "enabled", "added_at", "source")
_FEED_ID_RE = re.compile(r"channel_id=(UC[A-Za-z0-9_-]{22})")


def is_iso(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def validate(doc: Any) -> list[str]:
    """Every problem with a channel document, in order. An empty list means valid.

    Mirrors references/youtube-channels.schema.json, plus the duplicate rule a
    JSON Schema cannot express.
    """
    if not isinstance(doc, dict):
        return ["the document is not a JSON object"]
    problems: list[str] = []
    extra = sorted(set(doc) - {"schema", "channels"})
    if extra:
        problems.append(f"unknown top-level keys: {', '.join(extra)}")
    if doc.get("schema") != SCHEMA_VERSION:
        problems.append(f"schema must be {SCHEMA_VERSION}")
    channels = doc.get("channels")
    if not isinstance(channels, list):
        return problems + ["channels must be a list"]
    if len(channels) > MAX_CHANNELS:
        problems.append(f"{len(channels)} channels, at most {MAX_CHANNELS}")
    handles: set[str] = set()
    ids: set[str] = set()
    for index, entry in enumerate(channels):
        where = f"channels[{index}]"
        if not isinstance(entry, dict):
            problems.append(f"{where} is not an object")
            continue
        missing = [f for f in _FIELDS if f not in entry]
        if missing:
            problems.append(f"{where} lacks {', '.join(missing)}")
        unknown = sorted(set(entry) - set(_FIELDS))
        if unknown:
            problems.append(f"{where} has unknown keys {', '.join(unknown)}")
        handle, cid = entry.get("handle"), entry.get("channel_id")
        if handle is not None and not (isinstance(handle, str) and HANDLE_RE.match(handle)):
            problems.append(f"{where}.handle {handle!r} is not @ plus 3-30 of A-Z a-z 0-9 . _ -")
        if cid is not None and not (isinstance(cid, str) and CHANNEL_ID_RE.match(cid)):
            problems.append(f"{where}.channel_id {cid!r} is not UC plus 22 characters")
        if handle is None and cid is None:
            problems.append(f"{where} needs a handle or a channel_id")
        url = entry.get("url")
        if not (isinstance(url, str) and url.startswith("https://www.youtube.com/")):
            problems.append(f"{where}.url must start with https://www.youtube.com/")
        name = entry.get("name")
        if not (isinstance(name, str) and name.strip()):
            problems.append(f"{where}.name is empty")
        if not isinstance(entry.get("enabled"), bool):
            problems.append(f"{where}.enabled must be true or false")
        if not is_iso(entry.get("added_at")):
            problems.append(f"{where}.added_at is not an ISO timestamp")
        if entry.get("source") not in SOURCES:
            problems.append(f"{where}.source must be one of {', '.join(SOURCES)}")
        if isinstance(handle, str):
            key = handle.casefold()
            if key in handles:
                problems.append(f"{where} duplicates handle {handle}")
            handles.add(key)
        if isinstance(cid, str):
            if cid in ids:
                problems.append(f"{where} duplicates channel_id {cid}")
            ids.add(cid)
    return problems


def seed_from_registry(registry_path: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Build the first channel document from the registry's YouTube entries.

    Enabled registry channels arrive enabled; candidates arrive switched off, so
    the dashboard can offer them without the brief fetching them.
    """
    stamp = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
    raw = yaml.safe_load(Path(registry_path).read_text(encoding="utf-8")) or {}
    channels: list[dict[str, Any]] = []
    for source in raw.get("sources") or []:
        if not isinstance(source, dict) or source.get("category") != "youtube":
            continue
        if source.get("status") not in ("enabled", "candidate"):
            continue
        handle = source.get("handle")
        handle = handle if isinstance(handle, str) and HANDLE_RE.match(handle) else None
        match = _FEED_ID_RE.search(str(source.get("url") or ""))
        cid = match.group(1) if match else None
        if handle is None and cid is None:
            continue
        channels.append({
            "handle": handle,
            "channel_id": cid,
            "url": f"https://www.youtube.com/{handle}" if handle else f"https://www.youtube.com/channel/{cid}",
            "name": str(source.get("name") or handle or cid),
            "enabled": source.get("status") == "enabled",
            "added_at": stamp,
            "source": "default",
        })
    return {"schema": SCHEMA_VERSION, "channels": channels[:MAX_CHANNELS]}


def write_atomic(path: Path, doc: dict[str, Any]) -> None:
    """Write the document whole or not at all: temp file in the same folder, then rename."""
    problems = validate(doc)
    if problems:
        raise ValueError("refusing to write an invalid channel file: " + "; ".join(problems[:3]))
    write_json_atomic(path, doc)


def write_json_atomic(path: Path, doc: dict[str, Any]) -> None:
    """Write ``doc`` as JSON whole or not at all: temp file in the same folder,
    then rename. UTF-8, LF. Callers validate first."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def load_channels(path: Path | None, registry_path: Path, *,
                  now: datetime | None = None) -> tuple[dict[str, Any], list[str]]:
    """Return (channel document, warnings). Never raises for a bad file.

    ``path`` None means "no channel file": the registry defaults are used and
    nothing is written (offline callers and tests).
    """
    warnings: list[str] = []
    if path is None:
        return seed_from_registry(registry_path, now=now), warnings
    path = Path(path)
    if not path.exists():
        doc = seed_from_registry(registry_path, now=now)
        try:
            write_atomic(path, doc)
            warnings.append("youtube_channels_seeded_from_registry")
        except (OSError, ValueError) as exc:
            warnings.append(f"youtube_channels_not_written:{type(exc).__name__}")
        return doc, warnings
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        warnings.append(f"youtube_channels_file_invalid:{type(exc).__name__}:using_registry_defaults")
        return seed_from_registry(registry_path, now=now), warnings
    problems = validate(doc)
    if problems:
        warnings.append(f"youtube_channels_file_invalid:{len(problems)}_problems:using_registry_defaults")
        return seed_from_registry(registry_path, now=now), warnings
    return doc, warnings


def read_channels(path: Path | None, registry_path: Path) -> tuple[dict[str, Any], list[str]]:
    """Like ``load_channels`` but never writes: a missing file means registry defaults.

    For readers (the renderer, ``youtube_scan.py``). Only the live brief run
    seeds the file, so a render or a scan never creates user data as a side effect.
    """
    if path is None or not Path(path).exists():
        return load_channels(None, registry_path)
    return load_channels(path, registry_path)


def enabled_targets(doc: dict[str, Any]) -> list[str]:
    """What the fetcher reads, in file order: the channel id when known, else the handle."""
    out: list[str] = []
    for entry in doc.get("channels") or []:
        if isinstance(entry, dict) and entry.get("enabled") is True:
            target = entry.get("channel_id") or entry.get("handle")
            if target:
                out.append(str(target))
    return out


def record_resolved(path: Path | None, handle: str, channel_id: str) -> bool:
    """Cache a channel id resolved from ``handle``. True when the file changed.

    Re-reads the file first, so an edit made since the run started is kept, and
    leaves an invalid file alone.
    """
    if path is None or not CHANNEL_ID_RE.match(channel_id or "") or not HANDLE_RE.match(handle or ""):
        return False
    path = Path(path)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if validate(doc):
        return False
    if any(isinstance(e, dict) and e.get("channel_id") == channel_id for e in doc["channels"]):
        return False
    changed = False
    for entry in doc["channels"]:
        if isinstance(entry, dict) and str(entry.get("handle") or "").casefold() == handle.casefold() \
                and entry.get("channel_id") is None:
            entry["channel_id"] = channel_id
            changed = True
            break
    if changed:
        try:
            write_atomic(path, doc)
        except (OSError, ValueError):
            return False
    return changed
