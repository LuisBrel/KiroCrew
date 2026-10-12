#!/usr/bin/env python3
"""Deterministic KiroCrew briefing for the voice agent ("brief me").

Zero model tokens: reads the local session store, the loop registry and the
cron registry, diffs against the last brief for continuity ("what changed
since we last spoke"), and renders a short spoken script. The delegated
KiroCrew agent relays it; the voice-brief skill documents that flow.

Usage:
  python3 voice_brief.py                spoken script; advances the last-brief state
  python3 voice_brief.py --peek         spoken script; does NOT advance the state
  python3 voice_brief.py --json         machine payload (advances the state)
  python3 voice_brief.py --teaser       one-line attention teaser when NEW signals
                                        exist (exit 0); exit 3 when none
  python3 voice_brief.py --chat NAME    detail view for one chat (title or slot
                                        fragment); exit 4 when nothing matched
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

CREW = Path.home() / ".kiro" / "crew"
SESSIONS_DIR = CREW / "sessions"
LOOPS_PATH = CREW / "autonudge.json"
CRONS_PATH = CREW / "crons.json"
STATE_PATH = CREW / "workspace" / "state" / "voice_brief.json"

DEFAULT_WINDOW_HOURS = 24
MAX_SESSIONS = 60
SNIPPET_CHARS = 150
TITLE_CHARS = 44
WAITING_MIN_MINUTES = 45
WAITING_MAX_HOURS = 6
CHAT_LOOKBACK_HOURS = 72

ATTENTION = re.compile(
    r"\b(error|failed|failing|failure|blocked|stalled|denied|timed out|timeout|crash)\b",
    re.I,
)


def _read_state() -> dict:
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write_state(epoch: float, briefs: int) -> None:
    try:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(
            json.dumps(
                {
                    "last_brief_epoch": epoch,
                    "last_brief_at": datetime.fromtimestamp(epoch).isoformat(timespec="seconds"),
                    "briefs": briefs,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    except OSError:
        pass


def _snippet(value: object) -> str:
    if isinstance(value, list):
        parts: list[str] = []
        for item in value:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
        value = " ".join(parts)
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text[:SNIPPET_CHARS]


def _session_meta(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            first = fh.readline(16384)
        data = json.loads(first)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _session_messages(path: Path, limit: int = 1, max_bytes: int = 32768) -> list[dict]:
    """Newest-first user/assistant messages from the tail of one session file."""
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
            chunk = fh.read()
    except OSError:
        return []
    found: list[dict] = []
    lines = chunk.decode("utf-8", "replace").splitlines()
    for line in reversed(lines[-120:]):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict) or entry.get("_type"):
            continue
        role = entry.get("role")
        if role in ("user", "assistant") and entry.get("content"):
            found.append(
                {
                    "role": str(role),
                    "text": _snippet(entry.get("content")),
                    "ts": str(entry.get("ts") or ""),
                }
            )
            if len(found) >= limit:
                break
    return found


def _collect(now_epoch: float, window_hours: int) -> list[dict]:
    cutoff = now_epoch - window_hours * 3600
    rows: list[dict] = []
    try:
        files = sorted(SESSIONS_DIR.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return []
    for path in files[:MAX_SESSIONS]:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if mtime < cutoff:
            break
        meta = _session_meta(path)
        rows.append(
            {
                "file": path.name,
                "title": str(meta.get("title") or path.stem)[:TITLE_CHARS],
                "agent": str(meta.get("agent") or ""),
                "updated": mtime,
                "last": (_session_messages(path, 1) or [None])[0],
            }
        )
    return rows


def _loops() -> list[dict]:
    try:
        data = json.loads(LOOPS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    loops = data.get("loops") if isinstance(data, dict) else None
    active: list[dict] = []
    if isinstance(loops, list):
        for loop in loops:
            if isinstance(loop, dict) and loop.get("active") is not False:
                active.append(
                    {
                        "slot": str(loop.get("slot_key") or ""),
                        "message": _snippet(loop.get("message"))[:90],
                    }
                )
    return active


def _cron_count() -> int:
    try:
        data = json.loads(CRONS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    jobs = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(jobs, list):
        return 0
    return sum(1 for job in jobs if not isinstance(job, dict) or job.get("enabled") is not False)


def build_payload(now: datetime, window_hours: int) -> dict:
    now_epoch = now.timestamp()
    state = _read_state()
    last = float(state.get("last_brief_epoch") or 0.0)
    rows = _collect(now_epoch, window_hours)

    attention: list[dict] = []
    waiting: list[dict] = []
    completed = 0
    for row in rows:
        last_msg = row["last"] or {}
        text = str(last_msg.get("text") or "")
        role = str(last_msg.get("role") or "")
        fresh = row["updated"] > last
        if ATTENTION.search(text):
            attention.append(
                {
                    "title": row["title"],
                    "file": row["file"],
                    "agent": row["agent"],
                    "snippet": text,
                    "updated": row["updated"],
                    "new": fresh,
                }
            )
        elif role == "user" and fresh:
            age = now_epoch - row["updated"]
            if WAITING_MIN_MINUTES * 60 < age < WAITING_MAX_HOURS * 3600:
                waiting.append({"title": row["title"], "file": row["file"], "updated": row["updated"], "new": True})
        elif role == "assistant":
            completed += 1

    return {
        "generated_at": now.isoformat(timespec="seconds"),
        "window_hours": window_hours,
        "last_brief_at": state.get("last_brief_at"),
        "first_brief": last <= 0.0,
        "sessions_touched": len(rows),
        "new_since_last": sum(1 for row in rows if row["updated"] > last),
        "attention": attention,
        "waiting": waiting,
        "completed": completed,
        "loops": _loops(),
        "cron_jobs": _cron_count(),
    }


def render_spoken(payload: dict) -> str:
    gen = datetime.fromisoformat(payload["generated_at"])
    lines = [f"Wanda brief, {gen.strftime('%a %H:%M')}."]
    if payload["first_brief"]:
        lines.append(
            f"First brief — baseline set. {payload['sessions_touched']} chats active in the last "
            f"{payload['window_hours']} hours."
        )
    else:
        lines.append(f"Since your last brief: {payload['new_since_last']} chats moved.")
    attention = payload["attention"]
    if attention:
        lines.append(f"Needs attention: {len(attention)}.")
        for item in attention[:3]:
            lines.append(f"  - {item['title']}: {item['snippet']}")
    else:
        lines.append("Nothing flagged needs attention.")
    waiting = payload["waiting"]
    if waiting:
        lines.append(
            "Possibly waiting on you: " + "; ".join(item["title"] for item in waiting[:3]) + "."
        )
    if payload["loops"]:
        lines.append(f"Running: {len(payload['loops'])} loop(s).")
    lines.append(
        f"Scheduled jobs: {payload['cron_jobs']}. Chats finished in the window: {payload['completed']}."
    )
    lines.append("Ask about any chat by name for details.")
    return "\n".join(lines)


def _match_sessions(query: str, now: datetime, window_hours: int) -> list[dict]:
    needle = query.strip().lower()
    if not needle:
        return []
    return [
        row
        for row in _collect(now.timestamp(), window_hours)
        if needle in f"{row['file']} {row['title']} {row['agent']}".lower()
    ]


def render_chat(row: dict, now: datetime) -> str:
    messages = _session_messages(Path(SESSIONS_DIR / row["file"]), 4)
    when = datetime.fromtimestamp(row["updated"]).strftime("%a %H:%M")
    lines = [f"Chat: {row['title']} — agent {row['agent'] or 'unknown'}, last active {when}."]
    if not messages:
        lines.append("No readable messages found.")
        return "\n".join(lines)
    latest = messages[0]
    if latest["role"] == "user":
        age_min = int((now.timestamp() - row["updated"]) / 60)
        lines.append(
            f"Waiting on the agent — last entry is the user's ({age_min} min ago): {latest['text']}"
        )
        if len(messages) > 1:
            lines.append(f"Before that, the agent said: {messages[1]['text']}")
    else:
        lines.append(f"Last agent message: {latest['text']}")
        if len(messages) > 1 and messages[1]["role"] == "user":
            lines.append(f"Answering the user's: {messages[1]['text'][:120]}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KiroCrew voice brief (deterministic)")
    parser.add_argument("--json", action="store_true", help="machine payload")
    parser.add_argument("--peek", action="store_true", help="do not advance the last-brief state")
    parser.add_argument("--teaser", action="store_true", help="exit 0 with a one-line teaser when new signals exist")
    parser.add_argument("--window-hours", type=int, default=DEFAULT_WINDOW_HOURS)
    parser.add_argument("--chat", default="", help="detail view for one chat (title or slot fragment)")
    args = parser.parse_args(argv)

    now = datetime.now()
    window = max(1, min(args.window_hours, 168))

    if args.chat:
        lookup = max(CHAT_LOOKBACK_HOURS, window)
        matches = _match_sessions(args.chat, now, lookup)
        if not matches:
            recent = "; ".join(row["title"] for row in _collect(now.timestamp(), lookup)[:5])
            print(f'No chat matched "{args.chat}". Recent: {recent}')
            return 4
        print(render_chat(matches[0], now))
        return 0

    payload = build_payload(now, window)

    if args.teaser:
        fresh = [item for item in payload["attention"] if item.get("new")]
        if fresh:
            first = fresh[0]
            print(f"{len(fresh)} chat(s) need attention — first: {first['title']}: {first['snippet'][:80]}")
            return 0
        return 3

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_spoken(payload))

    if not args.peek:
        state = _read_state()
        _write_state(now.timestamp(), int(state.get("briefs") or 0) + 1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
