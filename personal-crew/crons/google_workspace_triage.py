#!/usr/bin/env python3
"""Cron: Google Workspace daily triage -- unread mail, today's calendar, health.

Deterministic, no-LLM: it runs the `google-workspace` skill's own tested CLI
(`gapi.py`) and renders a short markdown brief. Zero model tokens per wake.

Read-only: this brief only calls gapi read commands (status, gmail list,
cal events). It never sends, modifies, trashes or writes anything, and never
prints, logs or embeds a credential -- gapi keeps secrets in the macOS Keychain.

Registers as: crons/google_workspace_triage.py:main (relative to the personal-crew
app; moved here from the agents repository's crons/ on 2026-10-01).
Suggested schedule: daily, morning (e.g. 07:30 local).
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# This cron ships inside the Personal Crew app, beside the google-workspace skill it
# runs, so gapi.py is resolved from this file's own location: the same relative path
# in the kirocrew_apps checkout and in the installed app. No home-directory default.
APP_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = APP_ROOT / "skills" / "google-workspace" / "scripts" / "gapi.py"
TIMEOUT = 120


def _clip(text: str, limit: int) -> str:
    """Collapse whitespace and hard-truncate to `limit` characters."""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _run(*args: str) -> dict:
    """Run gapi.py with `args` and parse its JSON. Never raises."""
    if not SCRIPT.exists():
        return {"ok": False, "error": "gapi_missing"}
    try:
        res = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except OSError:
        return {"ok": False, "error": "exec_failed"}
    out = res.stdout.strip()
    if not out:
        # gapi reports setup failures (missing dependency, absent Keychain item)
        # on stderr with an empty stdout; surface that instead of a bare no_output.
        err = (res.stderr or "").strip().splitlines()
        detail = _clip(err[-1], 90) if err else "no output"
        return {"ok": False, "error": detail}
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {"ok": False, "error": "unreadable_output"}


def _inbox() -> tuple[list[str], int, str | None]:
    data = _run("gmail", "list", "--query", "is:unread in:inbox", "--max", "20")
    if data.get("ok") is False:
        return [], 0, str(data.get("error") or "unavailable")
    msgs = data.get("messages") or []
    count = data.get("count")
    if count is None:
        count = len(msgs)
    lines = []
    for msg in msgs[:10]:
        subject = _clip((msg.get("subject") or "(no subject)").strip(), 72)
        sender = _clip((msg.get("from") or "").strip(), 40)
        lines.append(f"  • **{subject}**" + (f" — {sender}" if sender else ""))
    return lines, int(count), None


def _calendar() -> tuple[list[str], str | None]:
    data = _run("cal", "events", "--days", "1", "--max", "25")
    if data.get("ok") is False:
        return [], str(data.get("error") or "unavailable")
    events = data.get("events") or []
    lines = []
    for ev in events[:12]:
        summary = _clip((ev.get("summary") or "(no title)").strip(), 72)
        start = ev.get("start") or {}
        if start.get("date") and not start.get("dateTime"):
            when = "all-day"
        else:
            when = (start.get("dateTime") or "")[11:16] or "—"
        lines.append(f"  • **{when}** {summary}")
    return lines, None


def _health() -> str:
    # gapi's --json is a ROOT-level flag: it must precede the subcommand
    # ("--json status"). The form "status --json" is rejected by argparse.
    data = _run("--json", "status")
    if data.get("ok") is False:
        return f"⚠️ unavailable ({data.get('error') or 'unavailable'})"
    result = data.get("result")
    if not result:
        return "⚠️ unavailable (no_output)"
    account = data.get("account")
    return f"{result} · {account}" if account else str(result)


def main(ctx) -> None:
    today = datetime.now()
    heading = today.strftime("%a %d %b")

    if not SCRIPT.exists():
        ctx.notify(
            f"📬 **Google brief — {heading}**\n\n"
            f"⚠️ unavailable (gapi.py not found: {SCRIPT})"
        )
        return

    inbox_lines, inbox_count, inbox_err = _inbox()
    cal_lines, cal_err = _calendar()
    health = _health()

    parts = [f"📬 **Google brief — {heading}**", ""]

    parts.append("**Inbox**")
    if inbox_err:
        parts.append(f"  • ⚠️ unavailable ({inbox_err})")
    elif inbox_lines:
        # the list is capped at --max 20, so a full page means "20 or more"
        parts.append(f"  • {inbox_count}{'+' if inbox_count >= 20 else ''} unread")
        parts.extend(inbox_lines)
    else:
        parts.append("  • nothing unread")

    parts.append("")
    parts.append("**Calendar**")
    if cal_err:
        parts.append(f"  • ⚠️ unavailable ({cal_err})")
    elif cal_lines:
        parts.extend(cal_lines)
    else:
        parts.append("  • nothing scheduled")

    parts.append("")
    parts.append(f"**Health:** {health}")

    clear = (
        inbox_err is None and cal_err is None
        and not inbox_lines and not cal_lines
        and health.startswith("OK")
    )
    if clear:
        parts.append("")
        parts.append("_All clear — inbox empty, calendar clear, services healthy._")

    ctx.notify("\n".join(parts))


if __name__ == "__main__":
    class _MockCtx:
        def notify(self, message: str) -> None:
            print(message)

    main(_MockCtx())
