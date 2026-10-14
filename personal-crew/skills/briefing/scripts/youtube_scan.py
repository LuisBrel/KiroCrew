#!/usr/bin/env python3
"""YouTube channel scan — one command, the whole chain.

    resolve @handle -> channel id -> channel uploads (Data API, feed fallback)
      -> diff against saved state -> (optional) transcript -> bullet highlights
      -> description links

This replaces the retired world-updates desk's four-step ``scan-channel`` flow. It is read-only
apart from the state file you name explicitly, and it reads through the Data
API (gapi's read-only grant; the channel feed stays the fallback) — no API key
of its own, no cookies.

Examples
--------
    # what is new on a channel since last time (seeds state on first run)
    python scripts/youtube_scan.py scan "@intheworldofai" \
        --state data/youtube-state.json --transcripts --limit 5

    # just resolve a handle to a channel id
    python scripts/youtube_scan.py resolve "@intheworldofai"

    # machine-readable
    python scripts/youtube_scan.py scan UC2WmuBuFq6gL08QYG-JjXKw --json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine.brief.fetchers.youtube import (  # noqa: E402
    attach_transcript,
    fetch_transcript,
    fetch_youtube_live,
    resolve_channel_id,
)
from engine.brief import youtube_channels  # noqa: E402
from engine.brief.interests import topic_keywords, transcript_langs  # noqa: E402

# The user's channel list (see engine/brief/youtube_channels.py) is read, never seeded, here.
from app_paths import INTERESTS_PATH, REGISTRY_PATH  # noqa: E402
from app_paths import YOUTUBE_CHANNELS_PATH as CHANNELS_PATH  # noqa: E402
STATE_VERSION = 1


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
    if path is None or not path.exists():
        return {"version": STATE_VERSION, "seen": {}, "channels": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("seen"), dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"version": STATE_VERSION, "seen": {}, "channels": {}}


def _save_state(path: Path | None, state: dict) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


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

    if transcripts and transcript_limit > 0:
        for item in fresh[:transcript_limit]:
            vid = str((item.raw or {}).get("video_id") or "")
            text = fetch_transcript(vid, langs=langs) if vid else None
            if text:
                attach_transcript(item, text, keywords=keywords)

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

    r = sub.add_parser("resolve", help="resolve @handle / URL / id to a channel id")
    r.add_argument("target")

    s = sub.add_parser("scan", help="resolve -> feed -> diff vs state -> transcript -> highlights -> links")
    s.add_argument("targets", nargs="*",
                   help="channels to scan; omit to scan every enabled channel in data/briefing/youtube-channels.json")
    s.add_argument("--state", help="state file (explicit; nothing is written without it)")
    s.add_argument("--limit", type=int, default=5)
    s.add_argument("--transcripts", action="store_true")
    s.add_argument("--transcript-limit", type=int, default=3)
    s.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    if args.cmd == "resolve":
        print(resolve_channel_id(args.target) or "UNRESOLVED")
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
        langs=transcript_langs(raw), keywords=topic_keywords(raw),
    ))
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else _render_markdown(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
