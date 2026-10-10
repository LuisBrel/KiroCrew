"""Tests for the credential store: the environment first, then the macOS Keychain.

No credentials file is read: a planted ``credentials.env`` must never be opened,
by ``core.credentials`` or by ``core.config.Settings``. The Keychain tests use a
throwaway service name so they never touch real entries, and they skip when
``security`` is unavailable (non-macOS).
"""

from __future__ import annotations

import builtins
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import credentials  # noqa: E402

TEST_SERVICE = "STUDIO_CREDENTIALS_TEST_UNIT"
TEST_ACCOUNT = "MODEL_API_KEY"


def _security_available() -> bool:
    return sys.platform == "darwin" and bool(
        subprocess.run(["which", "security"], capture_output=True).returncode == 0
    )


class _OpenRecorder:
    """Record every path opened through builtins.open / io.open / os.open."""

    def __init__(self) -> None:
        self.paths: list[str] = []
        self._open, self._io_open, self._os_open = builtins.open, io.open, os.open

    def _wrap(self, real):
        def opener(file, *args, **kwargs):
            if isinstance(file, (str, bytes, os.PathLike)):
                self.paths.append(os.fsdecode(file))
            return real(file, *args, **kwargs)
        return opener

    def __enter__(self):
        self._patches = [mock.patch("builtins.open", self._wrap(self._open)),
                         mock.patch("io.open", self._wrap(self._io_open)),
                         mock.patch("os.open", self._wrap(self._os_open))]
        for p in self._patches:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in reversed(self._patches):
            p.stop()

    def opened(self, target: Path) -> bool:
        want = os.path.normcase(os.path.abspath(target))
        return any(os.path.normcase(os.path.abspath(p)) == want for p in self.paths)


class PlaintextFileIsNeverReadTests(unittest.TestCase):
    """A credentials.env left on disk is ignored and never opened."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        home = Path(self.tmp.name)
        self.planted = home / "Desktop" / "STUDIO_CREDENTIALS" / "credentials.env"
        self.planted.parent.mkdir(parents=True)
        self.planted.write_text("MODEL_API_KEY=leaked-from-file\nDASHBOARD_TOKEN=leaked-from-file\n", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in {"MODEL_API_KEY", "DASHBOARD_TOKEN", "ICLOUD_APP_PASSWORD"}}
        env.update(HOME=str(home), USERPROFILE=str(home), STUDIO_CREDENTIALS_ENV=str(self.planted),
                   AGENTS_RUNTIME_ROOT=str(home / "runtime"))
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        keychain = mock.patch.object(credentials, "_keychain_get", return_value="")
        keychain.start()
        self.addCleanup(keychain.stop)

    def test_cred_get_never_opens_the_file(self) -> None:
        with _OpenRecorder() as rec:
            self.assertEqual(credentials.cred_get("MODEL_API_KEY"), "")
        self.assertFalse(rec.opened(self.planted))
        self.assertEqual(rec.paths, [], "cred_get must not open any file")

    def test_settings_never_load_the_file(self) -> None:
        try:
            from core import config
        except ImportError as exc:  # pydantic-settings is a runtime dependency
            self.skipTest(f"pydantic-settings unavailable: {exc}")
        cwd = os.getcwd()
        os.chdir(self.tmp.name)  # no ./.env here
        self.addCleanup(os.chdir, cwd)
        with _OpenRecorder() as rec:
            settings = config.Settings()
        self.assertFalse(rec.opened(self.planted))
        self.assertNotEqual(settings.model_api_key, "leaked-from-file")
        self.assertNotEqual(settings.dashboard_token, "leaked-from-file")
        self.assertNotIn("credentials.env", " ".join(str(f) for f in config.Settings.model_config["env_file"]))

    def test_dotenv_secrets_are_discarded_but_dotenv_settings_still_load(self) -> None:
        try:
            from core import config
        except ImportError as exc:  # pydantic-settings is a runtime dependency
            self.skipTest(f"pydantic-settings unavailable: {exc}")
        work = Path(self.tmp.name) / "work"
        work.mkdir()
        (work / ".env").write_text(
            "MODEL_API_KEY=leaked-from-dotenv\nICLOUD_APP_PASSWORD=leaked-from-dotenv\n"
            "DASHBOARD_TOKEN=leaked-from-dotenv\nBRAVE_SEARCH_API_KEY=leaked-from-dotenv\n"
            "TZ=Europe/Berlin\n", encoding="utf-8")
        cwd = os.getcwd()
        os.chdir(work)
        self.addCleanup(os.chdir, cwd)
        settings = config.Settings()
        self.assertEqual(settings.tz, "Europe/Berlin")  # .env is still read for settings
        for field in config.SECRET_SETTINGS:
            with self.subTest(field=field):
                self.assertNotEqual(getattr(settings, field), "leaked-from-dotenv")
        self.assertEqual(settings.model_api_key, "not-needed")
        self.assertEqual(settings.icloud_app_password, "")

    def test_environment_and_keychain_still_supply_secrets(self) -> None:
        try:
            from core import config
        except ImportError as exc:
            self.skipTest(f"pydantic-settings unavailable: {exc}")
        cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, cwd)
        with mock.patch.dict(os.environ, {"DASHBOARD_TOKEN": "from-env"}), \
                mock.patch.object(credentials, "_keychain_get",
                                  side_effect=lambda key: "from-keychain" if key == "MODEL_API_KEY" else ""):
            settings = config.Settings()
        self.assertEqual(settings.dashboard_token, "from-env")
        self.assertEqual(settings.model_api_key, "from-keychain")

    def test_no_setting_points_at_a_plaintext_secret_file(self) -> None:
        try:
            from core import config
        except ImportError as exc:
            self.skipTest(f"pydantic-settings unavailable: {exc}")
        for name in ("icloud_app_password_path", "google_credentials_path"):
            self.assertNotIn(name, config.Settings.model_fields)


class EnvironmentTests(unittest.TestCase):
    def test_environment_value_wins_and_keychain_is_not_asked(self) -> None:
        with mock.patch.dict(os.environ, {"UNIT_TEST_KEY": "from-env"}), \
                mock.patch.object(credentials, "_keychain_get", side_effect=AssertionError("asked")):
            self.assertEqual(credentials.cred_get("UNIT_TEST_KEY"), "from-env")

    def test_missing_store_fails_closed(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "ANYTHING"}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(credentials, "_keychain_get", return_value=""):
            self.assertEqual(credentials.cred_get("ANYTHING"), "")

    def test_missing_required_credential_gives_a_clear_error(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "MODEL_API_KEY"}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(credentials, "_keychain_get", return_value=""):
            with self.assertRaises(credentials.MissingCredentialError) as caught:
                credentials.cred_require("MODEL_API_KEY")
        message = str(caught.exception)
        self.assertIn("MODEL_API_KEY", message)
        self.assertIn("security add-generic-password", message)
        self.assertIn("credentials files are not read", message)

    def test_required_credential_returns_the_value(self) -> None:
        with mock.patch.dict(os.environ, {"UNIT_TEST_KEY": "present"}):
            self.assertEqual(credentials.cred_require("UNIT_TEST_KEY"), "present")


@unittest.skipUnless(_security_available(), "macOS security CLI required")
class KeychainTests(unittest.TestCase):
    def setUp(self) -> None:
        self._service = credentials.KEYCHAIN_SERVICE
        credentials.KEYCHAIN_SERVICE = TEST_SERVICE
        subprocess.run(
            ["security", "delete-generic-password", "-s", TEST_SERVICE, "-a", TEST_ACCOUNT],
            capture_output=True,
        )
        env = {k: v for k, v in os.environ.items() if k != TEST_ACCOUNT}
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self) -> None:
        subprocess.run(
            ["security", "delete-generic-password", "-s", TEST_SERVICE, "-a", TEST_ACCOUNT],
            capture_output=True,
        )
        credentials.KEYCHAIN_SERVICE = self._service

    def test_keychain_value_is_read(self) -> None:
        subprocess.run(
            ["security", "add-generic-password", "-U", "-s", TEST_SERVICE,
             "-a", TEST_ACCOUNT, "-w", "unit-test-value"],
            capture_output=True, check=True,
        )
        self.assertEqual(credentials.cred_get(TEST_ACCOUNT), "unit-test-value")

    def test_missing_keychain_key_returns_empty(self) -> None:
        self.assertEqual(credentials.cred_get("NOT_STORED_ANYWHERE"), "")


if __name__ == "__main__":
    unittest.main()
