#!/usr/bin/env python3
"""YouTube channel scan — one command, the whole chain.

    bounded Ego Lite page read through Laya -> diff against saved state
      -> description links (transcripts are manual/user-supplied only)

This replaces the retired world-updates desk's four-step ``scan-channel`` flow.
It reads only visible page rows through Ego Lite and Laya, and is read-only
apart from the state file you name explicitly. It has no API/feed/scraper or
automatic transcript fallback.

Examples
--------
    # what is new on a channel since last time (seeds state on first run)
    python scripts/youtube_scan.py scan "@intheworldofai" \
        --state data/youtube-state.json --limit 5

    # machine-readable
    python scripts/youtube_scan.py scan UC2WmuBuFq6gL08QYG-JjXKw --json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import stat
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine.brief.fetchers.youtube import fetch_youtube_live, resolve_channel_id  # noqa: E402
from engine.brief import youtube_channels  # noqa: E402

# The user's channel list (see engine/brief/youtube_channels.py) is read, never seeded, here.
from app_paths import INTERESTS_PATH, REGISTRY_PATH  # noqa: E402
from app_paths import YOUTUBE_CHANNELS_PATH as CHANNELS_PATH  # noqa: E402
STATE_VERSION = 1
STATE_CAP = 5_000_000


def _interests() -> dict:
    """interests.yaml as a mapping, or {} when it cannot be read (the scan still runs)."""
    try:
        import yaml

        data = yaml.safe_load(INTERESTS_PATH.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001 - a missing YAML module or file must not stop a scan
        return {}


def _configured_channels(raw: dict) -> list[str]:
    """Enabled channels from the channel file, else the registry defaults (``raw`` is unused)."""
    try:
        doc, warnings = youtube_channels.read_channels(CHANNELS_PATH, REGISTRY_PATH)
    except Exception:  # noqa: BLE001 - an unreadable registry leaves the scan with nothing to do
        return []
    for warning in warnings:
        print(f"youtube-scan: {warning}", file=sys.stderr)
    return youtube_channels.enabled_targets(doc)


def _load_state(path: Path | None) -> dict:
    if path is None:
        return {"version": STATE_VERSION, "seen": {}, "channels": {}}
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    except FileNotFoundError:
        return {"version": STATE_VERSION, "seen": {}, "channels": {}}
    except OSError as exc:
        raise ValueError("YouTube scan state could not be opened safely") from exc
    try:
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > STATE_CAP:
                raise ValueError("YouTube scan state must be a bounded regular file")
            raw = stream.read(STATE_CAP + 1)
        if len(raw) > STATE_CAP:
            raise ValueError("YouTube scan state exceeds its size limit")
        if not raw:
            return {"version": STATE_VERSION, "seen": {}, "channels": {}}
        data = json.loads(raw.decode("utf-8"))
        if isinstance(data, dict) and isinstance(data.get("seen"), dict):
            return data
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("YouTube scan state is invalid") from exc
    raise ValueError("YouTube scan state does not match its schema")


def _save_state(path: Path | None, state: dict) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(state, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if len(payload) > STATE_CAP:
        raise ValueError("YouTube scan state exceeds its size limit")
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    tmp = Path(tmp_name)
    try:
        try:
            os.fchmod(fd, 0o600)
            stream = os.fdopen(fd, "wb")
            fd = -1
        finally:
            if fd >= 0:
                os.close(fd)
        with stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        try:
            dir_fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    finally:
        tmp.unlink(missing_ok=True)


async def _scan(targets: list[str], *, limit: int, transcripts: bool, transcript_limit: int,
                state_path: Path | None, langs: tuple[str, ...] = ("en",),
                keywords: list[str] | None = None) -> dict:
    # Resolve once and pass ids on: fetch_youtube_live returns an id unchanged,
    # so the channel page is no longer read twice per run.
    resolved: dict[str, str | None] = {t: resolve_channel_id(t) for t in targets}
    items = await fetch_youtube_live(
        [resolved[t] or t for t in targets], max_items=limit, fetch_transcripts=False
    )
    state = _load_state(state_path)
    seen: dict[str, str] = state.setdefault("seen", {})
    first_run = not seen

    fresh = []
    for item in items:
        vid = str((item.raw or {}).get("video_id") or item.source_ref)
        if vid in seen:
            continue
        fresh.append(item)
        seen[vid] = str((item.raw or {}).get("published_at") or "")

    for target in targets:
        cid = resolved.get(target)
        if cid:
            state.setdefault("channels", {})[cid] = target

    _save_state(state_path, state)

    return {
        "resolved": {k: v for k, v in resolved.items()},
        "fetched": len(items),
        "new": len(fresh),
        "first_run": first_run,
        "state_path": str(state_path) if state_path else None,
        "transcript_status": "manual_only",
        "items": [
            {
                "channel_id": (item.raw or {}).get("channel_id"),
                "video_id": (item.raw or {}).get("video_id"),
                "title": item.title,
                "url": item.source_ref,
                "published_at": (item.raw or {}).get("published_at"),
                "links": [{"label": l, "url": u} for l, u in item.links],
                "highlights": (item.raw or {}).get("highlights", []),
            }
            for item in fresh
        ],
    }


def _render_markdown(result: dict) -> str:
    lines = []
    for target, cid in result["resolved"].items():
        lines.append(f"## {target}  ->  {cid or 'UNRESOLVED'}")
    lines.append("")
    if result["first_run"]:
        lines.append(f"_First run — seeded state; showing the newest {result['new']} videos._")
    else:
        lines.append(f"**{result['new']} new** of {result['fetched']} fetched.")
    for item in result["items"]:
        lines.append("")
        lines.append(f"### {item['title']}")
        lines.append(f"- {item['published_at'] or 'date unknown'}  ·  {item['url']}")
        if item["highlights"]:
            lines.append("- takeaways:")
            for h in item["highlights"]:
                lines.append(f"    - {h}")
        if item["links"]:
            lines.append("- links:")
            for link in item["links"][:12]:
                lines.append(f"    - [{link['label']}]({link['url']})")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("resolve", help="validate a supplied channel ID; handles and URLs are not resolved offline")
    r.add_argument("target")

    s = sub.add_parser("scan", help="read visible Ego Lite channel rows -> diff vs state -> links")
    s.add_argument("targets", nargs="*",
                   help="channels to scan; omit to scan every enabled channel in data/briefing/youtube-channels.json")
    s.add_argument("--state", help="state file (explicit; nothing is written without it)")
    s.add_argument("--limit", type=int, default=5)
    s.add_argument("--transcripts", action="store_true", help="deprecated; automatic caption retrieval is disabled")
    s.add_argument("--transcript-limit", type=int, default=3, help="deprecated compatibility option; ignored")
    s.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    if args.cmd == "resolve":
        print(resolve_channel_id(args.target) or "UNRESOLVED (no network lookup; use the Ego Lite visible page)")
        return 0

    raw = _interests()
    targets = list(args.targets) or _configured_channels(raw)
    if not targets:
        print("youtube-scan: no channel given and no enabled channel in the channel file", file=sys.stderr)
        return 2
    state_path = Path(args.state).expanduser() if args.state else None
    result = asyncio.run(_scan(
        targets, limit=max(1, args.limit), transcripts=args.transcripts,
        transcript_limit=max(0, args.transcript_limit), state_path=state_path,
    ))
    if args.transcripts:
        result["transcript_note"] = "Automatic caption retrieval is disabled; use the visible transcript in Ego Lite or supply authorized text."
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else _render_markdown(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
