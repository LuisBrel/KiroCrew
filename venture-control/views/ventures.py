"""Venture's multi-venture views: Command, Growth, and Compute (file-backed under Ventures/).

Read-only views over ``Ventures/<slug>/`` inside the bound Business folder. Unavailable files or
host telemetry render as ``unknown``; nothing is fabricated or cached.
"""
from __future__ import annotations

import json
from typing import Any

from .business import MAX_JSON, MAX_TEXT, SLUG, Reader, Rejected, short

VENTURES_DIR = "Ventures"
MAX_ITEMS = 100


def _read_json(reader: Reader, rel: str, default: Any) -> Any:
    raw = reader.raw(rel, MAX_JSON)
    if raw is None:
        return default
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        reader.problem(rel, "invalid JSON; not read")
        return default


def _read_status(reader: Reader, rel: str) -> dict[str, str]:
    raw = reader.raw(rel, MAX_TEXT)
    if raw is None:
        return {"last_updated": "unknown", "summary": "unknown"}
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        reader.problem(rel, "not UTF-8 text")
        return {"last_updated": "unknown", "summary": "unknown"}
    last_updated, summary = "unknown", "unknown"
    for line in text.splitlines():
        if line.startswith("last_updated:"):
            last_updated = short(line.split(":", 1)[1], 40) or "unknown"
        elif line.startswith("summary:"):
            summary = short(line.split(":", 1)[1], 500) or "unknown"
    return {"last_updated": last_updated, "summary": summary}


def _slug(value: str | None) -> str:
    if not isinstance(value, str) or not SLUG.fullmatch(value):
        raise Rejected("venture is a lowercase slug")
    return value


def _venture_meta(reader: Reader, slug: str) -> dict[str, Any]:
    base = f"{VENTURES_DIR}/{slug}"
    meta = _read_json(reader, f"{base}/venture.json", {})
    if not isinstance(meta, dict):
        meta = {}
    status_info = _read_status(reader, f"{base}/status.md")
    apps = _read_json(reader, f"{base}/apps.json", [])
    blockers = _read_json(reader, f"{base}/blockers.json", [])
    decisions = _read_json(reader, f"{base}/decisions.json", [])
    waiting_decisions = [d for d in decisions if isinstance(d, dict) and d.get("status") == "waiting"] if isinstance(decisions, list) else []
    return {
        "slug": slug,
        "name": short(meta.get("name"), 120) or slug,
        "kind": short(meta.get("kind"), 40) or "unknown",
        "status": short(meta.get("status"), 40) or "unknown",
        "summary": short(meta.get("summary"), 300) or status_info["summary"],
        "updated_at": short(meta.get("updated_at"), 40) or status_info["last_updated"],
        "apps_count": len(apps) if isinstance(apps, list) else 0,
        "open_blockers": len(blockers) if isinstance(blockers, list) else 0,
        "pending_decisions": len(waiting_decisions),
    }


def ventures_list_view(reader: Reader) -> dict[str, Any]:
    all_slugs = [s for s in reader.entries(VENTURES_DIR, dirs=True) if SLUG.fullmatch(s)]
    items = [_venture_meta(reader, slug) for slug in all_slugs[:MAX_ITEMS]]
    return {"ventures": items, "problems": reader.problems, "truncated": reader.truncated or len(all_slugs) > MAX_ITEMS}


def venture_command_view(reader: Reader, raw_slug: str | None) -> dict[str, Any]:
    slug = _slug(raw_slug)
    base = f"{VENTURES_DIR}/{slug}"
    if reader.path(base) is None:
        raise Rejected(f"unknown venture: {slug}")
    meta = _venture_meta(reader, slug)
    status_info = _read_status(reader, f"{base}/status.md")
    milestones = _read_json(reader, f"{base}/milestones.json", [])
    apps = _read_json(reader, f"{base}/apps.json", [])
    blockers = _read_json(reader, f"{base}/blockers.json", [])
    decisions = _read_json(reader, f"{base}/decisions.json", [])
    m_list = milestones if isinstance(milestones, list) else []
    a_list = apps if isinstance(apps, list) else []
    b_list = blockers if isinstance(blockers, list) else []
    d_list = decisions if isinstance(decisions, list) else []
    truncated = reader.truncated or any(len(lst) > MAX_ITEMS for lst in (m_list, a_list, b_list, d_list))
    return {
        "venture": meta,
        "latest_status": status_info,
        "milestones": m_list[:MAX_ITEMS],
        "apps": a_list[:MAX_ITEMS],
        "blockers": b_list[:MAX_ITEMS],
        "decisions": d_list[:MAX_ITEMS],
        "problems": reader.problems,
        "truncated": truncated,
    }


def venture_growth_view(reader: Reader, raw_slug: str | None) -> dict[str, Any]:
    slug = _slug(raw_slug)
    base = f"{VENTURES_DIR}/{slug}"
    if reader.path(base) is None:
        raise Rejected(f"unknown venture: {slug}")
    channels = _read_json(reader, f"{base}/growth.json", [])
    c_list = channels if isinstance(channels, list) else []
    return {
        "venture": _venture_meta(reader, slug),
        "channels": c_list[:MAX_ITEMS],
        "telemetry_status": "unknown",
        "problems": reader.problems,
        "truncated": reader.truncated or len(c_list) > MAX_ITEMS,
    }


def venture_compute_view(reader: Reader, raw_slug: str | None) -> dict[str, Any]:
    slug = _slug(raw_slug)
    base = f"{VENTURES_DIR}/{slug}"
    if reader.path(base) is None:
        raise Rejected(f"unknown venture: {slug}")
    budget = _read_json(reader, f"{base}/compute-budget.json", {})
    if not isinstance(budget, dict):
        budget = {}
    local = budget.get("local") if isinstance(budget.get("local"), dict) else {}
    cloud = budget.get("cloud") if isinstance(budget.get("cloud"), list) else []
    return {
        "venture": _venture_meta(reader, slug),
        "period": short(budget.get("period"), 30) or "unknown",
        "local": local,
        "cloud": cloud[:MAX_ITEMS],
        "telemetry_status": "unknown",
        "problems": reader.problems,
        "truncated": reader.truncated or len(cloud) > MAX_ITEMS,
    }
