#!/usr/bin/env python3
"""Cron: Apple daily brief -- calendar, due reminders and unread mail.

Deterministic, no-LLM: it runs the `apple` skill's own tested CLI scripts and
renders a short markdown brief. Zero model tokens per wake.

Calendar + mail are permission-free (CalDAV + IMAP). Reminders come from the
Reminders APP via the Shortcuts bridge (day_snapshot --reminders app) because
the account's CalDAV list is a frozen pre-upgrade shadow the app never shows.

Registers as: crons/apple_daily_brief.py:main
Suggested schedule: daily, morning.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SKILL = Path.home() / ".kiro" / "crew" / "skills" / "apple" / "scripts"
TIMEOUT = 120


def _run(script: str, *args: str, timeout: int = TIMEOUT) -> dict:
    """Run one skill script and parse its JSON. Never raises."""
    path = SKILL / script
    if not path.exists():
        return {"ok": False, "error": "skill_script_missing"}
    try:
        res = subprocess.run([sys.executable, str(path), *args],
                             capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except OSError:
        return {"ok": False, "error": "exec_failed"}
    try:
        return json.loads(res.stdout.strip() or "{}")
    except json.JSONDecodeError:
        return {"ok": False, "error": "unreadable_output"}


def _calendar_lines() -> tuple[list[str], str | None]:
    data = _run("day_snapshot.py")
    if not data.get("calendar_ok"):
        return [], str(data.get("calendar_error") or "unavailable")
    events = data.get("calendar_events") or []
    if not events:
        return ["  • nothing scheduled"], None
    lines = []
    for ev in events[:12]:
        title = (ev.get("title") or "(no title)").strip()
        where = ev.get("calendar") or ""
        if ev.get("all_day"):
            when = "all-day"
        else:
            when = (ev.get("start") or "")[11:16] or "—"
        lines.append(f"  • **{when}** {title}" + (f" · {where}" if where else ""))
    return lines, None


def _reminder_lines() -> tuple[list[str], str | None]:
    # App-backed (real lists): the CalDAV list is a frozen pre-upgrade shadow,
    # so reminders.py reads were stale/empty. day_snapshot knows both paths.
    data = _run("day_snapshot.py", "--reminders", "app")
    if (not data.get("reminders_ok")
            and "timeout" in str(data.get("reminders_error") or "")):
        # A wedged/cold Reminders.app answers no AppleEvent (timeout) while
        # System Events stays fine (measured 2026-10-11: every event timed out
        # against the wedged instance; the same script returned in <5s after a
        # cold start). Warm-launch the app once and retry.
        try:
            subprocess.run(["open", "-g", "-a", "Reminders"], check=False)
            time.sleep(20)
        except OSError:
            pass
        data = _run("day_snapshot.py", "--reminders", "app")
    if not data.get("reminders_ok"):
        # each timed-out bridge attempt leaks a hung osascript; clear it (2026-10-12)
        subprocess.run(["pkill", "-f", "osascript .*notes-bridge"], check=False)
        return [], str(data.get("reminders_error") or "unavailable")
    items = data.get("reminders_due") or []
    seen = data.get("reminders_lists_seen")
    if not items:
        note = f"  • nothing due (saw {seen} lists)" if seen is not None else "  • nothing due"
        return [note], None
    lines = []
    for item in items[:12]:
        title = (item.get("title") or "(untitled)").strip()
        due = item.get("due") or "no date"
        marker = "overdue " if item.get("overdue") else ""
        where = item.get("list") or ""
        lines.append(f"  • **{marker}{due}** {title}" + (f" · {where}" if where else ""))
    return lines, None


def _mail_line() -> str:
    data = _run("day_snapshot.py", "--mail")
    if not data.get("mail_ok"):
        return "unavailable"
    unread = data.get("mail_unread")
    return f"{unread} unread" if unread is not None else "unknown"


def main(ctx) -> None:
    today = datetime.now()
    heading = today.strftime("%a %d %b")

    cal_lines, cal_err = _calendar_lines()
    rem_lines, rem_err = _reminder_lines()
    mail = _mail_line()

    # Shared formatter (BRIEF); legacy text kept as fallback.
    try:
        import importlib.util as _ilu, sys as _sys
        _spec = _ilu.spec_from_file_location(
            "imessage_format", Path(__file__).resolve().with_name("imessage_format.py"))
        _fmt = _ilu.module_from_spec(_spec)
        _sys.modules[_spec.name] = _fmt
        _spec.loader.exec_module(_fmt)
        def _items(lines, err, empty):
            if err:
                return [_fmt.Item(lead=f"Unavailable ({_fmt.sanitize_error(str(err), max_len=60)})")]
            vals = [ln.strip().lstrip("•- ").strip() for ln in lines if ln.strip()]
            vals = [v for v in vals if v and "nothing scheduled" not in v.lower() and "nothing due" not in v.lower()]
            return [_fmt.Item(lead=v) for v in vals] or [_fmt.Item(lead=empty, bullet=False)]
        _sections = [
            _fmt.Section(heading="CALENDAR", items=_items(cal_lines, cal_err, "Nothing scheduled.")),
            _fmt.Section(heading="REMINDERS", items=_items(rem_lines, rem_err, "Nothing due.")),
            _fmt.Section(heading="MAIL", items=[_fmt.Item(lead=mail, bullet=False)]),
        ]
        for _bubble in _fmt.format_message("BRIEF", heading, _sections):
            ctx.notify(_bubble, title="Apple Daily Brief")
        return
    except Exception:
        pass
    parts = [f"Apple brief — {heading}", ""]
    parts.append("Calendar")
    parts.extend(cal_lines if not cal_err else [f"  • unavailable ({cal_err})"])
    parts.append("")
    parts.append("Reminders")
    parts.extend(rem_lines if not rem_err else [f"  • unavailable ({rem_err})"])
    parts.append("")
    parts.append(f"Mail: {mail}")
    quiet = (not cal_err and cal_lines == ["  • nothing scheduled"]
             and not rem_err and rem_lines == ["  • nothing due"]
             and mail in ("0 unread", "unknown"))
    if quiet:
        parts.append("")
        parts.append("Clear day — nothing scheduled and nothing due.")
    ctx.notify("\n".join(parts), title="Apple Daily Brief")
