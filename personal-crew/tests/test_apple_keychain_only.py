"""apple: mail credentials come from the macOS Keychain only, never from a plaintext file.

Keychain calls are mocked, so this runs on any host. `fcntl` (macOS/Linux only)
is stubbed for the import; nothing here touches the Shortcuts bridge.
"""

from __future__ import annotations

import builtins
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "apple" / "scripts"
OLD_FILE = "credentials" + ".env"  # split so the source scan below does not match this test


def load_apple_lib(macos: bool = True):
    """Load apple_lib; `macos` stands in for the host, since these tests mock the Keychain."""
    spec = importlib.util.spec_from_file_location("pc_apple_lib_under_test", SCRIPTS / "apple_lib.py")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {"fcntl": sys.modules.get("fcntl") or types.ModuleType("fcntl")}):
        spec.loader.exec_module(module)
    module.IS_MACOS = macos
    return module


def keychain(values: dict[str, str]):
    """A fake `security find-generic-password` that knows only `values`."""
    calls = []

    def run(argv, **kwargs):
        calls.append(list(argv))
        account = argv[argv.index("-a") + 1]
        if argv[:2] == ["security", "find-generic-password"] and account in values:
            return subprocess.CompletedProcess(argv, 0, stdout=values[account] + "\n", stderr="")
        return subprocess.CompletedProcess(argv, 44, stdout="", stderr="item not found\n")

    return run, calls


def require(lib) -> tuple[object, dict | None, str]:
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            result = lib.require_mail_creds()
    except SystemExit as exc:
        text = out.getvalue()
        return exc.code, json.loads(text.strip().splitlines()[-1]), text
    return result, None, out.getvalue()


class KeychainOnlyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.lib = load_apple_lib()

    def test_keychain_items_present_are_used(self) -> None:
        run, calls = keychain({"ICLOUD_IMAP_USER": "me@example.com", "ICLOUD_APP_PASSWORD": "abcd-efgh-ijkl-mnop"})
        with mock.patch.object(self.lib.subprocess, "run", side_effect=run):
            result, payload, _ = require(self.lib)
        self.assertIsNone(payload)
        self.assertEqual(result, ("me@example.com", "abcd-efgh-ijkl-mnop"))
        for account in ("ICLOUD_IMAP_USER", "ICLOUD_APP_PASSWORD"):
            self.assertIn(["security", "find-generic-password", "-s", "STUDIO_CREDENTIALS", "-a", account, "-w"], calls)

    def test_missing_item_fails_closed_naming_the_item_and_the_enroll_command(self) -> None:
        run, _ = keychain({"ICLOUD_IMAP_USER": "me@example.com"})
        with mock.patch.object(self.lib.subprocess, "run", side_effect=run):
            code, payload, _ = require(self.lib)
        self.assertEqual(code, 1)
        self.assertEqual(payload["error"], "mail_credentials_missing")
        hint = payload["hint"]
        for needle in ("STUDIO_CREDENTIALS", "ICLOUD_APP_PASSWORD",
                       "security add-generic-password -U -s STUDIO_CREDENTIALS -a ICLOUD_APP_PASSWORD -w"):
            self.assertIn(needle, hint)
        self.assertNotIn("ICLOUD_IMAP_USER", hint)  # only the missing item is named

    def test_plaintext_file_is_never_opened_even_when_it_exists(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            secret_dir = Path(home) / "Desktop" / "STUDIO_CREDENTIALS"
            secret_dir.mkdir(parents=True)
            (secret_dir / OLD_FILE).write_text(
                "ICLOUD_IMAP_USER=file-user@example.com\nICLOUD_APP_PASSWORD=file-secret-123\n", encoding="utf-8")
            opened = []
            real_open = builtins.open

            def spy(file, *args, **kwargs):
                opened.append(str(file))
                return real_open(file, *args, **kwargs)

            run, _ = keychain({})
            with mock.patch.object(Path, "home", return_value=Path(home)), \
                    mock.patch("builtins.open", side_effect=spy), mock.patch("io.open", side_effect=spy), \
                    mock.patch.object(self.lib.subprocess, "run", side_effect=run):
                lib = load_apple_lib()
                with mock.patch.object(lib.subprocess, "run", side_effect=run):
                    code, payload, text = require(lib)
        self.assertEqual(code, 1)
        self.assertEqual(payload["error"], "mail_credentials_missing")
        self.assertNotIn("file-secret-123", text)
        self.assertNotIn("file-user@example.com", text)
        self.assertEqual([p for p in opened if p.endswith(OLD_FILE)], [])

    def test_off_macos_it_stops_with_macos_required_and_reads_nothing(self) -> None:
        lib = load_apple_lib(macos=False)
        with mock.patch.object(lib.subprocess, "run", side_effect=AssertionError("security was run")):
            self.assertEqual(lib._keychain_get("ICLOUD_APP_PASSWORD"), "")
            code, payload, text = require(lib)
        self.assertEqual(code, 1)
        self.assertEqual(payload["error"], "macos_required")
        self.assertIn("only on macOS", payload["hint"])
        with self.assertRaisesRegex(lib.SkillError, "macos_required"):
            lib.run_bridge("return 1")

    def test_the_import_survives_a_host_without_fcntl(self) -> None:
        spec = importlib.util.spec_from_file_location("pc_apple_lib_no_fcntl", SCRIPTS / "apple_lib.py")
        module = importlib.util.module_from_spec(spec)
        real_import = builtins.__import__

        def no_fcntl(name, *args, **kwargs):
            if name == "fcntl":
                raise ImportError("no fcntl here")
            return real_import(name, *args, **kwargs)

        with mock.patch.dict(sys.modules, {}, clear=False), mock.patch("builtins.__import__", side_effect=no_fcntl):
            sys.modules.pop("fcntl", None)
            spec.loader.exec_module(module)
        self.assertIsNone(module.fcntl)
        with self.assertRaisesRegex(module.SkillError, "macos_required"):
            module._run_bridge_once("return 1", 1.0)

    def test_no_file_fallback_remains_in_the_apple_skill(self) -> None:
        self.assertFalse(hasattr(self.lib, "CREDENTIALS_ENV"))
        self.assertFalse(hasattr(self.lib, "_env_file_get"))
        offenders = [p.relative_to(ROOT).as_posix()
                     for p in [*SCRIPTS.glob("*.py"), ROOT / "skills" / "apple" / "SKILL.md",
                               *(ROOT / "skills" / "apple" / "references").glob("*.md")]  # round 14 split
                     if OLD_FILE in p.read_text(encoding="utf-8")]
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
