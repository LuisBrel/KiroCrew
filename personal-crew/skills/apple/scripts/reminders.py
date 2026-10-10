#!/usr/bin/env python3
"""Reminders over CalDAV (iCloud) -- no macOS permission required.

Reads:  reminders.py lists
        reminders.py today                 (due today or overdue)
        reminders.py overdue
        reminders.py all [--list "Errands"]
        reminders.py list --name "Errands"
        reminders.py show --id <uid>       (incl. completed/cancelled)
Writes: reminders.py create --title "..." [--list "Errands"] [--due 2026-09-20]
            [--due-at "2026-09-20T17:00"] [--notes ...] --confirm
        reminders.py complete --id <uid> --confirm
        reminders.py complete --list "Errands" --title-match "..." --confirm
        reminders.py cancel --id <uid> --confirm    (STATUS:CANCELLED, reversible)
        reminders.py restore --id <uid> --confirm

Safety: no permanent delete anywhere. `cancel` is reversible; really removing a
reminder stays a human action in the Reminders app. Writes are one item at a
time and gated by --confirm.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_lib as L  # noqa: E402
import caldav_lib as C  # noqa: E402


def _due_key(item: dict) -> str:
    return (item.get("due") or "")[:10]


def _filter_window(items: list[dict], today: date, mode: str) -> list[dict]:
    today_str = today.strftime("%Y-%m-%d")
    tomorrow = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    selected: list[dict] = []
    for item in items:
        due = _due_key(item)
        if not due:
            continue  # undated reminders are not "today" work
        if due < today_str:
            item["overdue"] = True
            selected.append(item)
        elif mode == "today" and due < tomorrow:
            selected.append(item)
    return selected


def _flag_risks(items: list[dict]) -> list[dict]:
    for item in items:
        flags = L.risk_flags(f"{item.get('title', '')} {item.get('notes', '')}")
        if flags:
            item["risk_flags"] = flags
            item["notes"] = "[withheld]"
    return items


def cmd_lists(_args) -> "None":
    colls = C.reminder_lists()
    L.emit({"ok": True, "backend": "caldav", "count": len(colls),
            "lists": [c.name for c in colls]})


def cmd_read(args) -> "None":
    if args.mode == "all":
        items = C.todos(args.list)
    elif args.mode == "today":
        items = _filter_window(C.todos(None), date.today(), "today")
    elif args.mode == "overdue":
        items = _filter_window(C.todos(None), date.today(), "overdue")
    else:  # list --name
        items = C.todos(args.name)
    items = _flag_risks(items)[: L.MAX_REMINDER_RESULTS]
    L.emit({"ok": True, "backend": "caldav", "count": len(items), "reminders": items})


def cmd_show(args) -> "None":
    if not args.id:
        raise C.CalDAVError("reminder_id_required")
    item = C.find_item(args.id, "VTODO")
    comp = item["component"]
    L.emit({"ok": True, "backend": "caldav", "reminder": {
        "id": C.comp_text(comp, "UID"),
        "list": item["collection"].name,
        "title": C.comp_text(comp, "SUMMARY"),
        "status": (C.comp_text(comp, "STATUS") or "NEEDS-ACTION").upper(),
        "due": C.local_str(*C.parse_dt(*C.comp_prop(comp, "DUE"))
                           if C.comp_prop(comp, "DUE") else (None, True)),
        "notes": C.comp_text(comp, "DESCRIPTION"),
    }})


def cmd_create(args) -> "None":
    title = L.validate_title(args.title)
    if args.due and args.due_at:
        raise C.CalDAVError("use_either_due_or_due_at")
    due = None
    due_all_day = True
    if args.due:
        due, due_all_day = C.parse_due_arg(args.due)
    elif args.due_at:
        due, due_all_day = C.parse_due_arg(args.due_at)
    coll = C.resolve_calendar(args.list, C.reminder_lists(), "list", exact=True)
    result = C.create_reminder(coll, title=title, due=due, due_all_day=due_all_day,
                              notes=(args.notes or "")[:2000])
    # 2026-09-17: iCloud Reminders were upgraded (2023-04-19); the CalDAV home
    # only holds the frozen legacy shadow list, which the Reminders app NEVER
    # shows and which never notifies. Anything the user must see goes to the
    # app via reminders_app.py.
    L.emit({"ok": True, "backend": "caldav", "created": result,
            "warning": "legacy CalDAV shadow list: the Reminders app does not "
                       "show this and no notification will fire -- use "
                       "reminders_app.py add for reminders the user must see"})


def _resolve_target(args) -> dict:
    if args.id:
        return C.find_item(args.id, "VTODO")
    if not args.title_match:
        raise C.CalDAVError("need_id_or_title_match")
    wanted = args.title_match.strip().lower()
    # restore is for COMPLETED/CANCELLED items, which the open-only pool would hide
    pool = C.todos(args.list, include_completed=(getattr(args, "mode", "") == "restore"))
    exact = [i for i in pool if (i.get("title") or "").strip().lower() == wanted]
    partial = [i for i in pool if wanted in (i.get("title") or "").strip().lower()]
    matches = exact or partial
    if not matches:
        raise C.CalDAVError("reminder_not_found")
    if len(matches) > 1:
        raise C.CalDAVError(f"title_match_ambiguous:{len(matches)}")
    return C.find_item(matches[0]["uid"], "VTODO")


def cmd_complete(args) -> "None":
    item = _resolve_target(args)
    C.complete_item(item)
    L.emit({"ok": True, "backend": "caldav", "completed": C.comp_text(item["component"], "UID"),
            "title": C.comp_text(item["component"], "SUMMARY")})


def cmd_cancel(args) -> "None":
    item = _resolve_target(args)
    C.cancel_item(item)
    L.emit({"ok": True, "backend": "caldav", "cancelled": C.comp_text(item["component"], "UID"),
            "title": C.comp_text(item["component"], "SUMMARY"),
            "reversible": "run: reminders.py restore --id <uid> --confirm"})


def cmd_restore(args) -> "None":
    item = _resolve_target(args)
    C.restore_item(item, "VTODO")
    L.emit({"ok": True, "backend": "caldav", "restored": C.comp_text(item["component"], "UID"),
            "title": C.comp_text(item["component"], "SUMMARY")})


def main(argv: list[str]) -> "None":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("lists")
    sub.add_parser("today")
    sub.add_parser("overdue")
    p_all = sub.add_parser("all")
    p_all.add_argument("--list", default=None)
    p_list = sub.add_parser("list")
    p_list.add_argument("--name", required=True)
    p_show = sub.add_parser("show")
    p_show.add_argument("--id", required=True)
    p_create = sub.add_parser("create")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--list", default=None)
    p_create.add_argument("--due", default=None)
    p_create.add_argument("--due-at", dest="due_at", default=None)
    p_create.add_argument("--notes", default=None)
    p_create.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    for name, help_text in (("complete", "mark a reminder done"),
                            ("cancel", "mark CANCELLED (reversible)"),
                            ("restore", "undo complete/cancel")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--id", default=None)
        p.add_argument("--list", default=None)
        p.add_argument("--title-match", dest="title_match", default=None)
        p.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    args = parser.parse_args(argv)
    if args.mode == "create":
        L.require_confirm(argv, "reminders create")
        cmd_create(args)
    elif args.mode in ("complete", "cancel", "restore"):
        L.require_confirm(argv, f"reminders {args.mode}")
        {"complete": cmd_complete, "cancel": cmd_cancel, "restore": cmd_restore}[args.mode](args)
    elif args.mode == "lists":
        cmd_lists(args)
    elif args.mode == "show":
        cmd_show(args)
    else:
        cmd_read(args)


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
        L.fail(category, hint)
