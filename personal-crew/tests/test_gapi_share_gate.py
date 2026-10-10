"""A1: `gapi drive share --anyone` makes a file public, so it must preview unless --confirm.

R13-Q-D1 (round 14): `--user` gives a named person access and emails them unless
--quiet, so it previews unless --confirm as well.

The Google client is stubbed: no network, no Keychain, no googleapiclient needed.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import socket
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "google-workspace"


def load_gapi():
    previous = socket.getdefaulttimeout()  # gapi sets a process-wide default at import
    try:
        spec = importlib.util.spec_from_file_location("personal_crew_gapi", SKILL / "scripts" / "gapi.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        socket.setdefaulttimeout(previous)
    return module


GAPI = load_gapi()


def share(*argv: str):
    """Run `drive share` with a stubbed client; return (parsed JSON output, api mock, run mock)."""
    args = GAPI.build_parser().parse_args(["drive", "share", *argv])
    api = mock.Mock(name="api")
    run = mock.Mock(name="run", return_value={"id": "perm-1", "role": "reader", "emailAddress": "a@example.com"})
    out = io.StringIO()
    with mock.patch.object(GAPI, "api", api), mock.patch.object(GAPI, "run", run), contextlib.redirect_stdout(out):
        GAPI.cmd_drive_share(args)
    return json.loads(out.getvalue()), api, run


class ShareAnyoneGateTests(unittest.TestCase):
    def test_anyone_without_confirm_previews_and_builds_no_client(self) -> None:
        payload, api, run = share("FILE123", "--anyone")
        self.assertEqual(payload["mode"], "preview")
        self.assertEqual(payload["with"], "anyone-with-link")
        api.assert_not_called()
        run.assert_not_called()

    def test_anyone_with_confirm_creates_the_public_permission(self) -> None:
        payload, api, run = share("FILE123", "--anyone", "--confirm")
        self.assertTrue(payload["shared"])
        api.assert_called_once_with("drive")
        create = api.return_value.permissions.return_value.create
        create.assert_called_once()
        self.assertEqual(create.call_args.kwargs["body"], {"type": "anyone", "role": "reader"})
        run.assert_called_once()

    def test_user_without_confirm_previews_and_builds_no_client(self) -> None:
        for extra, notify in (((), True), (("--quiet",), False)):
            with self.subTest(flags=extra):
                payload, api, run = share("FILE123", "--user", "a@example.com", *extra)
                self.assertEqual(payload["mode"], "preview")
                self.assertEqual(payload["with"], "a@example.com")
                self.assertIs(payload["notify"], notify)
                api.assert_not_called()
                run.assert_not_called()

    def test_user_with_confirm_creates_the_user_permission(self) -> None:
        for extra, emailed in (((), True), (("--quiet",), False)):
            with self.subTest(flags=extra):
                payload, api, run = share("FILE123", "--user", "a@example.com", "--confirm", *extra)
                self.assertTrue(payload["shared"])
                create = api.return_value.permissions.return_value.create
                self.assertEqual(create.call_args.kwargs["body"]["type"], "user")
                self.assertIs(create.call_args.kwargs["sendNotificationEmail"], emailed)
                run.assert_called_once()

    def test_missing_target_still_refuses(self) -> None:
        err = io.StringIO()
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(err):
            share("FILE123")
        self.assertIn("--anyone", err.getvalue())


class ShareAnyoneDocumentationTests(unittest.TestCase):
    def test_skill_lists_both_shares_as_gated_not_immediate(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        gated, immediate = text.split("The following CLI commands write immediately", 1)
        gated = gated.rsplit("## Write-path gates", 1)[1]
        immediate = re.split(r"\n#{2,3} ", immediate, maxsplit=1)[0]
        for name in ("`drive share --anyone`", "`drive share --user`"):
            with self.subTest(share=name):
                self.assertIn(name, gated)
        self.assertNotIn("share --anyone", immediate)
        self.assertNotIn("share --user", immediate)


if __name__ == "__main__":
    unittest.main()
