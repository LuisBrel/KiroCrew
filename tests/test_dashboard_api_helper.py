"""Pins the loopback-only and fresh-token properties of the dashboard helper.

No gateway is required: these assert the helper's own contract, which is what
keeps a local API call from widening the bind or hitting the localhost/::1 trap.
"""
from __future__ import annotations

import http.client
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / 'tools/dashboard_api.py'
spec = importlib.util.spec_from_file_location('dashboard_api', HELPER)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class LoopbackOnly(unittest.TestCase):
    def test_host_is_ipv4_loopback_not_localhost(self):
        # 'localhost' resolves to ::1 first here and the gateway does not bind it.
        self.assertEqual(api.HOST, '127.0.0.1')
        self.assertNotIn('localhost', api.HOST)

    def test_helper_offers_no_way_to_change_the_host(self):
        text = HELPER.read_text(encoding='utf-8')
        for flag in ('--host', '--url', '--address', '--bind'):
            self.assertNotIn(flag, text, f'{flag} would let a caller widen the bind')

    def test_default_port_is_the_dashboard_port(self):
        self.assertEqual(api.DEFAULT_PORT, 5476)


class PathGuard(unittest.TestCase):
    def test_non_api_path_is_refused(self):
        proc = subprocess.run([sys.executable, str(HELPER), 'GET', '/health'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn('non-API path', proc.stderr)


class TokenParsing(unittest.TestCase):
    def test_token_is_extracted_from_noisy_output(self):
        noisy = ("15:16:20 WARNING kiro_crew.config.loader: Config: deprecated field\n"
                 "http://localhost:5476?token=eyJzdWIiOiJsb2NhbC1hcHAi.short.sig\n")
        match = api.TOKEN_RE.search(noisy)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), 'eyJzdWIiOiJsb2NhbC1hcHAi.short.sig')

    def test_missing_token_is_an_error_not_a_silent_default(self):
        self.assertIsNone(api.TOKEN_RE.search('no token here'))


class NoProxyAndQuerySafe(unittest.TestCase):
    """The token travels in the URL, so it must never reach a proxy or a query value."""

    def test_proxies_are_disabled(self):
        text = HELPER.read_text(encoding='utf-8')
        self.assertIn('ProxyHandler({})', text)
        self.assertNotIn('urllib.request.urlopen(', text)

    def test_token_is_appended_after_an_existing_query(self):
        text = HELPER.read_text(encoding='utf-8')
        self.assertIn('sep = "&" if "?" in args.path else "?"', text)

    def test_parent_segments_are_refused(self):
        r = subprocess.run([sys.executable, str(HELPER), 'GET', '/api/../apps/x'],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 2, r.stderr)


class DashboardExitCodes(unittest.TestCase):
    """Moved from software-engineering-control/tests/test_tool_fixes.py with the helper (R13-E-D5)."""

    def test_missing_binary_is_a_config_error(self):
        # B3: SystemExit("<text>") always exited 1; the docstring promises 2/3.
        with self.assertRaises(SystemExit) as ctx:
            api.fresh_token(Path(tempfile.gettempdir(), "no-such-kirocrew-binary"))
        self.assertEqual(ctx.exception.code, 2)

    def test_empty_reply_exits_4_without_a_traceback(self):
        # B2: RemoteDisconnected is not a URLError and escaped as a traceback.
        class Opener:
            def open(self, *_a, **_k):
                raise http.client.RemoteDisconnected("empty reply")
        with mock.patch.object(api, "fresh_token", return_value="t"), \
                mock.patch.object(api.urllib.request, "build_opener", return_value=Opener()), \
                mock.patch.object(sys, "argv", ["dashboard_api.py", "GET", "/api/agents"]):
            self.assertEqual(api.main(), 4)


class LivesAtRepositoryLevel(unittest.TestCase):
    def test_no_app_ships_the_helper(self):
        # R13-E-D5: no app uses it any more, so it is repository tooling, not app content.
        self.assertTrue(HELPER.is_file())
        self.assertEqual(sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob('*/tools/dashboard_api.py')), [])


if __name__ == '__main__':
    unittest.main()
