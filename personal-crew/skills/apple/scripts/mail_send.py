#!/usr/bin/env python3
"""iCloud Mail: send an email via iCloud SMTP (WRITE — requires --confirm).

Usage:
  mail_send.py --to a@x.com[,b@y.com] --subject "..." --body "..." --confirm
  mail_send.py --to a@x.com --subject "..." --body-file /path/to/body.txt --confirm

Safety: max 10 recipients, no attachments, no HTML (plain text only),
From is always the configured ICLOUD_IMAP_USER. Never logs credentials.
Delivery is not receipt-tracked (the MCP ledger died with the MCP layer).
"""

from __future__ import annotations

import argparse
import re
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_lib as L  # noqa: E402

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def main(argv: list[str]) -> "None":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--to", required=True, help="comma-separated recipients (max 10)")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--body", default="")
    parser.add_argument("--body-file", default=None)
    parser.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    args = parser.parse_args(argv)
    L.require_confirm(argv, "mail_send")

    recipients = [r.strip() for r in args.to.split(",") if r.strip()]
    if not recipients or len(recipients) > L.MAX_RECIPIENTS:
        L.fail("invalid_recipients", f"1..{L.MAX_RECIPIENTS} recipients allowed.")
    for recipient in recipients:
        if not _EMAIL_RE.fullmatch(recipient):
            L.fail("invalid_recipient_address", recipient[:60])

    subject = L.validate_title(args.subject, max_len=500)
    if args.body_file:
        try:
            body = Path(args.body_file).expanduser().read_text(encoding="utf-8")
        except OSError:
            L.fail("body_file_unreadable")
    else:
        body = args.body
    if len(body) > L.MAX_BODY_CHARS:
        # Never send a cut-down message: it is not the text that was approved.
        L.fail("body_too_long", f"{len(body)} characters; the limit is {L.MAX_BODY_CHARS}. Nothing was sent.")
    if not body.strip():
        L.fail("empty_body")

    username, password = L.require_mail_creds()

    message = EmailMessage()
    message["From"] = username
    message["To"] = ", ".join(recipients)
    message["Subject"] = subject
    message.set_content(body)

    try:
        with smtplib.SMTP(host=L.SMTP_HOST, port=L.SMTP_PORT, timeout=45.0) as smtp:
            smtp.starttls()
            smtp.login(username, password)
            refused = smtp.send_message(message)
    except smtplib.SMTPAuthenticationError:
        L.fail("smtp_auth_error", "Check ICLOUD_IMAP_USER / ICLOUD_APP_PASSWORD.")
    except (smtplib.SMTPException, OSError) as exc:
        text = str(exc).lower()
        if "timed out" in text or "timeout" in text:
            L.fail("smtp_timeout")
        L.fail("smtp_error", "Delivery may or may not have completed; check the Sent mailbox.")
    if refused:
        # send_message raises only when EVERY recipient is refused.
        L.fail("smtp_partial_refusal",
               "Sent to " + ", ".join(r for r in recipients if r not in refused)
               + "; refused: " + ", ".join(sorted(refused)) + ". Do not resend to the accepted ones.")
    L.emit({"ok": True, "sent": True, "to": recipients, "subject": subject,
            "note": "Verify delivery in the Sent mailbox."})


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except L.SkillError as exc:
        L.fail(str(exc))
