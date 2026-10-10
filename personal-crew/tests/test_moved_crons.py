"""Moved crons and the Apple canary: path resolution and fail-closed behaviour.

These files moved here from the agents repository on 2026-10-01. No network, no
Keychain and no real launch: subprocess calls are patched to fail the test if
reached, and the shell runs stop at each launcher's first guard (or read status).
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CRONS = ROOT / "crons"
RADAR_PKG = CRONS / "protocol-research-breakthrough-radar"
CANARY = ROOT / "skills" / "apple" / "scripts" / "apple-readonly-canary.py"
ENGINE_LINE = 'readonly ENGINE_ROOT="$SKILL_ROOT/../../personal-protocol/lifeos-engine"'


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def no_subprocess(*_args, **_kwargs):
    raise AssertionError("subprocess must not run in this test")


def bash() -> str | None:
    if os.name == "nt":
        git_bash = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"
        return str(git_bash) if git_bash.is_file() else None
    return shutil.which("bash")


def isolated_env(home: str) -> dict[str, str]:
    env = dict(os.environ, HOME=home, USER="radar-test")
    for name in ("AGENTS_ROOT", "AGENTS_REPO_ROOT", "LIFEOS_DATA_DIR", "LIFEOS_RESEARCH_EXPORT_ROOT",
                 "PROTOCOL_RADAR_DEPLOYMENT_CONFIG", "PROTOCOL_CODEX_EXECUTABLE"):
        env.pop(name, None)
    return env


class RadarCronTests(unittest.TestCase):
    def setUp(self) -> None:
        self.radar = load(CRONS / "protocol_research_radar.py", "pc_radar")

    def test_paths_resolve_from_the_app_not_the_environment(self) -> None:
        self.assertEqual(self.radar.APP_ROOT, ROOT)
        self.assertEqual(self.radar.LAUNCHER, RADAR_PKG / "bin" / "run-scan.sh")
        self.assertTrue(self.radar.LAUNCHER.is_file())
        self.assertEqual(self.radar.RADAR_DIR, ROOT / "data" / "radar")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"AGENTS_ROOT": tmp, "HOME": tmp}):
            again = load(CRONS / "protocol_research_radar.py", "pc_radar_env")
        self.assertEqual((again.APP_ROOT, again.LAUNCHER, again.RADAR_DIR),
                         (self.radar.APP_ROOT, self.radar.LAUNCHER, self.radar.RADAR_DIR))

    def test_missing_launcher_fails_closed_with_78_and_never_runs(self) -> None:
        with mock.patch.object(self.radar, "LAUNCHER", ROOT / "no-such-dir" / "run-scan.sh"), \
                mock.patch.object(self.radar.subprocess, "run", no_subprocess):
            code, output = self.radar._run_scan()
        self.assertEqual(code, 78)
        self.assertIn("launcher not found", output)

    def test_blocked_run_is_reported_and_saved_in_the_app_data_dir(self) -> None:
        notes: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            radar_dir = Path(tmp) / "radar"
            with mock.patch.object(self.radar, "RADAR_DIR", radar_dir), \
                    mock.patch.object(self.radar, "_run_scan", return_value=(78, "guard said no")):
                self.radar.main(mock.Mock(notify=notes.append))
            saved = sorted(p.name for p in radar_dir.iterdir())
            body = (radar_dir / "latest.md").read_text(encoding="utf-8")
        self.assertEqual(len(saved), 2, saved)
        self.assertIn("latest.md", saved)
        self.assertIn("- Exit code: 78", body)
        self.assertIn("blocked (fail-closed)", notes[0])


class RadarLauncherTests(unittest.TestCase):
    def test_launchers_resolve_the_bundled_engine_from_their_own_location(self) -> None:
        for name in ("run-scan.sh", "archive-approved-paper.sh"):
            text = (RADAR_PKG / "bin" / name).read_text(encoding="utf-8")
            self.assertIn(ENGINE_LINE, text, name)
            self.assertNotIn("$HOME/Desktop", text, name)
            self.assertNotIn("AGENTS_ROOT", text, name)
        # SKILL_ROOT is the folder above bin/, so ../.. is this app's root.
        engine = (RADAR_PKG / ".." / ".." / "personal-protocol" / "lifeos-engine").resolve()
        self.assertTrue((engine / "tools" / "lifeos_local.py").is_file())
        self.assertTrue((engine / "config" / "scholarly_breakthrough_portfolio.json").is_file())

    def test_each_guard_is_still_followed_by_exit_78(self) -> None:
        text = (RADAR_PKG / "bin" / "run-scan.sh").read_text(encoding="utf-8")
        for message in ("Python with cryptography and jsonschema is unavailable",
                        "the local Codex CLI is unavailable",
                        "canonical Protocol engine is unavailable",
                        "Keychain helper is unavailable"):
            self.assertEqual(text.count(message), 1, message)
            following = text.split(message, 1)[1].split("\n", 2)[1]
            self.assertEqual(following.strip(), "exit 78", message)

    def test_launchers_exit_78_before_any_keychain_or_engine_call(self) -> None:
        sh = bash()
        if sh is None:
            self.skipTest("no bash on this host")
        with tempfile.TemporaryDirectory() as tmp:
            env = isolated_env(tmp)
            env["PROTOCOL_RADAR_PYTHON"] = str(Path(tmp) / "no-python")
            env["LIFEOS_DATA_DIR"] = str(Path(tmp) / "state")
            for name, args in (("run-scan.sh", []), ("archive-approved-paper.sh", ["card-1", "why"])):
                done = subprocess.run([sh, (RADAR_PKG / "bin" / name).as_posix(), *args], env=env,
                                      capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, 78, (name, done.stdout, done.stderr))
                self.assertIn("Python with cryptography and jsonschema is unavailable", done.stderr)
            self.assertFalse((Path(tmp) / "state").exists())

    def test_machine_state_defaults_under_the_app_data_dir(self) -> None:
        sh = bash()
        if sh is None:
            self.skipTest("no bash on this host")
        with tempfile.TemporaryDirectory() as tmp:
            done = subprocess.run([sh, (RADAR_PKG / "bin" / "configure-machine.sh").as_posix(), "--status"],
                                  env=isolated_env(tmp), capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        override = json.loads(done.stdout)["deployment_override"]
        # data/ is what a KiroCrew app update keeps, so the radar's state lives there.
        self.assertTrue(override.endswith(
            f"{ROOT.name}/data/protocol-research-breakthrough-radar/state/buzz-deployment.json"), override)
        for name in ("run-scan.sh", "archive-approved-paper.sh"):
            text = (RADAR_PKG / "bin" / name).read_text(encoding="utf-8")
            self.assertIn("$REPO_ROOT/data/protocol-research-breakthrough-radar/state}", text, name)
            self.assertIn("$REPO_ROOT/data/protocol-research-breakthrough-radar/exports}", text, name)

    def test_radar_output_paths_are_git_ignored(self) -> None:
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("data/", ignored)


class GoogleTriageCronTests(unittest.TestCase):
    def setUp(self) -> None:
        self.triage = load(CRONS / "google_workspace_triage.py", "pc_triage")

    def test_gapi_resolves_beside_the_cron_not_from_home(self) -> None:
        expected = ROOT / "skills" / "google-workspace" / "scripts" / "gapi.py"
        self.assertEqual(self.triage.SCRIPT, expected)
        self.assertTrue(expected.is_file())
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(Path, "home", return_value=Path(tmp)):
            again = load(CRONS / "google_workspace_triage.py", "pc_triage_home")
        self.assertEqual(again.SCRIPT, expected)

    def test_missing_gapi_fails_closed_without_running(self) -> None:
        notes: list[str] = []
        with mock.patch.object(self.triage, "SCRIPT", ROOT / "no-such-dir" / "gapi.py"), \
                mock.patch.object(self.triage.subprocess, "run", no_subprocess):
            self.assertEqual(self.triage._run("status"), {"ok": False, "error": "gapi_missing"})
            self.triage.main(mock.Mock(notify=notes.append))
        self.assertEqual(len(notes), 1)
        self.assertIn("unavailable (gapi.py not found", notes[0])


class AppleCanaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.canary = load(CANARY, "pc_apple_canary")

    def test_scripts_resolve_beside_the_canary(self) -> None:
        self.assertEqual(self.canary.APPLE_SCRIPTS, CANARY.parent)
        for script in (self.canary.DAY_SNAPSHOT, self.canary.NOTES):
            self.assertEqual(script.parent, CANARY.parent)
            self.assertTrue(script.is_file(), script)

    def test_missing_scripts_fail_closed_without_running(self) -> None:
        missing = ROOT / "no-such-dir"
        with mock.patch.object(self.canary, "DAY_SNAPSHOT", missing / "day_snapshot.py"), \
                mock.patch.object(self.canary, "NOTES", missing / "notes.py"), \
                mock.patch.object(self.canary.subprocess, "run", no_subprocess), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(self.canary.main(), 1)
        report = json.loads(out.getvalue())
        self.assertFalse(report["ok"])
        self.assertEqual(report["snapshot"]["error"], "script_missing:day_snapshot.py")
        self.assertEqual(report["notes"]["error"], "script_missing:notes.py")

    def test_shell_wrapper_runs_the_sibling_canary(self) -> None:
        text = (CANARY.parent / "apple-readonly-canary.sh").read_text(encoding="utf-8")
        self.assertIn('exec "$PYTHON" "$HERE/apple-readonly-canary.py"', text)
        self.assertNotIn("$ROOT/scripts/agents/", text)
        self.assertNotIn(".venv", text)


if __name__ == "__main__":
    unittest.main()
