#!/usr/bin/env python3
"""Day snapshot: one compact brief of today across Calendar, Reminders, Mail.

Usage: day_snapshot.py [--mail] [--days N] [--reminders app|caldav|off]

Returns JSON: today's calendar events, reminders due today/overdue, and with
--mail the unread count from INBOX. Calendar + Reminders come over CalDAV (no
macOS permission); the mail section is skipped gracefully when credentials are
not configured.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_lib as L  # noqa: E402
import caldav_lib as C  # noqa: E402
import reminders as reminders_mod  # noqa: E402


_LAST_LIST_COUNT: list[int] = []


def _app_reminders_due(today: date, horizon: int) -> list[dict]:
    """Open reminders due within the horizon, read from Reminders.app.

    One bridge call. Undated reminders are skipped (same rule as CalDAV path).
    """
    end = datetime.combine(today + timedelta(days=horizon), datetime.min.time())
    delta = max(60, int((end - datetime.now()).total_seconds()))
    script = f'''
set lf to (character id 10)
set us to tab
set rs to linefeed
set cutoff to (current date) + {delta}
set nowD to (current date)
set out to ""
set firstErr to ""
tell application "Reminders"
	set listCount to (count of lists)
	set out to "LISTS:" & listCount & (character id 10)
	repeat with l in lists
		repeat with r in (reminders in l)
			try
				if (completed of r) is false then
					set dd to due date of r
					if dd is not missing value then
						if dd <= cutoff then
							set ov to "0"
							if dd < nowD then set ov to "1"
							set out to out & (name of r as string) & us & (name of l as string) & us & (dd as string) & us & ov & rs
						end if
					end if
				end if
			on error errMsg
				if firstErr is "" then set firstErr to errMsg
			end try
		end repeat
	end repeat
end tell
if out is "" and firstErr is not "" then return "ERROR:" & firstErr
return out
'''
    raw = L.run_bridge(script)
    if raw.strip().startswith("ERROR:"):
        raise L.SkillError("reminders_app_error: " + raw.strip()[:200])
    lines = raw.split("\n")
    if not lines or not lines[0].startswith("LISTS:"):
        raise L.SkillError("bridge_unexpected_output")
    try:
        list_count = int(lines[0].split(":", 1)[1])
    except ValueError:
        raise L.SkillError("bridge_unexpected_output") from None
    if list_count == 0:
        # The app exposed no lists -> this context cannot read Reminders
        # (seen in the scheduled/gateway context). Never report that as
        # "nothing due".
        raise L.SkillError("bridge_no_lists")
    _LAST_LIST_COUNT.append(list_count)
    out = []
    for record in lines[1:]:
        if not record.strip():
            continue
        parts = record.split("\t")
        if len(parts) >= 4:
            out.append({"title": parts[0], "list": parts[1], "due": parts[2],
                        "overdue": parts[3] == "1"})
    # Non-empty but unparseable output = a bridge/osascript error, NOT "nothing
    # due" -- say so instead of silently reporting an empty day.
    if raw.strip() and not out:
        raise L.SkillError("bridge_unexpected_output")
    return out[:50]


def main(argv: list[str]) -> "None":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mail", action="store_true")
    parser.add_argument("--days", type=int, default=1,
                        help="how many days ahead to include (default 1 = today)")
    parser.add_argument("--reminders", choices=["app", "caldav", "off"], default="app",
                        help="app = real lists via the Shortcuts bridge (default); "
                             "caldav = legacy shadow list; off = skip")
    args = parser.parse_args(argv)

    today = date.today()
    horizon = max(1, min(args.days, 31))
    snapshot: dict = {"date": today.strftime("%Y-%m-%d"), "backend": "caldav"}

    # Calendar: today's events (CalDAV, no permission needed)
    try:
        start = datetime.combine(today, datetime.min.time()).astimezone()
        events = C.events(start, start + timedelta(days=horizon))
        snapshot["calendar_events"] = [
            {"calendar": ev["calendar"], "title": ev["title"], "start": ev["start"],
             "end": ev["end"], "all_day": ev["all_day"], "location": ev["location"],
             "status": ev["status"]}
            for ev in events[:50]
        ]
        snapshot["calendar_ok"] = True
    except L.SkillError as exc:
        snapshot["calendar_events"] = []
        snapshot["calendar_ok"] = False
        snapshot["calendar_error"] = str(exc)

    # Reminders: due today or overdue.
    # Default source is the APP (the real lists): the CalDAV home only holds a
    # frozen pre-upgrade shadow list the Reminders app never shows.
    if args.reminders == "app":
        try:
            snapshot["reminders_due"] = _app_reminders_due(today, horizon)
            snapshot["reminders_source"] = "app"
            snapshot["reminders_lists_seen"] = _LAST_LIST_COUNT[0] if _LAST_LIST_COUNT else None
            snapshot["reminders_ok"] = True
        except L.SkillError as exc:
            snapshot["reminders_due"] = []
            snapshot["reminders_source"] = "app"
            snapshot["reminders_ok"] = False
            snapshot["reminders_error"] = str(exc)
    elif args.reminders == "caldav":
        try:
            due = reminders_mod._filter_window(C.todos(None), today, "today")
            snapshot["reminders_due"] = [
                {"title": i.get("title"), "due": i.get("due"), "list": i.get("list"),
                 "overdue": bool(i.get("overdue"))}
                for i in due[:50]
            ]
            snapshot["reminders_source"] = "caldav-legacy"
            snapshot["reminders_ok"] = True
        except L.SkillError as exc:
            snapshot["reminders_due"] = []
            snapshot["reminders_source"] = "caldav-legacy"
            snapshot["reminders_ok"] = False
            snapshot["reminders_error"] = str(exc)

    # Mail: unread count only (cheap IMAP STATUS), optional
    if args.mail and not (L.mail_username() and L.mail_password()):
        # Skip the mail line; never lose the calendar and reminders already read.
        snapshot["mail_ok"] = False
        snapshot["mail_error"] = "mail_credentials_missing"
    elif args.mail:
        username, password = L.require_mail_creds()
        import imaplib

        try:
            conn = imaplib.IMAP4_SSL(host=L.IMAP_HOST, port=L.IMAP_PORT, timeout=20.0)
            conn.login(username, password)
            status, data = conn.status("INBOX", "(UNSEEN)")
            conn.logout()
            unread = None
            if status == "OK" and data and isinstance(data[0], bytes):
                match = re.search(rb"UNSEEN (\d+)", data[0])
                unread = int(match.group(1)) if match else None
            snapshot["mail_unread"] = unread
            snapshot["mail_ok"] = True
        except Exception:
            snapshot["mail_ok"] = False
            snapshot["mail_error"] = "imap_error"

    L.emit(snapshot)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except L.SkillError as exc:
        L.fail(str(exc))
