#!/usr/bin/env python3
"""Capture a live fixture for a candidate collector source (G10, G11, G12).

Run on the Mac, with Luis present. This is the ONLY way a collector source can
earn ``status: enabled``: its parser was written offline, so the live shape has
to be seen once and kept as a fixture the tests run against.

    python3 scripts/capture_live_fixture.py list
    python3 scripts/capture_live_fixture.py capture hf-daily-papers \\
        --approved "yes, capture it (Luis, 2026-10-02)"

``capture`` does ONE plain read-only GET of the source's registry ``url`` (no
login, no cookies), saves the body to ``tests/fixtures/live/<id>.<ext>`` with a
``<id>.meta.json`` beside it (url, status, time, size, sha256, Luis's words),
and parses it with the source's collector:

* exit 0 and ``PARSED n items``: run ``python3 -m pytest tests/test_live_fixtures.py``;
  if it passes, show Luis the items and, on his yes, set the source to
  ``status: enabled`` with ``approved:`` in ``config/source-registry.yaml``;
* exit 1 and ``PARSED 0 items``: the live shape differs from the offline
  parser. Keep the fixture, fix the collector against it, do NOT enable.

It refuses without ``--approved`` (Luis's words), for a source with no
collector, and for a non-https URL. It never edits the registry.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Callable

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import yaml  # noqa: E402

from app_paths import REGISTRY_PATH  # noqa: E402
from engine.brief.fetchers import collectors  # noqa: E402

Getter = Callable[[str], tuple[int, bytes]]


def _http_get(url: str) -> tuple[int, bytes]:
    """One plain GET. Network: only ever called on the Mac, never in tests."""
    import httpx

    resp = httpx.get(url, timeout=30, follow_redirects=True, headers={"User-Agent": "briefings-skill"})
    return resp.status_code, resp.content


def load_sources(registry_path: Path = REGISTRY_PATH) -> dict[str, dict]:
    raw = yaml.safe_load(Path(registry_path).read_text(encoding="utf-8")) or {}
    return {str(s["id"]): s for s in raw.get("sources") or [] if isinstance(s, dict) and s.get("collector")}


def capture(source_id: str, *, approved: str, registry_path: Path = REGISTRY_PATH,
            fixture_root: Path = collectors.LIVE_FIXTURE_DIR, get: Getter = _http_get,
            now: datetime | None = None) -> tuple[int, str]:
    """Return (exit code, message). Writes only under ``fixture_root``."""
    if len((approved or "").strip()) < 3:
        return 2, "capture REFUSED: no recorded yes from Luis (--approved \"<his words>\")"
    sources = load_sources(registry_path)
    source = sources.get(source_id)
    if source is None:
        return 2, f"capture REFUSED: {source_id!r} is not a registry source with a collector"
    url = str(source.get("url") or "")
    if not url.startswith("https://"):
        return 2, f"capture REFUSED: {source_id} url is not https"
    status, body = get(url)
    stamp = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
    if status != 200 or not body:
        return 1, f"capture FAILED: HTTP {status}, {len(body or b'')} bytes; nothing saved"
    target = collectors.fixture_path(source, fixture_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    meta = {"id": source_id, "url": url, "status": status, "fetched_at": stamp, "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(), "collector": source["collector"],
            "approved": approved.strip()}
    target.with_name(f"{source_id}.meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    try:
        items = collectors.parse(source, body, now=now)
    except Exception as exc:  # noqa: BLE001 - report, do not crash: the fixture is saved
        return 1, f"saved {target.name}; PARSE ERROR {type(exc).__name__}: fix the collector, do not enable"
    if not items:
        return 1, f"saved {target.name}; PARSED 0 items: the live shape differs, fix the collector, do not enable"
    sample = "; ".join(i.title[:60] for i in items[:3])
    return 0, f"saved {target.name}; PARSED {len(items)} items ({sample}). Next: pytest tests/test_live_fixtures.py"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="collector sources and whether a live fixture exists")
    c = sub.add_parser("capture", help="one GET, save the fixture, parse it")
    c.add_argument("source_id")
    c.add_argument("--approved", help="Luis's yes, in his words; refused without it")
    args = ap.parse_args(argv)
    if args.cmd == "list":
        for sid, source in sorted(load_sources().items()):
            have = "fixture" if collectors.has_live_fixture(source) else "NO fixture"
            print(f"{sid:22} {source.get('status'):10} {source['collector']:16} {have}")
        return 0
    code, message = capture(args.source_id, approved=args.approved or "")
    print(message, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
