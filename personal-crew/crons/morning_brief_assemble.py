#!/usr/bin/env python3
"""Cron: assemble the morning brief -- personal half + the engine's news half.

Deterministic, no-LLM: calendar / reminders / mail never go to any model. It:
  1. reads the personal data through the apple skill (day_snapshot, with the
     same warm-launch + retry for a wedged Reminders.app that the 07:30 brief
     uses);
  2. merges in the engine's news sections from data/briefs/<date>-morning.md
     (written by the Personal Crew briefing engine, scheduled 08:00);
  3. on Mondays, adds an "Apps" section from the weekly app-estate audit
     (crons/app_health_check.py -- the same code the Weekly App Health Check
     cron runs). It is registered in the engine's registry as a "manual"
     section, so the lint's registry, order and consequence rules still hold;
  4. writes the app's slot brief
     skills/briefing/state/briefs/<date>-morning.md;
  5. runs the app's own linter over it and logs the verdict;
  6. notifies the assembled text.

Registers as: crons/morning_brief_assemble.py:main
Suggested schedule: daily 08:15 Europe/Madrid (after the 08:00 engine run).
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

APP = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"
SKILL = Path.home() / ".kiro" / "crew" / "skills" / "apple" / "scripts"
ENGINE_SCRIPTS = APP / "skills" / "briefing" / "scripts"
STATE_BRIEFS = APP / "skills" / "briefing" / "state" / "briefs"
PY313 = "/opt/homebrew/bin/python3.13"
TIMEOUT = 120
TZ = "Europe/Madrid"

# Registry section id -> exact title (state/config.json defaults).
APP_HEALTH_SCRIPT = Path.home() / ".kiro" / "crew" / "crons" / "app_health_check.py"

TITLES = {
    "priorities": "First thing today",
    "calendar": "Today",
    "mail": "Needs a reply",
    "research": "Research worth your time",
    "releases": "Shipped",
    "industry": "Industry",
}


def _run(script: str, *args: str, timeout: int = TIMEOUT) -> dict:
    """Run one apple-skill script and parse its JSON. Never raises."""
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


_DUE_RE = re.compile(r"(\d{1,2}) (\w+) (\d{4}) at (\d{2}):(\d{2})")
_MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], 1)}


def _due_parts(due: str) -> tuple[str, str]:
    """'Monday, 31 August 2026 at 06:00:00' -> ('2026-08-31', '06:00')."""
    m = _DUE_RE.search(due or "")
    if not m:
        return (due or "unknown", "")
    day, month, year, hh, mm = m.groups()
    iso = f"{year}-{_MONTHS.get(month, 1):02d}-{int(day):02d}"
    return iso, f"{hh}:{mm}"


def _personal_sections(cal: dict, rem: dict, mail: dict) -> tuple[list[str], list[str]]:
    """(markdown lines, notes about anything that could not be read)."""
    out: list[str] = []
    notes: list[str] = []

    items = (rem.get("reminders_due") or []) if rem.get("reminders_ok") else []
    overdue = sorted((i for i in items if i.get("overdue")),
                     key=lambda i: _due_parts(i.get("due") or "")[0])
    due_today = [i for i in items if not i.get("overdue")]

    if rem.get("reminders_ok") and (overdue or due_today):
        out.append(TITLES["priorities"])
        if overdue:
            oldest = _due_parts(overdue[0].get("due") or "")[0]
            names = ", ".join(f'"{str(i.get("title") or "").strip()}"' for i in overdue[:2])
            plural = "s" if len(overdue) > 1 else ""
            out.append(
                f"- Clear or reschedule the reminder{plural} overdue since {oldest} "
                f"({names}); they are the oldest open items, and otherwise every "
                f"day read re-reports them instead of the day ahead.")
        for item in due_today[:2]:
            _, hhmm = _due_parts(item.get("due") or "")
            title = str(item.get("title") or "").strip()
            where = str(item.get("list") or "").strip()
            lead = f"- {hhmm} {title}" if hhmm else f"- {title}"
            out.append(lead + (f" ({where})." if where else "."))
        out.append("")
    elif not rem.get("reminders_ok"):
        notes.append(f"reminders unavailable ({rem.get('reminders_error') or 'unknown'})")

    if cal.get("calendar_ok"):
        events = cal.get("calendar_events") or []
        if events:
            out.append(TITLES["calendar"])
            for ev in events[:3]:
                title = str(ev.get("title") or "(no title)").strip()
                if ev.get("all_day"):
                    out.append(f"- all-day {title}.")
                else:
                    start = str(ev.get("start") or "")[11:16]
                    end = str(ev.get("end") or "")[11:16]
                    when = f"{start}-{end}" if end else start
                    out.append(f"- {when} {title}.")
            out.append("")
    else:
        notes.append(f"calendar unavailable ({cal.get('calendar_error') or 'unknown'})")

    if mail.get("mail_ok") and mail.get("mail_unread") is not None:
        notes.append(f"needs a reply: not read (mail shows {mail['mail_unread']} unread)")
    else:
        notes.append("needs a reply: mail not readable this run")
    return out, notes


def _apps_section(now: datetime) -> tuple[list[str], list[str]]:
    """Mondays only: the weekly app-estate audit, as a brief section.

    Flat bullets (the linter refuses nested ones) capped at the registry's
    ``max_items`` of 4, each phrased with a consequence or an action so the
    "event with no consequence" rule stays quiet. The audit itself is the same
    code the Weekly App Health Check cron runs.
    """
    if now.weekday() != 0:
        return [], []
    try:
        spec = importlib.util.spec_from_file_location("app_health_check", APP_HEALTH_SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.collect(None)
    except Exception as exc:
        return [], [f"apps: the weekly check failed to run ({type(exc).__name__})"]

    checked, findings = result["checked"], result["findings"]
    lines = ["Apps"]
    if not findings:
        lines.append(f"- No action: all {checked} installed apps healthy (weekly check).")
    else:
        for finding in findings[:3]:
            lines.append(f"- Needs a look: {finding}")
        extra = len(findings) - 3
        if extra > 0:
            lines.append(
                f"- Needs a look: {extra} more finding(s) -- see the "
                "Weekly App Health Check notification.")
    lines.append("")
    return lines, []


def _engine_block(engine_md: Path) -> list[str] | None:
    """The engine's news sections, minus its title line and its own Gap line."""
    if not engine_md.exists():
        return None
    body = [ln for ln in engine_md.read_text(encoding="utf-8").splitlines()
            if not ln.startswith("Gap:")]
    if len(body) > 1 and body[0].startswith("Morning brief"):
        body = body[1:]
    while body and not body[0].strip():
        body = body[1:]
    return body if any(ln.strip() for ln in body) else None


def _missing_sections(text: str) -> list[str]:
    present = {ln.strip() for ln in text.splitlines()}
    return [tid for tid, title in TITLES.items() if title not in present]


def main(ctx) -> None:
    now = datetime.now()
    day = now.strftime("%Y-%m-%d")
    cal = _run("day_snapshot.py")
    rem = _run("day_snapshot.py", "--reminders", "app")
    if (not rem.get("reminders_ok")
            and "timeout" in str(rem.get("reminders_error") or "")):
        try:
            subprocess.run(["open", "-g", "-a", "Reminders"], check=False)
            time.sleep(20)
        except OSError:
            pass
        rem = _run("day_snapshot.py", "--reminders", "app")
    if not rem.get("reminders_ok"):
        # each timed-out bridge attempt leaks a hung osascript; clear it (2026-10-12)
        subprocess.run(["pkill", "-f", "osascript .*notes-bridge"], check=False)
    mail = _run("day_snapshot.py", "--mail")

    personal, notes = _personal_sections(cal, rem, mail)
    news = _engine_block(APP / "data" / "briefs" / f"{day}-morning.md")
    if news is None:
        notes.append("news half: engine markdown not found (see the News Brief artifact)")

    apps_lines, apps_notes = _apps_section(now)
    notes += apps_notes

    blocks = [f"Morning brief {day} ({TZ})", ""] + personal
    if news:
        blocks += news
    if apps_lines:
        if blocks and blocks[-1].strip():
            blocks.append("")
        blocks += apps_lines
    body = "\n".join(blocks).rstrip()
    missing = _missing_sections(body)
    gap_bits: list[str] = []
    if missing:
        gap_bits.append("not in this read: " + ", ".join(missing))
    gap_bits += notes
    # The registry expects an Apps section in every morning brief, and the lint
    # wants a gap note when one is missing. Tue-Sun the section is absent by
    # design (the audit is weekly), so say so -- but only when nothing else has
    # already produced a gap note.
    if not apps_lines and not apps_notes and not gap_bits:
        gap_bits.append("apps: weekly check, Mondays only")
    text = body + ("\n\nGap: " + "; ".join(gap_bits) if gap_bits else "") + "\n"

    STATE_BRIEFS.mkdir(parents=True, exist_ok=True)
    out = STATE_BRIEFS / f"{day}-morning.md"
    out.write_text(text, encoding="utf-8")

    lint_out = "not run"
    try:
        res = subprocess.run([PY313, str(ENGINE_SCRIPTS / "brief.py"), "lint", str(out)],
                             capture_output=True, text=True, timeout=120)
        found = re.search(r"\d+ ERROR, \d+ WARN", res.stdout or res.stderr or "")
        lint_out = found.group(0) if found else f"exit {res.returncode}"
    except (OSError, subprocess.SubprocessError) as exc:
        lint_out = f"lint failed: {type(exc).__name__}"

    print(f"morning-brief {day}: wrote {out} | lint: {lint_out}")
    # Shared formatter for the phone bubble; full text stays in the .md file.
    try:
        import importlib.util as _ilu, sys as _sys
        _spec = _ilu.spec_from_file_location(
            "imessage_format", Path(__file__).resolve().with_name("imessage_format.py"))
        _fmt = _ilu.module_from_spec(_spec)
        _sys.modules[_spec.name] = _fmt
        _spec.loader.exec_module(_fmt)
        _head, _, _rest = text.partition("\n")
        _secs = []
        _cur = []
        _cur_head = None
        for _ln in _rest.splitlines():
            _t = _ln.strip()
            if _t and _t.upper() == _t and len(_t) <= 32 and not _t.startswith("•"):
                if _cur or _cur_head:
                    _secs.append(_fmt.Section(heading=_cur_head, items=_cur))
                _cur, _cur_head = [], _t
            elif _t.startswith("•") or _t.startswith("-"):
                _cur.append(_fmt.Item(lead=_fmt.truncate_graphemes(_t.lstrip("•- "), 110)))
            elif _t:
                _cur.append(_fmt.Item(lead=_fmt.truncate_graphemes(_t, 110), bullet=False))
        if _cur or _cur_head:
            _secs.append(_fmt.Section(heading=_cur_head, items=_cur))
        for _b in _fmt.format_message("BRIEF", day, _secs, footer=f"Full brief saved · lint {lint_out}"):
            ctx.notify(_b, title=f"Morning brief {day}")
    except Exception:
        ctx.notify(text, title=f"Morning brief {day}")


if __name__ == "__main__":
    raise SystemExit("register as a script cron: crons/morning_brief_assemble.py:main")
