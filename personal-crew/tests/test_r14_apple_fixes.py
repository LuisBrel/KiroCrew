"""Round 14 apple fixes (scan of 2026-10-02): every write keeps what it does not touch.

Everything is stubbed: no network, no Keychain, no Shortcuts bridge, no IMAP/SMTP
server. The scripts are imported from their folder exactly as they import each other.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "apple" / "scripts"
NAMES = ("apple_lib", "caldav_lib", "calendars", "reminders", "reminders_app", "notes",
         "mail_send", "mail_manage", "mail_search", "day_snapshot")


def load():
    saved = {n: sys.modules.pop(n) for n in NAMES if n in sys.modules}
    sys.path.insert(0, str(SCRIPTS))
    try:
        mods = {n: importlib.import_module(n) for n in NAMES}
    finally:
        sys.path.remove(str(SCRIPTS))
        for n in NAMES:
            sys.modules.pop(n, None)
        sys.modules.update(saved)
    return mods


M = load()
L, C = M["apple_lib"], M["caldav_lib"]


def run_main(fn, argv):
    """Call a script's main(argv); return (exit code or None, parsed last JSON line of stdout)."""
    out = io.StringIO()
    code = None
    with contextlib.redirect_stdout(out):
        try:
            fn(argv)
        except SystemExit as exc:
            code = exc.code
    lines = [l for l in out.getvalue().splitlines() if l.strip()]
    return code, (json.loads(lines[-1]) if lines else None)


SERIES = "\r\n".join([
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Apple Inc.//iCloud//EN", "CALSCALE:GREGORIAN",
    "BEGIN:VTIMEZONE", "TZID:Europe/Madrid", "BEGIN:STANDARD", "DTSTART:19701025T030000",
    "TZOFFSETFROM:+0200", "TZOFFSETTO:+0100", "END:STANDARD", "END:VTIMEZONE",
    # the override comes FIRST: the old code took it for the item and dropped the master
    "BEGIN:VEVENT", "UID:SER-1", "RECURRENCE-ID;TZID=Europe/Madrid:20260914T100000",
    "DTSTART;TZID=Europe/Madrid:20260914T110000", "SUMMARY:Standup (moved)", "END:VEVENT",
    "BEGIN:VEVENT", "UID:SER-1", "DTSTART;TZID=Europe/Madrid:20260907T100000",
    "RRULE:FREQ=WEEKLY", "SUMMARY:Standup", "DESCRIPTION:weekly", "BEGIN:VALARM",
    "ACTION:DISPLAY", "TRIGGER:-PT15M", "DESCRIPTION:Alarm text", "END:VALARM", "END:VEVENT",
    "END:VCALENDAR", ""])


class CalDAVWriteTests(unittest.TestCase):
    def found(self, ics=SERIES, uid="SER-1"):
        coll = C.Collection("https://caldav.example/dav/cal/", "Work", ["VEVENT"])
        item = {"href": "https://caldav.example/dav/cal/SER-1.ics", "etag": "e1", "ics": ics}
        with mock.patch.object(C, "event_calendars", return_value=[coll]), \
                mock.patch.object(C, "_query", return_value=[dict(item)]):
            return C.find_item(uid, "VEVENT")

    def put_of(self, fn, *args):
        with mock.patch.object(C, "_put") as put:
            fn(*args)
        return put.call_args.args[1]

    def test_cancel_keeps_the_timezone_the_override_and_the_calendar_header(self) -> None:
        item = self.found()
        self.assertFalse(C.comp_prop(item["component"], "RECURRENCE-ID"), "the master must be picked")
        ics = self.put_of(C.cancel_item, item)
        self.assertIn("BEGIN:VTIMEZONE", ics)
        self.assertIn("CALSCALE:GREGORIAN", ics)
        events = [b.split("END:VEVENT", 1)[0] for b in ics.split("BEGIN:VEVENT")[1:]]
        self.assertEqual(len(events), 2)
        master = next(e for e in events if "RRULE:FREQ=WEEKLY" in e)
        override = next(e for e in events if "RECURRENCE-ID" in e)
        self.assertIn("STATUS:CANCELLED", master)
        self.assertNotIn("STATUS:CANCELLED", override)
        self.assertNotIn("\r\r\n", ics)
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(ics.endswith("END:VCALENDAR\r\n"))

    def test_a_notes_edit_leaves_the_alarm_alone(self) -> None:
        item = self.found()
        ics = self.put_of(C.update_item, item, {"DESCRIPTION": "DESCRIPTION:new notes"})
        alarm = ics.split("BEGIN:VALARM", 1)[1].split("END:VALARM", 1)[0]
        self.assertIn("DESCRIPTION:Alarm text", alarm)
        self.assertNotIn("new notes", alarm)
        self.assertIn("DESCRIPTION:new notes", ics)

    def test_a_new_property_goes_before_the_first_child_not_into_it(self) -> None:
        comp = {"lines": ["BEGIN:VTODO", "UID:T1", "SUMMARY:x", "BEGIN:VALARM", "ACTION:DISPLAY",
                          "DESCRIPTION:Reminder", "END:VALARM", "END:VTODO"]}
        C._set_prop(comp, "DESCRIPTION", "DESCRIPTION:notes")
        self.assertEqual(comp["lines"][3], "DESCRIPTION:notes")
        self.assertEqual(comp["lines"][4:8], ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Reminder", "END:VALARM"])

    def test_an_oversized_response_is_refused_not_truncated(self) -> None:
        class Resp(io.BytesIO):
            status = 207
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        big = Resp(b"x" * (C.MAX_ICS_BYTES + 10))
        with mock.patch.object(C, "_auth_header", return_value="Basic x"), \
                mock.patch.object(C.urllib.request, "urlopen", return_value=big):
            with self.assertRaisesRegex(C.CalDAVError, "caldav_response_too_large"):
                C.request("REPORT", "https://caldav.example/x")

    def test_writes_resolve_a_calendar_by_its_exact_name_only(self) -> None:
        colls = [C.Collection("https://c/h/", "Homework", ["VEVENT"])]
        self.assertEqual(C.resolve_calendar("Work", colls, "calendar").name, "Homework")  # reads: as before
        with self.assertRaisesRegex(C.CalDAVError, "calendar_not_found"):
            C.resolve_calendar("Work", colls, "calendar", exact=True)
        self.assertEqual(C.resolve_calendar("homework", colls, "calendar", exact=True).name, "Homework")


class BridgeWriteTests(unittest.TestCase):
    """A timed-out bridge run may still have acted, so no write is ever retried."""

    def ns(self, **kw):
        base = dict(confirm=True, title="Pay rent", list_name="Daily", notes=None, due=None, due_at=None,
                    title_match="Pay rent")
        base.update(kw)
        return argparse.Namespace(**base)

    def test_reminders_app_writes_never_retry(self) -> None:
        ra = M["reminders_app"]
        cases = {"add": (ra.cmd_add, "OK: added to Daily"),
                 "complete": (ra.cmd_complete, "OK: completed Pay rent in Daily"),
                 "due": (ra.cmd_due, "OK: due-set remind-set -> Pay rent")}
        for name, (fn, reply) in cases.items():
            with self.subTest(cmd=name):
                kw = {"due": "2099-01-01"} if name == "due" else {}
                with mock.patch.object(ra, "run_bridge", return_value=reply) as bridge, \
                        mock.patch.object(ra, "_target_delta", return_value=60), \
                        contextlib.redirect_stdout(io.StringIO()):
                    fn(self.ns(**kw))
                self.assertEqual(bridge.call_args.kwargs.get("retries"), 0)

    def test_a_write_that_matched_nothing_fails(self) -> None:
        ra = M["reminders_app"]
        for name, fn in (("complete", ra.cmd_complete), ("due", ra.cmd_due)):
            with self.subTest(cmd=name):
                kw = {"due": "2099-01-01"} if name == "due" else {}
                with mock.patch.object(ra, "run_bridge", return_value=""), \
                        mock.patch.object(ra, "_target_delta", return_value=60), \
                        self.assertRaisesRegex(ra.BridgeError, "reminder_not_found"):
                    fn(self.ns(**kw))

    def test_new_reminder_verbs_never_retry(self) -> None:
        """Every 2026-11-14 verb is a single-shot write: retries=0, always."""
        ra = M["reminders_app"]

        def ns2(**kw):
            base = dict(confirm=True, title="Pay rent", notes=None, list_name="Daily",
                        due=None, due_at=None, title_match="Pay rent", all=False,
                        limit=10, priority=None, flag=False, set_flag=False,
                        clear_flag=False, completed=False, from_list="A",
                        to_list="B", position="top", color=None, force=False,
                        name="Groceries", query=None)
            base.update(kw)
            return argparse.Namespace(**base)

        cases = (
            (ra.cmd_update, "OK: updated Pay rent"),
            (ra.cmd_reopen, "OK: reopened Pay rent"),
            (ra.cmd_delete, "OK: deleted Pay rent"),
            (ra.cmd_move, "OK: moved Pay rent to B"),
            (ra.cmd_order, "OK: moved Pay rent to top of Daily"),
            (ra.cmd_create_list, "OK: created Groceries (x-apple-reminder://list/1)"),
            (ra.cmd_update_list, "OK: Groceries"),
            (ra.cmd_delete_list, "OK: deleted list with 0 items"),
        )
        for fn, reply in cases:
            with self.subTest(cmd=fn.__name__):
                with mock.patch.object(ra, "run_bridge", return_value=reply) as bridge, \
                        contextlib.redirect_stdout(io.StringIO()):
                    fn(ns2())
                self.assertEqual(bridge.call_args.kwargs.get("retries"), 0)

    def test_delete_list_refuses_a_non_empty_list_without_force(self) -> None:
        ra = M["reminders_app"]
        ns = argparse.Namespace(list_name="X", confirm=True, force=False)
        with mock.patch.object(ra, "run_bridge",
                               return_value="ERROR: list_not_empty: 5 items; pass --force"), \
                contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(ra.BridgeError, "list_not_empty"):
            ra.cmd_delete_list(ns)

    def test_bulk_delete_refuses_rather_than_truncating(self) -> None:
        ra = M["reminders_app"]
        ns = argparse.Namespace(title_match="Pay", list_name="Daily", confirm=True,
                                all=True, limit=25, completed=False)
        with mock.patch.object(ra, "run_bridge",
                               return_value="ERROR: too_many_matches: 30 > 25"), \
                contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(ra.BridgeError, "too_many_matches"):
            ra.cmd_delete(ns)

    def test_a_stalled_write_is_not_reported_as_nothing_changed(self) -> None:
        """A write that returns no output must say the outcome is UNKNOWN."""
        ra = M["reminders_app"]

        class ExitedProc:
            def poll(self):
                return 0

            def wait(self, timeout=None):
                return 0

            def kill(self):
                return None

        with tempfile.TemporaryDirectory() as tmp:
            env = {"KIRO_APPLESCRIPT_BRIDGE_SCRIPT": str(Path(tmp) / "bridge.applescript"),
                   "KIRO_APPLESCRIPT_BRIDGE_SHORTCUT": "No Such Shortcut"}
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(ra, "_compile_check"), \
                    mock.patch.object(ra.subprocess, "Popen", return_value=ExitedProc()):
                with self.assertRaisesRegex(ra.BridgeError, "write_outcome_unknown"):
                    ra.run_bridge('return "x"', budget_secs=1.0, retries=0, write=True)
                # The same stall on a READ must stay an ordinary bridge_failed.
                with self.assertRaisesRegex(ra.BridgeError, "bridge_failed"):
                    ra.run_bridge('return "x"', budget_secs=1.0, retries=1)

    def test_a_missing_osacompile_says_nothing_was_sent(self) -> None:
        """The pre-flight compiler is also a launch: categorize it, do not traceback."""
        ra = M["reminders_app"]
        with mock.patch.object(ra.subprocess, "run", side_effect=OSError("no osacompile")):
            with self.assertRaisesRegex(ra.BridgeError, "osacompile_missing"):
                ra.run_bridge('return "x"', budget_secs=1.0, retries=0, write=True)

    def test_a_read_that_runs_out_of_retries_is_a_timeout_not_a_write(self) -> None:
        """Regression (found live 2026-11-14): `find` reported
        write_outcome_unknown. Retry count is not write intent."""
        ra = M["reminders_app"]

        class ExitedProc:
            def poll(self):
                return 0

            def wait(self, timeout=None):
                return 0

            def kill(self):
                return None

        with tempfile.TemporaryDirectory() as tmp:
            env = {"KIRO_APPLESCRIPT_BRIDGE_SCRIPT": str(Path(tmp) / "bridge.applescript"),
                   "KIRO_APPLESCRIPT_BRIDGE_SHORTCUT": "No Such Shortcut"}
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(ra, "_compile_check"), \
                    mock.patch.object(ra.time, "sleep"), \
                    mock.patch.object(ra.subprocess, "Popen", return_value=ExitedProc()):
                with self.assertRaisesRegex(ra.BridgeError, "^bridge_failed") as caught:
                    ra.run_bridge('return "x"', budget_secs=1.0, retries=1)
                self.assertNotIn("write_outcome_unknown", str(caught.exception))

    def test_a_bridge_that_never_launched_says_nothing_was_sent(self) -> None:
        ra = M["reminders_app"]
        with tempfile.TemporaryDirectory() as tmp:
            env = {"KIRO_APPLESCRIPT_BRIDGE_SCRIPT": str(Path(tmp) / "bridge.applescript"),
                   "KIRO_APPLESCRIPT_BRIDGE_SHORTCUT": "No Such Shortcut"}
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(ra, "_compile_check"), \
                    mock.patch.object(ra.subprocess, "Popen", side_effect=OSError("no shortcuts")):
                with self.assertRaisesRegex(ra.BridgeError, "shortcut_launch_failed"):
                    ra.run_bridge('return "x"', budget_secs=1.0, retries=0, write=True)

    def test_notes_writes_never_retry_and_delete_skips_recently_deleted(self) -> None:
        notes = M["notes"]
        with mock.patch.object(notes.L, "run_bridge", return_value="OK:deleted") as bridge, \
                contextlib.redirect_stdout(io.StringIO()):
            notes.cmd_delete(argparse.Namespace(id="x-coredata://ABC/ICNote/p1"))
        self.assertEqual(bridge.call_args.kwargs.get("retries"), 0)
        self.assertIn('is not "Recently Deleted"', bridge.call_args.args[0])
        with mock.patch.object(notes.L, "run_bridge", return_value="OK:x-coredata://n") as bridge, \
                contextlib.redirect_stdout(io.StringIO()):
            notes.cmd_create(argparse.Namespace(folder="Inbox", title="t", body="b"))
        self.assertEqual(bridge.call_args.kwargs.get("retries"), 0)


class SMTPStub:
    refused: dict = {}
    sent: list = []

    def __init__(self, *a, **k):
        type(self).sent = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        pass

    def login(self, *a):
        pass

    def send_message(self, msg):
        type(self).sent.append(msg)
        return dict(type(self).refused)


class MailTests(unittest.TestCase):
    def send(self, *extra, refused=None):
        ms = M["mail_send"]
        SMTPStub.refused = refused or {}
        SMTPStub.sent = []
        with mock.patch.object(ms.L, "require_mail_creds", return_value=("me@icloud.com", "pw")), \
                mock.patch.object(ms.smtplib, "SMTP", SMTPStub):
            return run_main(ms.main, ["--to", "a@x.com,b@y.com", "--subject", "s", *extra, "--confirm"])

    def test_a_partly_refused_send_is_not_reported_as_sent(self) -> None:
        code, payload = self.send("--body", "hello", refused={"b@y.com": (550, b"no")})
        self.assertEqual(code, 1)
        self.assertEqual(payload["error"], "smtp_partial_refusal")
        self.assertIn("b@y.com", payload["hint"])

    def test_a_long_body_is_refused_not_cut(self) -> None:
        code, payload = self.send("--body", "x" * (M["apple_lib"].MAX_BODY_CHARS + 1))
        self.assertEqual((code, payload["error"]), (1, "body_too_long"))
        self.assertEqual(SMTPStub.sent, [])

    def test_a_clean_send_still_reports_sent(self) -> None:
        code, payload = self.send("--body", "hello")
        self.assertIsNone(code)
        self.assertTrue(payload["sent"])

    def imap(self, present: bool):
        calls = []

        class Conn:
            def __init__(self, *a, **k):
                pass

            def login(self, *a):
                pass

            def list(self):
                return "OK", [b'(\\HasNoChildren \\Trash) "/" "Deleted Messages"']

            def select(self, *a, **k):
                return "OK", [b"1"]

            def uid(self, cmd, *args):
                calls.append((cmd.upper(),) + args)
                if cmd.upper() == "SEARCH":
                    return "OK", [b"42" if present else b""]
                return "OK", [b""]

            def logout(self):
                pass

        return Conn, calls

    def test_trash_of_a_missing_uid_fails_and_moves_nothing(self) -> None:
        mm = M["mail_manage"]
        for present in (False, True):
            with self.subTest(present=present):
                conn, calls = self.imap(present)
                with mock.patch.object(mm.L, "require_mail_creds", return_value=("u", "p")), \
                        mock.patch.object(mm.imaplib, "IMAP4_SSL", conn):
                    code, payload = run_main(mm.main, ["trash", "--uid", "42", "--confirm"])
                moved = [c for c in calls if c[0] == "MOVE"]
                if present:
                    self.assertIsNone(code)
                    self.assertEqual(moved, [("MOVE", "42", '"Deleted Messages"')])
                else:
                    self.assertEqual((code, payload["error"]), (1, "message_not_found"))
                    self.assertEqual(moved, [])

    def test_the_trash_mailbox_name_is_read_quoted_or_not(self) -> None:
        mm = M["mail_manage"]
        for line, want in ((b'(\\HasNoChildren \\Trash) "/" Trash', "Trash"),
                           (b'(\\HasNoChildren \\Trash) "/" "Deleted Messages"', "Deleted Messages")):
            with self.subTest(line=line):
                conn = mock.Mock()
                conn.list.return_value = ("OK", [line])
                self.assertEqual(mm._resolve_trash_mailbox(conn), want)

    def test_a_non_ascii_search_fails_cleanly_before_any_login(self) -> None:
        ms = M["mail_search"]
        with mock.patch.object(ms.L, "require_mail_creds") as creds:
            code, payload = run_main(ms.main, ["--sender", "Müller"])
        self.assertEqual((code, payload["error"]), (1, "non_ascii_search_unsupported"))
        creds.assert_not_called()


class ReadTests(unittest.TestCase):
    def test_day_snapshot_without_mail_credentials_keeps_the_rest(self) -> None:
        ds = M["day_snapshot"]
        with mock.patch.object(ds.C, "events", return_value=[]), \
                mock.patch.object(ds.L, "mail_username", return_value=""), \
                mock.patch.object(ds.L, "mail_password", return_value=""):
            code, payload = run_main(ds.main, ["--mail", "--reminders", "off"])
        self.assertIsNone(code)
        self.assertTrue(payload["calendar_ok"])
        self.assertEqual((payload["mail_ok"], payload["mail_error"]), (False, "mail_credentials_missing"))

    def test_events_to_date_includes_that_day(self) -> None:
        cal = M["calendars"]
        with mock.patch.object(cal.C, "events", return_value=[]) as events:
            run_main(cal.cmd_events, argparse.Namespace(from_date="2026-09-15", to_date="2026-09-20", calendar=None))
            start, end, _ = events.call_args.args
            self.assertEqual((end - start).days, 6)
            code, _payload = run_main(cal.cmd_events, argparse.Namespace(
                from_date="2026-09-20", to_date="2026-09-20", calendar=None))
            self.assertIsNone(code)

    def test_restore_by_title_looks_at_completed_items(self) -> None:
        rem = M["reminders"]
        done = {"uid": "U1", "title": "Pay rent", "status": "COMPLETED"}
        with mock.patch.object(rem.C, "todos", return_value=[done]) as todos, \
                mock.patch.object(rem.C, "find_item", return_value={"component": {}}):
            rem._resolve_target(argparse.Namespace(id=None, title_match="Pay rent", list=None, mode="restore"))
        self.assertTrue(todos.call_args.kwargs.get("include_completed"))


if __name__ == "__main__":
    unittest.main()
