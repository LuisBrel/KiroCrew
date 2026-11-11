"""gapi Gmail mail verbs: curated trash/untrash/archive/batch, no permanent delete.

No network and no Keychain: the service builder is never reached in preview, and
the credential normalizer is exercised on plain dicts.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
GAPI = ROOT / "skills" / "google-workspace" / "scripts" / "gapi.py"


def load():
    spec = importlib.util.spec_from_file_location("gapi_under_test", GAPI)
    module = importlib.util.module_from_spec(spec)
    sys.modules["gapi_under_test"] = module
    spec.loader.exec_module(module)
    return module


G = load()


def call(fn, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    code = None
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            fn(argparse.Namespace(**kwargs))
        except SystemExit as exc:
            code = exc.code
    text = out.getvalue().strip()
    return code, (json.loads(text) if text else None), err.getvalue()


class CredentialShapeTests(unittest.TestCase):
    def test_the_older_token_response_becomes_a_google_auth_blob(self) -> None:
        info = G._normalize_credential_blob({
            "access_token": "ya29.x",
            "scopes": "https://a https://b",
            "expiry": "2026-11-08T23:59:02.268073",
        })
        self.assertEqual(info["token"], "ya29.x")
        self.assertEqual(info["scopes"], ["https://a", "https://b"])
        self.assertTrue(info["expiry"].endswith("Z"))

    def test_a_single_space_delimited_scope_entry_is_split(self) -> None:
        info = G._normalize_credential_blob({"token": "t", "scopes": ["https://a https://b"]})
        self.assertEqual(info["scopes"], ["https://a", "https://b"])

    def test_a_normal_blob_is_left_alone(self) -> None:
        blob = {"token": "t", "scopes": ["https://a"], "expiry": "2026-11-08T23:59:02Z"}
        self.assertEqual(G._normalize_credential_blob(blob), blob)


class PreviewTests(unittest.TestCase):
    def setUp(self) -> None:
        # Any call to the network layer fails the test instead of leaking a secret.
        self.api = mock.patch.object(G, "api", side_effect=AssertionError("network reached"))
        self.api.start()
        self.addCleanup(self.api.stop)

    def test_trash_previews_ids_without_calling_the_api(self) -> None:
        code, payload, _ = call(G.cmd_gmail_trash, message_ids=["a1", "b2"], confirm=False)
        self.assertIsNone(code)
        self.assertEqual(payload["mode"], "preview")
        self.assertEqual(payload["ids"], ["a1", "b2"])
        self.assertEqual(payload["action"], "trash")

    def test_archive_previews_removing_inbox(self) -> None:
        code, payload, _ = call(G.cmd_gmail_archive, message_ids=["a1"], confirm=False)
        self.assertIsNone(code)
        self.assertEqual(payload["remove"], ["INBOX"])

    def test_batch_needs_a_label_change(self) -> None:
        code, _payload, err = call(G.cmd_gmail_batch, ids=["a1"], add=None, remove=None,
                                   confirm=False)
        self.assertEqual(code, 1)
        self.assertIn("nothing to do", err)

    def test_an_id_list_is_deduplicated(self) -> None:
        self.assertEqual(G._mail_ids(["a, b", "b", "c"]), ["a", "b", "c"])

    def test_the_trash_cap_is_enforced(self) -> None:
        ids = ["x%d" % n for n in range(G._MAX_MAIL_TRASH + 1)]
        code, _payload, err = call(G.cmd_gmail_trash, message_ids=ids, confirm=False)
        self.assertEqual(code, 1)
        self.assertIn("too many message ids", err)


class DriveRecoveryTests(unittest.TestCase):
    def test_untrash_previews_without_touching_the_api(self) -> None:
        with mock.patch.object(G, "api", side_effect=AssertionError("network reached")):
            code, payload, _ = call(G.cmd_drive_untrash, file_id="f1", confirm=False)
        self.assertIsNone(code)
        self.assertEqual(payload["mode"], "preview")
        self.assertEqual(payload["file_id"], "f1")

    def test_both_directions_are_registered(self) -> None:
        self.assertIn("drive.trash", G.HANDLERS)
        self.assertIn("drive.untrash", G.HANDLERS)


class RefusalTests(unittest.TestCase):
    def test_permanent_delete_is_refused(self) -> None:
        code, _payload, err = call(G.cmd_gmail_delete, message_ids=["a1"])
        self.assertEqual(code, 1)
        self.assertIn("permanent deletion is not supported", err)

    def test_the_verbs_are_registered(self) -> None:
        for verb in ("gmail.trash", "gmail.untrash", "gmail.archive", "gmail.batch",
                     "gmail.delete"):
            self.assertIn(verb, G.HANDLERS)

    def test_the_parser_accepts_the_new_verbs(self) -> None:
        parser = G.build_parser()
        for argv in (["gmail", "trash", "a1", "b2"],
                     ["gmail", "untrash", "a1"],
                     ["gmail", "archive", "a1"],
                     ["gmail", "batch", "a1", "--remove", "INBOX"]):
            with self.subTest(argv=argv):
                ns = parser.parse_args(argv)
                self.assertIn(ns.sub, {"trash", "untrash", "archive", "batch"})


if __name__ == "__main__":
    unittest.main()
