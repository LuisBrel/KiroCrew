#!/usr/bin/env python3
"""Calendar over CalDAV (iCloud) -- no macOS permission required.

Reads:  calendars.py calendars [--refresh]
        calendars.py events [--from 2026-09-15] [--to 2026-09-20] [--calendar "Work"]
            (default range: today; dates accept YYYY-MM-DD or full ISO)
Writes: calendars.py create --title "..." --start ISO --end ISO
            [--calendar "Work"] [--allday] [--location ...] [--notes ...] --confirm
        calendars.py update --uid <uid> [--title ...] [--start ISO --end ISO]
            [--location ...] [--notes ...] --confirm
        calendars.py cancel --uid <uid> --confirm     (STATUS:CANCELLED, reversible)
        calendars.py restore --uid <uid> --confirm

Safety: there is NO permanent delete. `cancel` marks the event CANCELLED and
`restore` puts it back; removing it for good stays a human action in the
Calendar app. Writes are one event at a time and gated by --confirm.

This script is named calendars.py (not calendar.py) on purpose: a file called
calendar.py shadows the Python standard library module of the same name.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_lib as L  # noqa: E402
import caldav_lib as C  # noqa: E402

_MAX_TITLE = 300
_MAX_NOTES = 2000


def _parse_bound(value: str | None, default: date) -> datetime:
    if not value:
        return datetime.combine(default, datetime.min.time()).astimezone()
    text = value.strip()
    try:
        if "T" in text:
            parsed = datetime.fromisoformat(text)
            return parsed.astimezone() if parsed.tzinfo else parsed.astimezone()
        return datetime.combine(datetime.strptime(text, "%Y-%m-%d").date(),
                                datetime.min.time()).astimezone()
    except ValueError:
        raise C.CalDAVError("invalid_date") from None


def cmd_calendars(args) -> "None":
    colls = C.event_calendars()
    L.emit({"ok": True, "backend": "caldav", "count": len(colls),
            "calendars": [{"name": c.name, "components": c.comps} for c in colls]})


def cmd_events(args) -> "None":
    today = date.today()
    start = _parse_bound(args.from_date, today)
    end = _parse_bound(args.to_date, start.date() + timedelta(days=1))
    if args.to_date and "T" not in args.to_date:
        end += timedelta(days=1)  # a date-only --to includes that whole day
    if end <= start:
        raise C.CalDAVError("end_must_be_after_start")
    events = C.events(start, end, args.calendar)
    L.emit({"ok": True, "backend": "caldav",
            "range": f"{start.strftime('%Y-%m-%d')}..{end.strftime('%Y-%m-%d')}",
            "count": len(events),
            "events": [{k: v for k, v in ev.items() if k not in ("href", "etag")}
                       for ev in events]})


def cmd_create(args) -> "None":
    title = L.validate_title(args.title)
    start = _parse_bound(args.start, date.today())
    end = _parse_bound(args.end, start.date())
    if not args.allday and end <= start:
        raise C.CalDAVError("end_must_be_after_start")
    if args.allday and end <= start:
        end = start + timedelta(days=1)
    coll = C.resolve_calendar(args.calendar, C.event_calendars(), "calendar", exact=True)
    result = C.create_event(
        coll, title=title, start=start, end=end, all_day=args.allday,
        location=(args.location or "")[:300], notes=(args.notes or "")[:_MAX_NOTES],
    )
    L.emit({"ok": True, "backend": "caldav", "created": result})


def cmd_update(args) -> "None":
    if not args.uid or len(args.uid) > 500:
        raise C.CalDAVError("invalid_event_identifier")
    changes: dict[str, str | None] = {}
    if args.title is not None:
        changes["SUMMARY"] = f"SUMMARY:{C.escape_text(L.validate_title(args.title))}"
    if args.start is not None or args.end is not None:
        if not (args.start and args.end):
            raise C.CalDAVError("update_time_needs_both_start_and_end")
        start = _parse_bound(args.start, date.today())
        end = _parse_bound(args.end, start.date())
        if end <= start:
            raise C.CalDAVError("end_must_be_after_start")
        changes["DTSTART"] = f"DTSTART:{C.utc_stamp(start)}"
        changes["DTEND"] = f"DTEND:{C.utc_stamp(end)}"
    if args.location is not None:
        changes["LOCATION"] = f"LOCATION:{C.escape_text(args.location[:300])}"
    if args.notes is not None:
        changes["DESCRIPTION"] = f"DESCRIPTION:{C.escape_text(args.notes[:_MAX_NOTES])}"
    if not changes:
        raise C.CalDAVError("no_fields_to_update")
    item = C.find_item(args.uid, "VEVENT")
    C.update_item(item, changes)
    L.emit({"ok": True, "backend": "caldav", "updated": args.uid,
            "fields": sorted(changes)})


def cmd_cancel(args) -> "None":
    item = C.find_item(args.uid, "VEVENT")
    C.cancel_item(item)
    L.emit({"ok": True, "backend": "caldav", "cancelled": args.uid,
            "reversible": "run: calendars.py restore --uid <uid> --confirm"})


def cmd_restore(args) -> "None":
    item = C.find_item(args.uid, "VEVENT")
    C.restore_item(item, "VEVENT")
    L.emit({"ok": True, "backend": "caldav", "restored": args.uid})


def main(argv: list[str]) -> "None":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)
    p_cals = sub.add_parser("calendars")
    p_cals.add_argument("--refresh", action="store_true")
    p_events = sub.add_parser("events")
    p_events.add_argument("--from", dest="from_date", default=None)
    p_events.add_argument("--to", dest="to_date", default=None)
    p_events.add_argument("--calendar", default=None)
    p_create = sub.add_parser("create")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--start", required=True)
    p_create.add_argument("--end", required=True)
    p_create.add_argument("--calendar", default=None)
    p_create.add_argument("--allday", action="store_true")
    p_create.add_argument("--location", default=None)
    p_create.add_argument("--notes", default=None)
    p_update = sub.add_parser("update")
    p_update.add_argument("--uid", required=True)
    p_update.add_argument("--title", default=None)
    p_update.add_argument("--start", default=None)
    p_update.add_argument("--end", default=None)
    p_update.add_argument("--location", default=None)
    p_update.add_argument("--notes", default=None)
    p_cancel = sub.add_parser("cancel")
    p_cancel.add_argument("--uid", required=True)
    p_restore = sub.add_parser("restore")
    p_restore.add_argument("--uid", required=True)
    for _p in (p_create, p_update, p_cancel, p_restore):
        _p.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    args = parser.parse_args(argv)

    if args.mode == "create":
        L.require_confirm(argv, "calendars create")
        cmd_create(args)
    elif args.mode == "update":
        L.require_confirm(argv, "calendars update")
        cmd_update(args)
    elif args.mode == "cancel":
        L.require_confirm(argv, "calendars cancel")
        cmd_cancel(args)
    elif args.mode == "restore":
        L.require_confirm(argv, "calendars restore")
        cmd_restore(args)
    elif args.mode == "calendars":
        cmd_calendars(args)
    else:
        cmd_events(args)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except L.SkillError as exc:
        msg = str(exc)
        category, _, detail = msg.partition(":")
        hint = detail
        if category in ("calendar_auth_failed", "calendar_credentials_missing"):
            hint = ("iCloud CalDAV uses the same keychain values as mail: "
                    "STUDIO_CREDENTIALS / ICLOUD_IMAP_USER + ICLOUD_APP_PASSWORD")
        elif category == "calendar_name_required":
            hint = "several calendars exist -- pass --calendar \"<name>\" (see: calendars)"
        L.fail(category, hint)
