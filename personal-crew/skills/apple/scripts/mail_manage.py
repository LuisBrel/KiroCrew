#!/usr/bin/env python3
"""iCloud Mail: set read/unread state, move, trash or restore messages.

Usage (all WRITE, require --confirm):
  mail_manage.py mark-read   --uid <uid>|--uids <a,b,c> [--mailbox INBOX] --confirm
  mail_manage.py mark-unread --uid <uid>|--uids <a,b,c> [--mailbox INBOX] --confirm
  mail_manage.py move        --uid <uid>|--uids <a,b,c> --to <Mailbox> [--mailbox INBOX] --confirm
  mail_manage.py trash       --uid <uid>|--uids <a,b,c> [--mailbox INBOX] --confirm
  mail_manage.py restore     --uid <uid>|--uids <a,b,c> [--mailbox <Trash>] [--to INBOX] --confirm

`trash` and `restore` are the two directions of the same recoverable move: trash
relocates a message into the account's Trash mailbox, restore brings it back to
INBOX (or --to). `move` relocates between any two mailboxes. Both use IMAP UID
MOVE (RFC 6851) and never issue EXPUNGE, so nothing is permanently destroyed
here; there is no "delete forever" and no empty-trash.

Bulk: up to 25 UIDs per call. One bad UID does not abort the others: the JSON
carries a per-message result and the exit code is 1 when any item failed.
"""

from __future__ import annotations

import argparse
import imaplib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_lib as L  # noqa: E402

MAX_BULK = 25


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


def _message_id(conn, uid: str) -> str:
    """The Message-ID header, used to find the message at its new UID after a move."""
    try:
        status, data = conn.uid("fetch", uid, "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])")
        for item in data or []:
            if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], bytes):
                m = re.search(rb"<[^<>\s]+>", item[1])
                if m:
                    return m.group(0).decode("ascii", "replace")
    except Exception:
        pass
    return ""


def _uid_in(conn, mailbox: str, message_id: str) -> str:
    """UID of a moved message in its destination, or "" when it cannot be proven."""
    if not message_id:
        return ""
    try:
        status, _ = conn.select(_quote(mailbox), readonly=True)
        if status != "OK":
            return ""
        status, data = conn.uid("SEARCH", "TEXT", _quote(message_id))
        if status != "OK" or not data or not isinstance(data[0], bytes):
            return ""
        found = data[0].split()
        return found[-1].decode("ascii", "ignore") if found else ""
    except Exception:
        return ""
    finally:
        try:
            conn.select("INBOX", readonly=True)
        except Exception:
            pass


class _ItemError(RuntimeError):
    """One message failed; the batch keeps going and reports this category."""

    def __init__(self, category: str, hint: str = "") -> None:
        super().__init__(category)
        self.category = category
        self.hint = hint


def _uids(args) -> list[str]:
    raw = args.uids if args.uids is not None else args.uid
    parts = [p for p in str(raw).replace(",", " ").split() if p]
    out: list[str] = []
    for part in parts:
        if not re.fullmatch(r"[0-9]{1,20}", part):
            L.fail("invalid_uid")
        if part not in out:
            out.append(part)
    if not out:
        L.fail("invalid_uid")
    if len(out) > MAX_BULK:
        L.fail("too_many_uids", f"Send at most {MAX_BULK} UIDs per call; split the list and retry.")
    return out


def _present(conn, uid: str, mailbox: str) -> None:
    status, found = conn.uid("SEARCH", "UID", uid)
    if status != "OK" or not found or uid.encode() not in (found[0] or b"").split():
        raise _ItemError(
            "message_not_found",
            f"No message with UID {uid} in {mailbox}; nothing was changed. "
            "UIDs are per mailbox: pass the --mailbox the search used.",
        )


def _act(conn, mode: str, uid: str, source: str, destination: str, single: bool = False) -> dict:
    if mode in ("move", "trash", "restore"):
        _present(conn, uid, source)
        message_id = _message_id(conn, uid) if single else ""
        # RFC 6851 UID MOVE: atomic relocate. No destructive fallback.
        try:
            status, _data = conn.uid("MOVE", uid, _quote(destination))
        except Exception:
            raise _ItemError(
                "imap_move_unsupported",
                "Server rejected UID MOVE; no destructive fallback is attempted.",
            ) from None
        if status != "OK":
            raise _ItemError("imap_move_failed")
        out = {"uid": uid, "ok": True, "moved": uid, "from": source, "to": destination,
               "action": mode, "recoverable": True}
        # A MOVE assigns a new UID in the destination. Report it so a later
        # restore does not use a UID that no longer exists in that mailbox.
        new_uid = _uid_in(conn, destination, message_id) if single else ""
        if new_uid:
            out["new_uid"] = new_uid
        return out
    _present(conn, uid, source)
    if mode == "flag":
        status, _data = conn.uid("STORE", uid, "+FLAGS", "(\\Flagged)")
        if status != "OK":
            raise _ItemError("imap_flag_failed")
        return {"uid": uid, "ok": True, "flagged": uid, "from": source}
    flag = "+FLAGS" if mode == "mark-read" else "-FLAGS"
    status, _data = conn.uid("STORE", uid, flag, "(\\Seen)")
    if status != "OK":
        raise _ItemError("imap_store_failed")
    return {"uid": uid, "ok": True, "mailbox": source, "state": mode[5:]}


def main(argv: list[str]) -> "None":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["mark-read", "mark-unread", "move", "trash", "restore", "trash-name", "flag"])
    choose = parser.add_mutually_exclusive_group(required=False)
    choose.add_argument("--uid")
    choose.add_argument("--uids", help="comma or space separated UIDs (max %d)" % MAX_BULK)
    parser.add_argument("--mailbox", default="", help="source mailbox; default INBOX (restore: the Trash mailbox)")
    parser.add_argument("--to", default="", help="destination for move; default INBOX for restore")
    parser.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    args = parser.parse_args(argv)

    if args.mode == "trash-name":
        # Read-only: names the account's Trash mailbox so a caller can search it.
        username, password = L.require_mail_creds()
        conn = imaplib.IMAP4_SSL(host=L.IMAP_HOST, port=L.IMAP_PORT, timeout=30.0)
        conn.login(username, password)
        try:
            L.emit({"ok": True, "trash": _resolve_trash_mailbox(conn)})
        finally:
            try:
                conn.logout()
            except Exception:
                pass
        return

    # All modes below mutate server state → gate every one behind --confirm.
    L.require_confirm(argv, f"mail_manage {args.mode}")
    if args.uid is None and args.uids is None:
        L.fail("invalid_uid", "Pass --uid or --uids.")

    uids = _uids(args)
    single = len(uids) == 1
    source = (args.mailbox or "").strip()
    if source and not L.MAILBOX_RE.fullmatch(source):
        L.fail("invalid_mailbox")
    target = (args.to or "").strip()
    if args.mode == "move":
        if not target:
            L.fail("invalid_destination_mailbox")
    if target and not L.MAILBOX_RE.fullmatch(target):
        L.fail("invalid_destination_mailbox")
    if source and target and source.lower() == target.lower():
        L.fail("move_target_same_mailbox")

    username, password = L.require_mail_creds()
    try:
        conn = imaplib.IMAP4_SSL(host=L.IMAP_HOST, port=L.IMAP_PORT, timeout=30.0)
        conn.login(username, password)

        if args.mode == "trash":
            destination = _resolve_trash_mailbox(conn)
        elif args.mode == "restore":
            destination = target or "INBOX"
        elif args.mode == "move":
            destination = target
        else:
            destination = ""

        if args.mode == "restore":
            source = source or _resolve_trash_mailbox(conn)
        else:
            source = source or "INBOX"

        if destination and destination.lower() == source.lower():
            L.fail("already_in_trash" if args.mode == "trash" else "move_target_same_mailbox")

        status, _ = conn.select(_quote(source), readonly=False)
        if status != "OK":
            L.fail("imap_mailbox_not_found")

        results = []
        for uid in uids:
            try:
                results.append(_act(conn, args.mode, uid, source, destination, single=single))
            except _ItemError as exc:
                if single:
                    L.fail(exc.category, exc.hint)
                payload = {"uid": uid, "ok": False, "error": exc.category}
                if exc.hint:
                    payload["hint"] = exc.hint
                results.append(payload)

        if single and results and results[0].get("ok"):
            L.emit(results[0])
        else:
            ok_count = sum(1 for r in results if r.get("ok"))
            L.emit({
                "ok": ok_count == len(results),
                "action": args.mode,
                "from": source,
                "to": destination or None,
                "count": len(results),
                "ok_count": ok_count,
                "failed_count": len(results) - ok_count,
                "results": results,
            })
            if ok_count != len(results):
                sys.exit(1)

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
