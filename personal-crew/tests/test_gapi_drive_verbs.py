"""gapi Drive verbs: export-by-format, revisions, comments, in-place update.

No network: the file service is stubbed, and the preview path must never touch it.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
GAPI = ROOT / "skills" / "google-workspace" / "scripts" / "gapi.py"


def load():
    spec = importlib.util.spec_from_file_location("gapi_drive_under_test", GAPI)
    module = importlib.util.module_from_spec(spec)
    sys.modules["gapi_drive_under_test"] = module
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


class ExportFormatTests(unittest.TestCase):
    def test_the_format_map_covers_what_a_doc_or_sheet_needs(self) -> None:
        for fmt in ("pdf", "docx", "xlsx", "pptx", "csv", "tsv", "txt", "md", "html"):
            with self.subTest(fmt=fmt):
                self.assertIn(fmt, G.FORMAT_MIME)

    def test_the_parser_takes_format_on_download(self) -> None:
        ns = G.build_parser().parse_args(["drive", "download", "f1", "--format", "csv"])
        self.assertEqual(ns.format, "csv")

    def test_an_unknown_format_is_refused_before_any_write(self) -> None:
        meta = {"id": "f1", "name": "Sheet", "mimeType": "application/vnd.google-apps.spreadsheet"}

        class Files:
            def get(self, **kwargs):
                return self

            def export_media(self, **kwargs):
                raise AssertionError("export must not be reached for a bad format")

            def execute(self):
                return meta

        svc = mock.Mock()
        svc.files.return_value = Files()
        with mock.patch.object(G, "api", return_value=svc), \
                mock.patch.object(G, "run", side_effect=lambda req: req.execute()):
            code, _payload, err = call(G.cmd_drive_download, file_id="f1", out="/tmp/x.bin",
                                       mime=None, format="exe")
        self.assertEqual(code, 1)
        self.assertIn("unknown format", err)


class NewVerbTests(unittest.TestCase):
    def test_the_new_verbs_are_registered(self) -> None:
        for verb in ("drive.revisions", "drive.comments", "drive.update"):
            self.assertIn(verb, G.HANDLERS)
        self.assertNotIn("drive.export", G.HANDLERS, "export lives on `download --format`, not a second verb")

    def test_update_previews_without_touching_the_api(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp:
            tmp.write(b"hello")
            path = tmp.name
        self.addCleanup(Path(path).unlink)
        with mock.patch.object(G, "api", side_effect=AssertionError("network reached")):
            code, payload, _ = call(G.cmd_drive_update, file_id="f1", path=path, mime=None,
                                    confirm=False)
        self.assertIsNone(code)
        self.assertEqual(payload["mode"], "preview")
        self.assertEqual(payload["bytes"], 5)

    def test_update_refuses_a_missing_file(self) -> None:
        code, _payload, err = call(G.cmd_drive_update, file_id="f1", path="/nope/missing.bin",
                                   mime=None, confirm=True)
        self.assertEqual(code, 1)
        self.assertIn("no such file", err)


if __name__ == "__main__":
    unittest.main()
