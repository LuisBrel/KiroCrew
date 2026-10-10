"""Round 14 gapi fixes (scan of 2026-10-02): updates keep data, downloads never half-write.

The Google client is stubbed: no network, no Keychain, no googleapiclient needed.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import socket
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "google-workspace" / "scripts"


def load_gapi():
    previous = socket.getdefaulttimeout()  # gapi sets a process-wide default at import
    try:
        spec = importlib.util.spec_from_file_location("personal_crew_gapi_r14", SCRIPTS / "gapi.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        socket.setdefaulttimeout(previous)
    return module


GAPI = load_gapi()


def call(argv, service, run_side_effect=None):
    args = GAPI.build_parser().parse_args(argv)
    key = args.cmd + "." + args.sub
    run = mock.Mock(name="run", side_effect=run_side_effect)
    out, err, code = io.StringIO(), io.StringIO(), None
    with mock.patch.object(GAPI, "api", return_value=service), mock.patch.object(GAPI, "run", run), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            GAPI.HANDLERS[key](args)
        except SystemExit as exc:
            code = exc.code
    return out.getvalue(), err.getvalue(), code, run


class ContactsUpdateTests(unittest.TestCase):
    CUR = {"etag": "e1",
           "names": [{"givenName": "Ana", "familyName": "Ruiz", "displayName": "Ana Ruiz", "metadata": {}}],
           "emailAddresses": [{"value": "old@x.com", "metadata": {"primary": True}}, {"value": "work@y.com"}],
           "phoneNumbers": [{"value": "+34 600"}]}

    def update(self, *flags):
        service = mock.MagicMock()

        def run(request):
            return dict(self.CUR) if request is service.people.return_value.get.return_value else {}

        call(["contacts", "update", "people/c1", *flags], service, run)
        return service.people.return_value.updateContact.call_args.kwargs

    def test_a_new_email_becomes_primary_and_the_others_stay(self) -> None:
        kw = self.update("--email", "new@x.com")
        self.assertEqual(kw["updatePersonFields"], "emailAddresses")
        self.assertEqual([e["value"] for e in kw["body"]["emailAddresses"]], ["new@x.com", "old@x.com", "work@y.com"])
        self.assertNotIn("metadata", kw["body"]["emailAddresses"][1])

    def test_an_existing_email_is_moved_first_not_duplicated(self) -> None:
        kw = self.update("--email", "WORK@y.com")
        self.assertEqual([e["value"] for e in kw["body"]["emailAddresses"]], ["WORK@y.com", "old@x.com"])

    def test_a_new_given_name_keeps_the_family_name(self) -> None:
        kw = self.update("--name", "Anabel")
        self.assertEqual(kw["body"]["names"], [{"familyName": "Ruiz", "givenName": "Anabel"}])


class DownloadTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        cwd = os.getcwd()
        os.chdir(self.dir)
        self.addCleanup(os.chdir, cwd)

    def download(self, name, chunks, out=None):
        service = mock.MagicMock()
        meta = {"id": "F1", "name": name, "mimeType": "text/plain"}

        class Downloader:
            def __init__(self, fh, req):
                self.fh, self.left = fh, list(chunks)

            def next_chunk(self):
                item = self.left.pop(0)
                if isinstance(item, Exception):
                    raise item
                self.fh.write(item)
                return None, not self.left

        http = types.ModuleType("googleapiclient.http")
        http.MediaIoBaseDownload = Downloader
        pkg = types.ModuleType("googleapiclient")
        argv = ["drive", "download", "F1"] + (["--out", str(out)] if out else [])
        with mock.patch.dict(sys.modules, {"googleapiclient": pkg, "googleapiclient.http": http}):
            return call(argv, service, lambda request: meta)

    def test_a_failed_download_leaves_the_existing_file_untouched(self) -> None:
        target = self.dir / "report.txt"
        target.write_bytes(b"KEEP")
        _out, err, code, _run = self.download("report.txt", [b"half", RuntimeError("socket closed")], out=target)
        self.assertEqual(code, 1)
        self.assertIn("RuntimeError", err)
        self.assertEqual(target.read_bytes(), b"KEEP")
        self.assertEqual([p.name for p in self.dir.iterdir()], ["report.txt"])  # no .part left behind

    def test_a_complete_download_lands_and_reports_its_size(self) -> None:
        out, _err, code, _run = self.download("notes.txt", [b"ab", b"cd"])
        self.assertIsNone(code)
        self.assertEqual((self.dir / "notes.txt").read_bytes(), b"abcd")
        self.assertEqual(json.loads(out)["bytes"], 4)

    def test_without_out_it_never_overwrites_and_never_writes_a_dotfile(self) -> None:
        (self.dir / "notes.txt").write_bytes(b"KEEP")
        _out, err, code, _run = self.download("notes.txt", [b"new"])
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)
        self.assertEqual((self.dir / "notes.txt").read_bytes(), b"KEEP")
        _out, _err, code, _run = self.download(".zshrc", [b"x"])
        self.assertIsNone(code)
        self.assertFalse((self.dir / ".zshrc").exists())
        self.assertEqual((self.dir / "_.zshrc").read_bytes(), b"x")


class SmallFixTests(unittest.TestCase):
    def test_forms_accepting_off_keeps_an_unpublished_form_unpublished(self) -> None:
        service = mock.MagicMock()
        get = service.forms.return_value.get.return_value

        def run(request):
            if request is get:
                return {"publishSettings": {"publishState": {"isPublished": False, "isAcceptingResponses": True}}}
            return {}

        call(["forms", "accepting", "FORM1", "off"], service, run)
        body = service.forms.return_value.setPublishSettings.call_args.kwargs["body"]
        self.assertEqual(body["publishSettings"]["publishState"], {"isPublished": False, "isAcceptingResponses": False})
        call(["forms", "accepting", "FORM1", "on"], service, lambda r: {})
        body = service.forms.return_value.setPublishSettings.call_args.kwargs["body"]
        self.assertEqual(body["publishSettings"]["publishState"], {"isPublished": True, "isAcceptingResponses": True})

    def test_yt_analytics_days_counts_both_ends(self) -> None:
        from datetime import date
        service = mock.MagicMock()
        call(["yt", "analytics", "--days", "28"], service, lambda r: {})
        kw = service.reports.return_value.query.call_args.kwargs
        span = (date.fromisoformat(kw["endDate"]) - date.fromisoformat(kw["startDate"])).days + 1
        self.assertEqual(span, 28)

    def test_vacation_on_and_off_cannot_be_combined(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            GAPI.build_parser().parse_args(["gmail", "vacation", "--on", "--off", "--confirm"])
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
