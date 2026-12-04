"""YouTube is deliberately unreachable through the Google API CLI."""
from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "personal_crew_gapi_youtube_disabled", ROOT / "skills/google-workspace/scripts/gapi.py")
GAPI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GAPI)


class YouTubeGapiDisabledTests(unittest.TestCase):
    def _cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["gapi", *argv]), \
                mock.patch.object(GAPI, "creds", side_effect=AssertionError("must not read Google credentials")), \
                mock.patch.object(GAPI, "api", side_effect=AssertionError("must not construct Google API client")), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as raised:
                GAPI.main()
        return raised.exception.code, out.getvalue(), err.getvalue()

    def test_curated_youtube_command_fails_before_credentials_or_api(self):
        code, _out, err = self._cli(["yt", "search", "robot learning"])
        self.assertEqual(code, 1)
        self.assertIn("YouTube API access is disabled", err)

    def test_raw_youtube_and_analytics_fail_before_client_construction(self):
        for service in ("youtube", "youtubeAnalytics"):
            with self.subTest(service=service):
                code, _out, err = self._cli(["raw", service, "v3", "search.list"])
                self.assertEqual(code, 1)
                self.assertIn("YouTube API access is disabled", err)

    def test_direct_service_factory_fails_closed(self):
        for service in ("youtube", "youtubeAnalytics"):
            with self.subTest(service=service), \
                    mock.patch.object(GAPI, "creds", side_effect=AssertionError("must not read credentials")):
                with self.assertRaises(SystemExit) as raised:
                    GAPI.api(service)
                self.assertEqual(raised.exception.code, 1)

    def test_no_youtube_scopes_are_requested_for_future_consent(self):
        self.assertFalse(any("youtube" in scope.casefold() for scope in GAPI.SCOPES))
        auth_script = (ROOT / "skills/google-workspace/scripts/google-auth-setup.sh").read_text(encoding="utf-8")
        self.assertNotIn("youtube.upload", auth_script)
        self.assertNotIn("yt-analytics.readonly", auth_script)


if __name__ == "__main__":
    unittest.main()
