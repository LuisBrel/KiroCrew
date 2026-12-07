"""Shared research catalog and evidence state for the Research Bench workspace."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

import engine_reader
from runtime_config import RuntimeConfig

_NOTES = Path("docs/research_notes")
_CATALOG = _NOTES / "research_directions.json"
_DOCUMENT = _NOTES / "RESEARCH_DIRECTIONS.md"
_NOTEBOOK_EXPORT = Path("export/gemini_notebook_sources")
_SOURCE = "43_Research_Directions.md"
_NOTEBOOK_ID = re.compile(r"notebooks/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")
_STATES = {"blocked", "measured", "planned"}
_TRACKS = {"Agent", "Weight", "Serving"}


def _read_file(root: Path, relative: Path, limit: int = 300_000) -> bytes | None:
    """Return a bounded checkout file without following paths outside its root."""
    try:
        path = (root / relative).resolve(strict=True)
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            return None
        with path.open("rb") as stream:
            data = stream.read(limit + 1)
        return data if len(data) <= limit else None
    except (OSError, RuntimeError):
        return None


def _read_json(root: Path, relative: Path) -> dict:
    try:
        data = json.loads(_read_file(root, relative) or b"null")
        return data if isinstance(data, dict) else {}
    except (ValueError, RecursionError):
        return {}


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str) and item][:32]


def _catalog(cfg: RuntimeConfig) -> tuple[dict, str | None]:
    raw = _read_file(cfg.engine_root, _CATALOG)
    try:
        value = json.loads(raw or b"null")
        if isinstance(value, dict) and value.get("version") == 1 and isinstance(value.get("directions"), list):
            return value, hashlib.sha256(raw).hexdigest()
    except (ValueError, RecursionError):
        pass
    return {}, None


def read_notebook_state(cfg: RuntimeConfig, revision: str | None = None) -> dict:
    if revision is None:
        _, revision = _catalog(cfg)
    document = _read_file(cfg.engine_root, _DOCUMENT)
    current = bool(revision and document and f"Research catalog revision `{revision}`".encode() in document)
    manifest = _read_json(cfg.engine_root, _NOTEBOOK_EXPORT / "NOTEBOOK_SOURCES_MANIFEST.json")
    identifier = manifest.get("notebook_id")
    match = _NOTEBOOK_ID.fullmatch(identifier) if isinstance(identifier, str) else None
    result = {
        "name": manifest.get("notebook_name") if isinstance(manifest.get("notebook_name"), str) else "AI Research (Gemini Hub)",
        "url": f"https://notebook.google.com/u/0/notebook/{match[1]}" if match else None,
        "source_name": _SOURCE,
        "documentation": "ready" if current else "stale" if document else "missing",
        "drive": "pending" if match else "unavailable",
        "notebook": "unverified" if match else "unavailable",
        "drive_updated_at": None,
        "notebook_verified_at": None,
    }
    if not match or not current:
        return result
    saved = _read_json(cfg.engine_root, _NOTEBOOK_EXPORT / ".research_directions_drive_sync_state.json")
    files = saved.get("files") if isinstance(saved.get("files"), dict) else {}
    entry = files.get(_SOURCE)
    if not isinstance(entry, dict) or saved.get("folder_id") != manifest.get("target_drive_folder_id"):
        return result
    drive_file = entry.get("drive_file_id")
    if not isinstance(drive_file, str) or not drive_file or entry.get("md5") != hashlib.md5(document).hexdigest():
        return result
    result.update(drive="synced", drive_updated_at=entry.get("synced_at"))
    verified = _read_json(cfg.engine_root, _NOTEBOOK_EXPORT / ".research_directions_notebook_verification.json")
    if (
        verified.get("notebook_id") == identifier
        and verified.get("drive_file_id") == drive_file
        and verified.get("catalog_revision") == revision
        and verified.get("source_name") == _SOURCE
        and isinstance(verified.get("verified_at"), str)
        and (verified.get("document_sha256") == hashlib.sha256(document).hexdigest())
    ):
        result.update(notebook="verified", notebook_verified_at=verified["verified_at"])
    return result


def _evidence(cfg: RuntimeConfig, rows: Any) -> list[dict]:
    if not isinstance(rows, list):
        return []
    evidence = []
    for row in rows[:12]:
        if not isinstance(row, dict) or not isinstance(row.get("label"), str) or not isinstance(row.get("path"), str):
            continue
        root_id = row.get("root")
        if root_id not in ("engine", "workspace"):
            continue
        relative = Path(row["path"])
        if relative.is_absolute() or not relative.parts or any(part.startswith(".") for part in relative.parts):
            continue
        root = cfg.engine_root if root_id == "engine" else cfg.engine_root.parent
        try:
            full = (root / relative).resolve(strict=True)
            available = full.is_relative_to(root.resolve()) and full.is_file()
        except (OSError, RuntimeError):
            available = False
        workspace_path = Path(cfg.engine_root.name) / relative if root_id == "engine" else relative
        selected = {"label": row["label"], "path": relative.as_posix(), "workspace_path": workspace_path.as_posix(), "available": available}
        library = row.get("library")
        if available and isinstance(library, dict) and library.get("source") in ("research_notes", "scorecards"):
            library_path = library.get("path")
            if isinstance(library_path, str):
                expected = (_NOTES / library_path) if library["source"] == "research_notes" else Path(library_path)
                if root_id == "engine" and expected == relative:
                    selected["library"] = {"source": library["source"], "path": library_path}
        evidence.append(selected)
    return evidence


def read_research(cfg: RuntimeConfig, project: str = "") -> dict:
    catalog, revision = _catalog(cfg)
    reviewed_on = None
    try:
        reviewed_on = date.fromisoformat(catalog["reviewed_on"]).isoformat()
    except (KeyError, TypeError, ValueError):
        pass
    rows = catalog.get("directions", [])
    receipt_report = engine_reader.read_fusion_receipts(cfg, limit=200, latest=True) if rows else {}
    receipts = {}
    for item in receipt_report.get("receipts", []):
        item_id = item.get("candidate_id")
        if isinstance(item_id, str) and item_id not in receipts:
            receipts[item_id] = {k: item[k] for k in ("receipt_id", "candidate_id", "track", "verdict", "timestamp_utc", "n_samples", "git_sha") if k in item}

    directions = []
    for row in rows[:70]:
        if not isinstance(row, dict) or not all(isinstance(row.get(key), str) for key in ("status", "track")):
            continue
        if row["status"] not in _STATES or row["track"] not in _TRACKS:
            continue
        if not all(isinstance(row.get(key), str) and row[key] for key in ("id", "title", "question", "achievement", "blocker", "next_step")):
            continue
        campaigns = _string_list(row.get("campaigns"))
        relation = "shared" if not campaigns else "related" if project in campaigns else "other"
        stages = row.get("stages")
        if not isinstance(stages, list):
            stages = []
        directions.append({
            **{key: row[key] for key in ("id", "title", "track", "status", "question", "achievement", "blocker", "next_step")},
            "campaigns": campaigns,
            "scope": relation,
            "checkpoint": row.get("checkpoint") if isinstance(row.get("checkpoint"), str) else None,
            "stages": [{key: stage[key] for key in ("label", "value")} for stage in stages[:8]
                       if isinstance(stage, dict) and all(isinstance(stage.get(key), str) for key in ("label", "value"))],
            "evidence": _evidence(cfg, row.get("evidence")),
            "receipts": [receipts[item] for item in _string_list(row.get("receipt_ids")) if item in receipts],
        })
    return {
        "status": "available" if directions else "unavailable",
        "project": project or None,
        "reviewed_on": reviewed_on,
        "revision": revision,
        "directions": directions,
        "notebook": read_notebook_state(cfg, revision),
    }
