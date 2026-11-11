"""mail_manage bulk + restore: partial results, new UID reporting, read-only trash name.

Stubbed IMAP only: no network, no Keychain.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "apple" / "scripts"
NAMES = ("apple_lib", "mail_manage")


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
mm = M["mail_manage"]


def run_main(argv):
    out = io.StringIO()
    code = None
    with contextlib.redirect_stdout(out):
        try:
            mm.main(argv)
        except SystemExit as exc:
            code = exc.code
    lines = [l for l in out.getvalue().splitlines() if l.strip()]
    return code, (json.loads(lines[-1]) if lines else None)


def make_conn(present, move_ok=True, new_uid="26391"):
    calls = {"select": [], "move": []}

    class Conn:
        def __init__(self, *a, **k):
            pass

        def login(self, *a):
            pass

        def list(self):
            return "OK", [b'(\\HasNoChildren \\Trash) "/" "Deleted Messages"',
                          b'(\\HasNoChildren) "/" "INBOX"']

        def select(self, name, readonly=False):
            calls["select"].append((name, readonly))
            return "OK", [b"1"]

        def uid(self, cmd, *args):
            upper = cmd.upper()
            if upper == "SEARCH":
                if args and args[0] == "UID":
                    return "OK", [b" ".join(present)]
                if args and args[0] == "TEXT":
                    return "OK", [new_uid.encode()]
                return "OK", [b""]
            if upper == "FETCH":
                return "OK", [(b"1 (BODY[HEADER.FIELDS (MESSAGE-ID)] {30}", b"Message-ID: <abc@x>\r\n\r\n"), b")"]
            if upper == "MOVE":
                calls["move"].append(args)
                return ("OK" if move_ok else "NO"), [None]
            return "OK", [b""]

        def logout(self):
            pass

    return Conn, calls


class BulkTests(unittest.TestCase):
    def test_one_missing_uid_does_not_hide_the_others(self) -> None:
        conn, _ = make_conn({b"11", b"13"})
        with mock.patch.object(mm.L, "require_mail_creds", return_value=("u", "p")), \
                mock.patch.object(mm.imaplib, "IMAP4_SSL", conn):
            code, payload = run_main(["trash", "--uids", "11,12,13", "--confirm"])
        self.assertEqual(code, 1)
        self.assertEqual(payload["count"], 3)
        self.assertEqual(payload["ok_count"], 2)
        self.assertEqual(payload["failed_count"], 1)
        missing = [r for r in payload["results"] if not r["ok"]]
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0]["error"], "message_not_found")

    def test_a_move_reports_the_destination_uid(self) -> None:
        conn, _ = make_conn({b"42"})
        with mock.patch.object(mm.L, "require_mail_creds", return_value=("u", "p")), \
                mock.patch.object(mm.imaplib, "IMAP4_SSL", conn):
            code, payload = run_main(["trash", "--uid", "42", "--confirm"])
        self.assertIsNone(code)
        self.assertEqual(payload["moved"], "42")
        self.assertEqual(payload["new_uid"], "26391")

    def test_restore_reads_from_the_resolved_trash_mailbox(self) -> None:
        conn, calls = make_conn({b"77"})
        with mock.patch.object(mm.L, "require_mail_creds", return_value=("u", "p")), \
                mock.patch.object(mm.imaplib, "IMAP4_SSL", conn):
            code, payload = run_main(["restore", "--uid", "77", "--confirm"])
        self.assertIsNone(code)
        self.assertEqual(payload["from"], "Deleted Messages")
        self.assertEqual(payload["to"], "INBOX")
        self.assertEqual(calls["select"][0], ('"Deleted Messages"', False))
        self.assertEqual(calls["move"][0], ("77", '"INBOX"'))

    def test_over_the_bulk_cap_writes_nothing(self) -> None:
        ids = ",".join(str(5000 + n) for n in range(mm.MAX_BULK + 1))
        with mock.patch.object(mm.L, "require_mail_creds") as creds:
            code, payload = run_main(["trash", "--uids", ids, "--confirm"])
        self.assertEqual((code, payload["error"]), (1, "too_many_uids"))
        creds.assert_not_called()

    def test_without_confirm_nothing_happens(self) -> None:
        with mock.patch.object(mm.L, "require_mail_creds") as creds:
            code, payload = run_main(["trash", "--uids", "11,12"])
        self.assertEqual((code, payload["error"]), (1, "confirm_required"))
        creds.assert_not_called()

    def test_trash_name_is_read_only(self) -> None:
        conn, calls = make_conn(set())
        with mock.patch.object(mm.L, "require_mail_creds", return_value=("u", "p")), \
                mock.patch.object(mm.imaplib, "IMAP4_SSL", conn):
            code, payload = run_main(["trash-name"])
        self.assertIsNone(code)
        self.assertEqual(payload["trash"], "Deleted Messages")
        self.assertEqual(calls["move"], [])


if __name__ == "__main__":
    unittest.main()
