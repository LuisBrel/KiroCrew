#!/usr/bin/env python3
"""iCloud Mail: set read/unread state, move or trash a single message.

Usage (all WRITE, require --confirm):
  mail_manage.py mark-read   --uid <uid> [--mailbox INBOX] --confirm
  mail_manage.py mark-unread --uid <uid> [--mailbox INBOX] --confirm
  mail_manage.py move        --uid <uid> --to <Mailbox> [--mailbox INBOX] --confirm
  mail_manage.py trash       --uid <uid> [--mailbox INBOX] --confirm

Safety: single-message operations only, no bulk, no EXPUNGE / permanent
destruction. Both move and trash use IMAP UID MOVE (RFC 6851) — the message is
RELOCATED, never destroyed. `trash` moves it to the account's Trash mailbox,
where iCloud keeps it recoverable until the server's own retention purge; this
skill never issues EXPUNGE, so nothing is permanently deleted here.
"""

from __future__ import annotations

import argparse
import imaplib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_lib as L  # noqa: E402


import re  # noqa: E402


def _quote(mailbox: str) -> str:
    """IMAP-quote a mailbox name so names with spaces (e.g. 'Deleted
    Messages') are accepted by UID MOVE."""
    return '"' + mailbox.replace("\\", "\\\\").replace('"', '\\"') + '"'


# iCloud's Trash is 'Deleted Messages'; other servers vary, so we prefer the
# RFC 6154 \Trash special-use flag and only fall back to the known name.
_TRASH_FALLBACKS = ("Deleted Messages", "Trash", "INBOX.Trash")


def _resolve_trash_mailbox(conn) -> str:
    """Find the Trash mailbox by \\Trash special-use flag, else a known name."""
    try:
        status, boxes = conn.list()
        if status == "OK" and boxes:
            for raw in boxes:
                line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
                if "\\Trash" in line:
                    # LIST reply: (flags) "delimiter" name -- the name may be quoted or an atom.
                    m = re.search(r'\)\s+(?:"(?:[^"\\]|\\.)"|NIL)\s+(.+)$', line)
                    name = m.group(1).strip() if m else line.split()[-1]
                    if len(name) >= 2 and name[0] == name[-1] == '"':
                        name = name[1:-1]
                    if name:
                        return name
    except Exception:
        pass
    return _TRASH_FALLBACKS[0]


def main(argv: list[str]) -> "None":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["mark-read", "mark-unread", "move", "trash"])
    parser.add_argument("--uid", required=True)
    parser.add_argument("--mailbox", default="INBOX")
    parser.add_argument("--to", default="", help="destination mailbox for move")
    parser.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    args = parser.parse_args(argv)

    # All modes here mutate server state → gate every one behind --confirm.
    L.require_confirm(argv, f"mail_manage {args.mode}")

    mailbox = args.mailbox.strip() or "INBOX"
    if not L.MAILBOX_RE.fullmatch(mailbox):
        L.fail("invalid_mailbox")
    uid = args.uid.strip()
    if not re.fullmatch(r"[0-9]{1,20}", uid):
        L.fail("invalid_uid")
    destination = ""
    if args.mode == "move":
        destination = args.to.strip()
        if not L.MAILBOX_RE.fullmatch(destination):
            L.fail("invalid_destination_mailbox")
        if destination.lower() == mailbox.lower():
            L.fail("move_target_same_mailbox")

    username, password = L.require_mail_creds()
    try:
        conn = imaplib.IMAP4_SSL(host=L.IMAP_HOST, port=L.IMAP_PORT, timeout=30.0)
        conn.login(username, password)

        if args.mode == "trash":
            # Resolve the Trash mailbox via the \Trash special-use flag
            # (RFC 6154), falling back to iCloud's well-known name. Trashing is
            # a MOVE to that mailbox — recoverable, NOT an EXPUNGE.
            destination = _resolve_trash_mailbox(conn)
            if destination.lower() == mailbox.lower():
                L.fail("already_in_trash")

        status, _ = conn.select(_quote(mailbox), readonly=False)
        if status != "OK":
            L.fail("imap_mailbox_not_found")
        # UID MOVE / UID STORE answer OK for a UID that does not exist (RFC 3501
        # 6.4.8), so check the message is there before reporting anything done.
        status, found = conn.uid("SEARCH", "UID", uid)
        if status != "OK" or not found or uid.encode() not in (found[0] or b"").split():
            L.fail("message_not_found", f"No message with UID {uid} in {mailbox}; nothing was changed. "
                   "UIDs are per mailbox: pass the --mailbox the search used.")
        if args.mode in ("move", "trash"):
            # RFC 6851 UID MOVE: atomic relocate. No destructive fallback.
            try:
                status, data = conn.uid("MOVE", uid, _quote(destination))
            except Exception:
                L.fail("imap_move_unsupported",
                       "Server rejected UID MOVE; no destructive fallback is attempted.")
            if status != "OK":
                L.fail("imap_move_failed")
            L.emit({"ok": True, "moved": uid, "from": mailbox, "to": destination,
                    "action": args.mode, "recoverable": True})
        else:
            if args.mode == "mark-read":
                status, _ = conn.uid("STORE", uid, "+FLAGS", "(\\Seen)")
            else:
                status, _ = conn.uid("STORE", uid, "-FLAGS", "(\\Seen)")
            if status != "OK":
                L.fail("imap_store_failed")
            L.emit({"ok": True, "uid": uid, "mailbox": mailbox, "state": args.mode[5:]})
        try:
            conn.logout()
        except Exception:
            pass
    except L.SkillError:
        raise
    except imaplib.IMAP4.error as exc:
        text = str(exc).lower()
        if "auth" in text or "login" in text or "credentials" in text:
            L.fail("imap_auth_error")
        L.fail("imap_error")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except L.SkillError as exc:
        L.fail(str(exc))
