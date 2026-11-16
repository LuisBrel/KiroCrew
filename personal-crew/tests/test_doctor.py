"""doctor: every capability is classified by evidence, not by hope.

No network, no Keychain, no browser: subprocess results are stubbed and paths
point at temporary directories.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
DOCTOR = ROOT / "skills" / "personal-crew" / "scripts" / "doctor.py"


def load():
    spec = importlib.util.spec_from_file_location("doctor_under_test", DOCTOR)
    module = importlib.util.module_from_spec(spec)
    sys.modules["doctor_under_test"] = module
    spec.loader.exec_module(module)
    return module


D = load()


class PythonCheckTests(unittest.TestCase):
    def test_a_supported_interpreter_is_ok(self) -> None:
        with mock.patch.object(D.sys, "version_info", (3, 12, 0)):
            self.assertEqual(D.check_python()["status"], D.OK)

    def test_an_old_interpreter_says_what_to_do(self) -> None:
        with mock.patch.object(D.sys, "version_info", (3, 9, 6)):
            out = D.check_python()
        self.assertEqual(out["status"], D.MISSING)
        self.assertIn("KIROCREW_RUNTIME_PYTHON", out["remedy"])


class GoogleCheckTests(unittest.TestCase):
    def test_offline_reports_unknown_not_ok(self) -> None:
        with mock.patch.object(D, "_gapi_argv", return_value=["gapi"]):
            self.assertEqual(D.check_google(offline=True)["status"], D.UNKNOWN)

    def test_a_broken_refresh_is_named(self) -> None:
        with mock.patch.object(D, "_gapi_argv", return_value=["gapi"]), \
                mock.patch.object(D, "_run", return_value=(1, "", "token refresh failed: invalid_scope")):
            out = D.check_google(offline=False)
        self.assertEqual(out["status"], D.MISSING)
        self.assertIn("publish", out["remedy"])

    def test_a_missing_client_library_is_named(self) -> None:
        with mock.patch.object(D, "_gapi_argv", return_value=["gapi"]), \
                mock.patch.object(D, "_run", return_value=(1, "", "google-api-python-client is missing")):
            self.assertEqual(D.check_google(offline=False)["status"], D.MISSING)

    def test_every_probed_service_ok_is_ok(self) -> None:
        text = "auth OK\naccount me@gmail.com\ngmail OK 5 messages\nresult OK\n"
        with mock.patch.object(D, "_gapi_argv", return_value=["gapi"]), \
                mock.patch.object(D, "_run", return_value=(0, text, "")):
            self.assertEqual(D.check_google(offline=False)["status"], D.OK)

    def test_no_cli_at_all_is_missing(self) -> None:
        with mock.patch.object(D, "_gapi_argv", return_value=[]):
            self.assertEqual(D.check_google(offline=False)["status"], D.MISSING)


class BrowserCheckTests(unittest.TestCase):
    def _preflight_file(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".py", delete=False)
        tmp.write(b"# stub")
        tmp.close()
        self.addCleanup(os.unlink, tmp.name)
        return Path(tmp.name)

    def test_an_unmanaged_copy_degrades_with_a_remedy(self) -> None:
        payload = json.dumps({"status": "not-usable",
                              "message": "an unmanaged ego-browser copy can bypass this router",
                              "warnings": []})
        with mock.patch.object(D, "_run", return_value=(78, payload, "")), \
                mock.patch.object(D, "PREFLIGHT", self._preflight_file()):
            out = D.check_browser()
        self.assertEqual(out["status"], D.DEGRADED)
        self.assertIn("move the other copies aside", out["remedy"])

    def test_a_healthy_preflight_is_ok(self) -> None:
        payload = json.dumps({"status": "ok", "app_version": "0.6.2.9", "vendor_version": "2.1.0"})
        with mock.patch.object(D, "_run", return_value=(0, payload, "")), \
                mock.patch.object(D, "PREFLIGHT", self._preflight_file()):
            self.assertEqual(D.check_browser()["status"], D.OK)


class RemindersCheckTests(unittest.TestCase):
    def _root(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        ra = root / "skills" / "apple" / "scripts" / "reminders_app.py"
        ra.parent.mkdir(parents=True)
        ra.write_text("# stub")
        return root

    def test_a_healthy_bridge_reports_the_list_count(self) -> None:
        payload = json.dumps({"ok": True, "count": 8, "lists": []})
        with mock.patch.object(D, "APP_ROOT", self._root()), \
                mock.patch.object(D, "_run", return_value=(0, payload, "")):
            out = D.check_apple_reminders()
        self.assertEqual(out["status"], D.OK)
        self.assertIn("8 list", out["detail"])

    def test_a_stalled_bridge_is_degraded_with_the_real_error(self) -> None:
        payload = json.dumps({"ok": False, "error": "bridge_timeout after 30s. The Shortcuts service"})
        with mock.patch.object(D, "APP_ROOT", self._root()), \
                mock.patch.object(D, "_run", return_value=(1, "", payload)):
            out = D.check_apple_reminders()
        self.assertEqual(out["status"], D.DEGRADED)
        self.assertIn("bridge_timeout", out["detail"])
        self.assertIn("60 s", out["remedy"])

    def test_a_missing_script_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(D, "APP_ROOT", Path(tmp)):
                self.assertEqual(D.check_apple_reminders()["status"], D.MISSING)

    def test_the_report_lists_the_reminders_capability(self) -> None:
        self.assertIn("apple-reminders", D.CHECKS)


class PathCheckTests(unittest.TestCase):
    def test_briefing_missing_then_ok(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(D, "APP_ROOT", root):
                self.assertEqual(D.check_briefing()["status"], D.MISSING)
                (root / "data" / ".deps" / "briefing" / "current").mkdir(parents=True)
                self.assertEqual(D.check_briefing()["status"], D.OK)

    def test_a_group_readable_ledger_is_degraded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "data" / "finance" / "ledger.json"
            ledger.parent.mkdir(parents=True)
            ledger.write_text("{}")
            os.chmod(ledger, 0o644)
            with mock.patch.object(D, "APP_ROOT", root):
                self.assertEqual(D.check_finance()["status"], D.DEGRADED)
            os.chmod(ledger, 0o600)
            with mock.patch.object(D, "APP_ROOT", root):
                self.assertEqual(D.check_finance()["status"], D.OK)


class ReportTests(unittest.TestCase):
    def test_a_missing_capability_makes_the_exit_code_non_zero(self) -> None:
        checks = [{"capability": "python", "status": D.MISSING, "detail": "3.9", "remedy": "x"}]
        with mock.patch.object(D, "run_checks", return_value=checks):
            import io
            import contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = D.main([])
        self.assertEqual(code, 1)
        self.assertIn("missing: python", buf.getvalue())

    def test_json_mode_is_machine_readable(self) -> None:
        checks = [{"capability": "python", "status": D.OK, "detail": "3.13", "remedy": ""}]
        with mock.patch.object(D, "run_checks", return_value=checks):
            import io
            import contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = D.main(["--json"])
        payload = json.loads(buf.getvalue())
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["checks"][0]["capability"], "python")


if __name__ == "__main__":
    unittest.main()
