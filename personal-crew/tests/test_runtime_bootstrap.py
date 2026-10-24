"""App-owned briefing runtime bootstrap and launcher contracts."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
SCRIPT = APP / "scripts" / "bootstrap_runtime.py"
LAUNCHER = APP / "scripts" / "personal_python.sh"


def fake_pip(command, **_kwargs):
    target = Path(command[command.index("--target") + 1])
    for module in ("feedparser", "httpx", "yaml", "pydantic_settings"):
        (target / module).mkdir(parents=True, exist_ok=True)
    return subprocess.CompletedProcess(command, 0, "", "")


def load_bootstrap():
    spec = importlib.util.spec_from_file_location("personal_crew_runtime_bootstrap", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class RuntimeBootstrapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        requirements = self.root / "scripts" / "requirements-briefing.lock"
        requirements.parent.mkdir(parents=True)
        requirements.write_text(
            "PyYAML==6.0.3\nfeedparser==6.0.14\nhttpx==0.28.1\n"
            "pydantic-settings==2.16.1\n",
            encoding="utf-8",
        )
        self.bootstrap = load_bootstrap()

    def tearDown(self):
        self._tmp.cleanup()

    def copied_launcher(self):
        scripts = self.root / "scripts"
        shutil.copy2(SCRIPT, scripts / "bootstrap_runtime.py")
        launcher = scripts / "personal_python.sh"
        shutil.copy2(LAUNCHER, launcher)
        return launcher

    def fake_runtime(self, *, omit_import=None, omit_distribution=None):
        runtime = self.root / "data/.deps/briefing/briefing-fake"
        runtime.mkdir(parents=True)
        for module in self.bootstrap.IMPORTS:
            if module == omit_import:
                continue
            if module == "typing_extensions":
                (runtime / "typing_extensions.py").write_text("", encoding="utf-8")
            else:
                package = runtime / module
                package.mkdir()
                (package / "__init__.py").write_text("", encoding="utf-8")
        requirements = self.root / "scripts/requirements-briefing.lock"
        for raw in requirements.read_text(encoding="utf-8").splitlines():
            name, version = raw.split("==", 1)
            if name == omit_distribution:
                continue
            safe_name = name.lower().replace("-", "_").replace(".", "_")
            dist = runtime / f"{safe_name}-{version}.dist-info"
            dist.mkdir()
            (dist / "METADATA").write_text(
                f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n",
                encoding="utf-8",
            )
        (runtime / ".runtime.json").write_text(
            json.dumps(
                {
                    "requirements_sha256": hashlib.sha256(
                        requirements.read_bytes()
                    ).hexdigest()
                }
            ),
            encoding="utf-8",
        )
        (runtime.parent / "current").symlink_to(runtime.name)
        return runtime

    def test_check_is_offline_and_reports_not_installed(self):
        result = self.bootstrap.check(self.root)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "not-installed")
        self.assertFalse((self.root / "data").exists())

    def test_check_fails_closed_without_lock_file(self):
        (self.root / "scripts" / "requirements-briefing.lock").unlink()
        result = self.bootstrap.check(self.root)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "missing-requirements")

    def test_check_rejects_stale_requirements(self):
        requirements = self.root / "scripts" / "requirements-briefing.lock"
        runtime = self.root / "data/.deps/briefing/briefing-test"
        runtime.mkdir(parents=True)
        (runtime / ".runtime.json").write_text(
            json.dumps(
                {
                    "requirements_sha256": hashlib.sha256(
                        requirements.read_bytes()
                    ).hexdigest()
                }
            ),
            encoding="utf-8",
        )
        current = runtime.parent / "current"
        current.symlink_to(runtime.name)
        with mock.patch.object(self.bootstrap, "_imports_ok", return_value=True):
            ready = self.bootstrap.check(self.root)
        self.assertTrue(ready["ok"])
        requirements.write_text("httpx==0.28.1\n", encoding="utf-8")
        with mock.patch.object(self.bootstrap, "_imports_ok", return_value=True):
            stale = self.bootstrap.check(self.root)
        self.assertFalse(stale["ok"])
        self.assertFalse(stale["requirements_match"])

    def test_check_rejects_missing_locked_transitive_even_with_ambient_copy(self):
        self.assertIsNotNone(importlib.util.find_spec("pydantic_core"))
        runtime = self.fake_runtime(
            omit_import="pydantic_core",
            omit_distribution="pydantic-core",
        )
        result = self.bootstrap.check(self.root)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "stale-or-broken")
        self.assertFalse(result["imports_ok"])
        self.assertFalse(
            self.bootstrap._imports_ok(
                runtime,
                self.root / "scripts/requirements-briefing.lock",
            )
        )

    def test_install_uses_versioned_private_tree_and_atomic_current_link(self):
        with (
            mock.patch("subprocess.run", side_effect=fake_pip),
            mock.patch.object(self.bootstrap, "_imports_ok", return_value=True),
        ):
            result = self.bootstrap.install(self.root)
        self.assertTrue(result["ok"])
        current = self.root / "data/.deps/briefing/current"
        self.assertTrue(current.is_symlink())
        target = current.resolve()
        self.assertRegex(target.name, r"^briefing-[0-9a-f]{12}$")
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)
        self.assertEqual(
            stat.S_IMODE((target / ".runtime.json").stat().st_mode),
            0o600,
        )

    def test_install_repairs_a_corrupt_hash_tree(self):
        digest = hashlib.sha256(
            (self.root / "scripts/requirements-briefing.lock").read_bytes()
        ).hexdigest()
        canonical = self.root / "data/.deps/briefing" / f"briefing-{digest[:12]}"
        canonical.mkdir(parents=True)
        with (
            mock.patch("subprocess.run", side_effect=fake_pip),
            mock.patch.object(self.bootstrap, "_imports_ok", return_value=True),
        ):
            result = self.bootstrap.install(self.root)
        self.assertTrue(result["ok"])
        self.assertFalse(canonical.exists())
        current = self.root / "data/.deps/briefing/current"
        self.assertTrue(current.resolve().is_dir())
        self.assertNotEqual(current.resolve(), canonical)

    def test_install_reuses_a_ready_tree_without_pip(self):
        with (
            mock.patch("subprocess.run", side_effect=fake_pip),
            mock.patch.object(self.bootstrap, "_imports_ok", return_value=True),
        ):
            self.assertTrue(self.bootstrap.install(self.root)["ok"])
        with (
            mock.patch("subprocess.run") as run,
            mock.patch.object(self.bootstrap, "_imports_ok", return_value=True),
        ):
            reused = self.bootstrap.install(self.root)
        run.assert_not_called()
        self.assertTrue(reused["ok"])
        self.assertTrue(reused["reused"])

    def test_launcher_fails_closed_without_runtime(self):
        launcher = self.copied_launcher()
        completed = subprocess.run(
            [str(launcher), "-c", "print('should-not-run')"],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 78)
        self.assertIn("bootstrap_runtime.py install", completed.stderr)

    def test_launcher_is_executable_and_shell_valid(self):
        self.assertTrue(os.access(LAUNCHER, os.X_OK))
        check = subprocess.run(
            ["/bin/sh", "-n", str(LAUNCHER)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_launcher_rejects_a_stale_runtime(self):
        scripts = self.root / "scripts"
        launcher = self.copied_launcher()
        runtime = self.root / "data/.deps/briefing/briefing-stale"
        runtime.mkdir(parents=True)
        for module in ("feedparser", "httpx", "yaml", "pydantic_settings"):
            (runtime / module).mkdir()
        (runtime / ".runtime.json").write_text(
            json.dumps(
                {
                    "requirements_sha256": hashlib.sha256(
                        (scripts / "requirements-briefing.lock").read_bytes()
                    ).hexdigest()
                }
            ),
            encoding="utf-8",
        )
        (runtime.parent / "current").symlink_to(runtime.name)
        completed = subprocess.run(
            [str(launcher), "-c", "print('should-not-run')"],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 78)
        self.assertIn("stale or broken", completed.stderr)


if __name__ == "__main__":
    unittest.main()
