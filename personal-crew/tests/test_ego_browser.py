"""ego-browser in Personal Crew: vendor layout, the local router's rules, and its three tools.

Offline only: no browser, no Ego Lite and no network. Every call to the
ego-browser command is replaced by a mock.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
SKILL = ROOT / "vendor-skills" / "ego-browser"
ROUTER = SKILL / "SKILL.md"
VENDOR = SKILL / "references" / "vendor-SKILL.md"
MARKER = "personal-crew-local-router"


def load(name: str, skill_dir: Path = SKILL):
    path = skill_dir / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"pc_ego_{name}_{abs(hash(str(skill_dir)))}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def front_matter(text: str) -> dict[str, str]:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    out = {}
    for line in (match.group(1) if match else "").splitlines():
        key = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if key:
            out[key.group(1)] = key.group(2).strip().strip("\"'")
    return out


def run_main(func, *args, **kwargs) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = func(*args, **kwargs)
    return code, buf.getvalue()


class VendorLayoutTests(unittest.TestCase):
    def test_declared_once_and_only_under_vendor_skills(self) -> None:
        self.assertIn("vendor-skills/ego-browser", MANIFEST["skills"])
        self.assertFalse((ROOT / "skills" / "ego-browser").exists())
        self.assertFalse((ROOT / "github-public-skills" / "ego-browser").exists())
        folders = sorted(p.name for p in (ROOT / "vendor-skills").iterdir() if p.is_dir())
        declared = sorted(Path(v).name for v in MANIFEST["skills"] if v.startswith("vendor-skills/"))
        self.assertEqual(folders, declared)

    def test_upstream_records_the_vendor_copy_it_ships(self) -> None:
        upstream = (SKILL / "UPSTREAM.md").read_text(encoding="utf-8")
        for field in ("Upstream repository", "Pinned commit", "Licence (SPDX)", "## Local changes", "## Refreshing"):
            self.assertIn(field, upstream)
        self.assertIn(hashlib.sha256(VENDOR.read_bytes()).hexdigest(), upstream)

    def test_vendor_copy_is_vendor_text_not_a_router(self) -> None:
        text = VENDOR.read_text(encoding="utf-8")
        self.assertEqual(front_matter(text).get("name"), "ego-browser")
        self.assertNotIn(MARKER, text)

    def test_app_copy_is_a_real_folder(self) -> None:
        self.assertFalse(SKILL.is_symlink())
        self.assertFalse(ROUTER.is_symlink())

    def test_installer_writes_no_skill_folder(self) -> None:
        script = (SKILL / "scripts" / "install.sh").read_text(encoding="utf-8")
        for target in ("SKILL.md", "skills", ".kiro", "kirocrew", "personal-crew", ".claude", ".codex",
                       ".agents", ".local/share"):
            self.assertNotIn(target, script, target)
        self.assertIn('APP_PATH="/Applications/$APP_BUNDLE_NAME"', script)
        self.assertIn('USER_APP_PATH="$HOME/Applications/$APP_BUNDLE_NAME"', script)


class RouterTests(unittest.TestCase):
    TEXT = ROUTER.read_text(encoding="utf-8")

    def test_front_matter_and_size(self) -> None:
        meta = front_matter(self.TEXT)
        self.assertEqual(meta.get("name"), "ego-browser")
        self.assertIn("explicit, task-specific authorization", meta.get("description", ""))
        self.assertIn(MARKER, self.TEXT)
        self.assertLessEqual(len(ROUTER.read_bytes()), 8 * 1024)

    def test_every_path_the_router_names_exists(self) -> None:
        named = set(re.findall(r"(?<![\w/.-])((?:references|tools|scripts|learnings)/[\w./-]*)", self.TEXT))
        named |= {"UPSTREAM.md"} if "UPSTREAM.md" in self.TEXT else set()
        self.assertGreaterEqual(len(named), 9, named)
        missing = sorted(p for p in named if not (SKILL / p.rstrip("/.")).exists())
        self.assertEqual(missing, [])

    def test_safety_rules_are_present(self) -> None:
        for rule in (
            "python3 tools/preflight_ego_browser.py",
            "references/install.md",
            "explicit authorization for that site and that action",
            "Never print, log, save or return cookies, tokens, passwords",
            "Never type a password",
            "python3 tools/run_ego.py --helpers --timeout",
            "--idempotent --retries 2",
            "EGO_BROWSER_BIN",
            "## 8. LinkedIn",
            "Never call `ego-browser nodejs` without it",
            "at most 2 retries",
            "Never retry a submit, send, post",
            "End every script with a snapshot",
            "await task.finish({ keep: [] })",
            "references/clearing-state.md",
            "Profile-wide clears need the user's yes",
            "## 6. On error",
            "await task.handOff()",
            "tools/refresh_ego_browser.py",
        ):
            self.assertIn(rule, self.TEXT, rule)

    def test_shared_laya_executor_is_distinguished_from_selectors(self) -> None:
        common = (SKILL / "references" / "sites" / "common.md").read_text(encoding="utf-8")
        agent = json.loads((ROOT / "agents" / "personal-assistant.json").read_text(encoding="utf-8"))
        self.assertIn("laya.sh ego-read", self.TEXT)
        self.assertIn("run-loop` only select", self.TEXT)
        self.assertIn("laya.sh ego-read", common)
        self.assertIn("loopback-configured local summarizer", common)
        self.assertIn("never DOM", self.TEXT)
        self.assertIn("run-loop` is a selector, not a browser executor", agent["prompt"])
        self.assertIn("`mailctl.py` previews without `--confirm`", agent["prompt"])


class PreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load("preflight_ego_browser")
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.copies = Path(self.home.name) / "agent-skills"
        self.copies.mkdir()

    def run_pf(self, which, run=None, argv=(), platform="darwin", env=None):
        patches = [mock.patch.object(self.mod.shutil, "which", return_value=which),
                   mock.patch.object(self.mod.Path, "home", return_value=Path(self.home.name)),
                   mock.patch.object(self.mod.sys, "platform", platform),
                   mock.patch.object(self.mod, "OTHER_COPY_DIRS", (str(self.copies),)),
                   mock.patch.object(self.mod, "APP_BUNDLES", (str(Path(self.home.name) / "ego lite.app"),)),
                   mock.patch.dict(self.mod.os.environ, env or {}, clear=False)]
        if not env or self.mod.ENV_BIN not in env:
            patches.append(mock.patch.dict(self.mod.os.environ, {self.mod.ENV_BIN: ""}))
        if run is not None:
            patches.append(mock.patch.object(self.mod.subprocess, "run", side_effect=run))
        with contextlib.ExitStack() as stack:
            mocks = [stack.enter_context(p) for p in patches]
            code, out = run_main(self.mod.main, list(argv))
        return code, out, mocks

    def test_not_installed_stops_and_points_at_install_md(self) -> None:
        code, out, _ = self.run_pf(None, run=AssertionError("must not run"))
        self.assertEqual(code, 78)
        self.assertIn("references/install.md", out)

    def test_ready(self) -> None:
        done = subprocess.CompletedProcess([], 0, stdout="ego-browser ready\n", stderr="")
        code, out, mocks = self.run_pf("/fake/ego-browser", run=lambda *a, **k: done)
        self.assertEqual(code, 0, out)

    def test_connection_check_has_a_hard_timeout(self) -> None:
        seen = {}

        def slow(argv, **kwargs):
            seen.update(kwargs)
            raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

        code, out, _ = self.run_pf("/fake/ego-browser", run=slow)
        self.assertEqual(code, 75)
        self.assertLessEqual(seen["timeout"], 60)
        self.assertIn("open Ego Lite", out)

    def test_failed_connection_is_not_ready(self) -> None:
        bad = subprocess.CompletedProcess([], 1, stdout="", stderr="no browser\n")
        code, _out, _ = self.run_pf("/fake/ego-browser", run=lambda *a, **k: bad)
        self.assertEqual(code, 75)

    def test_overwritten_router_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "ego-browser"
            shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("__pycache__"))
            self.assertEqual(self.mod.router_problem(copy), "")
            shutil.copyfile(copy / "references" / "vendor-SKILL.md", copy / "SKILL.md")
            self.assertIn("router marker", self.mod.router_problem(copy))


class RunEgoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load("run_ego")

    def test_missing_binary(self) -> None:
        with mock.patch.object(self.mod, "locate_binary", return_value=("", "")), \
                mock.patch.object(self.mod.sys, "stdin", io.StringIO("console.log(1)")):
            code, out = run_main(self.mod.main, [])
        self.assertEqual(code, 78)
        self.assertIn("preflight", out)

    def test_cap_is_enforced(self) -> None:
        code, _ = run_main(self.mod.main, ["--timeout", "601"])
        self.assertEqual(code, 2)

    def test_timeout_kills_and_returns_124(self) -> None:
        proc = mock.Mock(pid=4242)
        proc.communicate.side_effect = [subprocess.TimeoutExpired(["ego-browser"], 5), ("", "")]
        with mock.patch.object(self.mod, "locate_binary", return_value=("/fake/ego-browser", "")), \
                mock.patch.object(self.mod.subprocess, "Popen", return_value=proc) as popen, \
                mock.patch.object(self.mod, "_kill_tree") as kill, \
                mock.patch.object(self.mod.sys, "stdin", io.StringIO("await new Promise(() => {})")):
            code, out = run_main(self.mod.main, ["--timeout", "5"])
        self.assertEqual(code, 124)
        self.assertIn("ego_timeout", out)
        kill.assert_called_once_with(proc)
        self.assertEqual(popen.call_args.args[0], ["/fake/ego-browser", "nodejs"])

    def test_script_goes_to_stdin_and_exit_code_passes_through(self) -> None:
        proc = mock.Mock(pid=1, returncode=3)
        proc.communicate.return_value = ("out\n", "")
        with mock.patch.object(self.mod, "locate_binary", return_value=("/fake/ego-browser", "")), \
                mock.patch.object(self.mod.subprocess, "Popen", return_value=proc), \
                mock.patch.object(self.mod.sys, "stdin", io.StringIO("console.log(2)")):
            code, _ = run_main(self.mod.main, [], clock=lambda: 0.0)
        self.assertEqual(code, 3)
        self.assertEqual(proc.communicate.call_args.args[0], "console.log(2)")
        self.assertEqual(proc.communicate.call_args.kwargs["timeout"], 120.0)


class RefreshTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.skill = Path(self.tmp.name) / "app" / "ego-browser"
        shutil.copytree(SKILL, self.skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.mod = load("refresh_ego_browser", self.skill)
        self.new = Path(self.tmp.name) / "upgraded" / "ego-browser"
        shutil.copytree(SKILL, self.new, ignore=shutil.ignore_patterns("__pycache__", "tools"))
        vendor = VENDOR.read_text(encoding="utf-8").replace('version: "2.2.1"', 'version: "2.3.0"')
        (self.new / "SKILL.md").write_bytes((vendor + "\nNew vendor paragraph.\n").encode("utf-8"))
        (self.new / "references" / "vendor-SKILL.md").unlink()
        (self.new / "UPSTREAM.md").unlink()
        (self.new / "references" / "api.md").write_bytes(b"# new api\n")
        (self.new / "learnings" / "new-site").mkdir()
        (self.new / "learnings" / "new-site" / "notes.md").write_bytes(b"new\n")
        (self.new / "learnings" / "google" / "notes" / "overview.md").unlink()

    def snapshot(self) -> dict[str, bytes]:
        return {p.relative_to(self.skill).as_posix(): p.read_bytes()
                for p in self.skill.rglob("*") if p.is_file() and "__pycache__" not in p.parts}

    def test_dry_run_writes_nothing_and_shows_the_diff(self) -> None:
        before = self.snapshot()
        code, out = run_main(self.mod.main, ["--from", str(self.new)], skill_dir=self.skill)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("+New vendor paragraph.", out)
        self.assertIn("DRY RUN", out)
        self.assertIn("2.2.1 -> 2.3.0", out)

    def test_apply_replaces_only_the_vendor_files(self) -> None:
        before = self.snapshot()
        code, out = run_main(self.mod.main, ["--from", str(self.new), "--apply"], skill_dir=self.skill)
        self.assertEqual(code, 0, out)
        after = self.snapshot()
        self.assertEqual(after["references/vendor-SKILL.md"], (self.new / "SKILL.md").read_bytes())
        self.assertEqual(after["references/api.md"], b"# new api\n")
        self.assertEqual(after["learnings/new-site/notes.md"], b"new\n")
        for kept in ("SKILL.md", "UPSTREAM.md", "tools/refresh_ego_browser.py",
                     "tools/preflight_ego_browser.py", "tools/run_ego.py"):
            self.assertEqual(after[kept], before[kept], kept)
        # Upstream dropped a file: reported, never deleted.
        self.assertIn("learnings/google/notes/overview.md", after)
        self.assertIn("no longer shipped", out)
        changed = {k for k in after if before.get(k) != after[k]}
        self.assertEqual(changed, {"references/vendor-SKILL.md", "references/api.md", "learnings/new-site/notes.md"})

    def test_refuses_a_router_a_wrong_skill_and_its_own_folder(self) -> None:
        before = self.snapshot()
        router_src = Path(self.tmp.name) / "router.md"
        router_src.write_bytes((self.skill / "SKILL.md").read_bytes())
        wrong = Path(self.tmp.name) / "wrong.md"
        wrong.write_bytes(b"---\nname: other\ndescription: x\n---\nbody\n")
        for source in (router_src, wrong, self.skill / "references" / "vendor-SKILL.md"):
            code, out = run_main(self.mod.main, ["--from", str(source), "--apply"], skill_dir=self.skill)
            self.assertEqual(code, 2, (source, out))
            self.assertIn("refused", out)
        self.assertEqual(self.snapshot(), before)


class PreflightLookupTests(unittest.TestCase):
    """Round 9: env var -> PATH -> ~/.local/bin, the OS gate, versions and other copies."""

    setUp = PreflightTests.setUp
    run_pf = PreflightTests.run_pf

    def fake_binary(self, name="ego-browser") -> Path:
        path = Path(self.home.name) / "bin" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    def ready(self):
        return lambda *a, **k: subprocess.CompletedProcess([], 0, stdout="ego-browser ready\n", stderr="")

    def test_env_var_wins_over_path(self) -> None:
        binary = self.fake_binary()
        seen = []
        code, out, _ = self.run_pf("/on/path/ego-browser", env={self.mod.ENV_BIN: str(binary)},
                                   run=lambda argv, **k: seen.append(argv[0]) or self.ready()(argv))
        self.assertEqual(code, 0, out)
        self.assertEqual(seen, [str(binary)])

    def test_unusable_env_var_is_loud_and_never_falls_through(self) -> None:
        code, out, mocks = self.run_pf("/on/path/ego-browser", env={self.mod.ENV_BIN: "/nowhere/ego-browser"},
                                       run=AssertionError("must not run"))
        self.assertEqual(code, 78)
        self.assertIn("EGO_BROWSER_BIN=/nowhere/ego-browser is not an executable file", out)
        mocks[0].assert_not_called()  # PATH is not consulted once the variable is set

    def test_path_then_local_bin(self) -> None:
        local = Path(self.home.name) / ".local" / "bin" / "ego-browser"
        local.parent.mkdir(parents=True)
        local.write_text("x", encoding="utf-8")
        local.chmod(0o755)
        self.assertEqual(self.run_pf("/on/path/ego-browser", run=self.ready())[0], 0)
        with mock.patch.object(self.mod.shutil, "which", return_value=None), \
                mock.patch.object(self.mod.Path, "home", return_value=Path(self.home.name)), \
                mock.patch.dict(self.mod.os.environ, {self.mod.ENV_BIN: ""}):
            self.assertEqual(self.mod.locate_binary(), (str(local), ""))

    def test_unsupported_os_without_a_command_stops_with_78(self) -> None:
        for platform in ("win32", "linux"):
            code, out, _ = self.run_pf(None, run=AssertionError("must not run"), platform=platform)
            self.assertEqual(code, 78, platform)
            self.assertIn("PREFLIGHT unsupported", out)
            self.assertIn("macOS only", out)
            self.assertIn("Appendix A", out)

    def test_a_command_found_on_another_os_is_used(self) -> None:
        code, out, _ = self.run_pf("/usr/local/bin/ego-browser", run=self.ready(), platform="linux")
        self.assertEqual(code, 0, out)

    def test_json_output_and_versions(self) -> None:
        plist = Path(self.home.name) / "ego lite.app" / "Contents" / "Info.plist"
        plist.parent.mkdir(parents=True)
        with plist.open("wb") as fh:
            self.mod.plistlib.dump({"CFBundleShortVersionString": "0.5.1.13"}, fh)
        code, out, _ = self.run_pf("/fake/ego-browser", run=self.ready(), argv=["--json"])
        data = json.loads(out)
        self.assertEqual((code, data["exit"], data["status"]), (0, 0, "ready"))
        self.assertEqual(data["app_version"], "0.5.1.13")
        self.assertEqual(data["vendor_version"], "2.2.1")

    def test_an_unmanaged_copy_blocks_and_a_newer_vendor_names_the_refresh(self) -> None:
        stale = self.copies / "ego-browser"
        stale.mkdir()
        (stale / "SKILL.md").write_text('---\nname: ego-browser\nmetadata:\n  version: "2.3.0"\n---\n',
                                        encoding="utf-8")
        code, out, _ = self.run_pf(
            "/fake/ego-browser",
            run=AssertionError("must not start the browser while a bypass copy exists"),
        )
        self.assertEqual(code, 78, out)
        self.assertIn("PREFLIGHT not-usable", out)
        self.assertIn("can bypass this router", out)
        self.assertIn(f"WARN second ego-browser copy at {stale}", out)
        self.assertIn(f"refresh_ego_browser.py --from {stale}", out)

    def test_our_own_folder_is_not_a_second_copy(self) -> None:
        entry = self.copies / "ego-browser"
        entry.mkdir()
        self.assertEqual(self.mod.other_copies(skill_dir=entry, dirs=[str(self.copies)]), [])

    def test_only_canonical_router_alias_is_managed(self) -> None:
        managed = Path(self.home.name) / ".kiro/crew/apps/personal-crew/vendor-skills/ego-browser"
        managed.mkdir(parents=True)
        (managed / "SKILL.md").write_text(self.mod.ROUTER_MARKER, encoding="utf-8")
        entry = self.copies / "ego-browser"
        entry.symlink_to(managed, target_is_directory=True)
        with mock.patch.object(self.mod.Path, "home", return_value=Path(self.home.name)):
            self.assertEqual(self.mod.other_copies(skill_dir=self.copies / "ours", dirs=[str(self.copies)]), [])
            entry.unlink()
            other = self.copies / "other-router"
            other.mkdir()
            (other / "SKILL.md").write_text(self.mod.ROUTER_MARKER, encoding="utf-8")
            entry.symlink_to(other, target_is_directory=True)
            found = self.mod.other_copies(skill_dir=self.copies / "ours", dirs=[str(self.copies)])
            self.assertEqual(len(found), 1)
            self.assertTrue(found[0]["router"])

    def test_vendor_content_drift_is_detected_without_version_change(self) -> None:
        vendor = Path(self.home.name) / "vendor.md"
        local = Path(self.home.name) / "shared"
        (local / "references").mkdir(parents=True)
        content = '---\nname: ego-browser\nmetadata:\n  version: "2.2.1"\n---\n'
        vendor.write_text(content + "old", encoding="utf-8")
        (local / "references/vendor-SKILL.md").write_text(content + "old", encoding="utf-8")
        self.assertEqual(self.mod.vendor_drift(local, vendor), [])
        vendor.write_text(content + "changed", encoding="utf-8")
        self.assertIn("differs", self.mod.vendor_drift(local, vendor)[0])

    def test_missing_vendor_skill_reports_that_drift_was_not_checked(self) -> None:
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            warnings = self.mod.vendor_drift(root / "shared", root / "missing" / "SKILL.md")
        self.assertEqual(len(warnings), 1)
        self.assertIn("drift could not be checked", warnings[0])

    def test_vendor_reference_and_learning_drift_is_detected(self) -> None:
        vendor_root = Path(self.home.name) / "vendor"
        shared = Path(self.home.name) / "shared"
        (vendor_root / "references").mkdir(parents=True)
        (vendor_root / "learnings").mkdir()
        (shared / "references").mkdir(parents=True)
        (shared / "learnings").mkdir()
        (vendor_root / "SKILL.md").write_text("same")
        (shared / "references/vendor-SKILL.md").write_text("same")
        (vendor_root / "references/api.md").write_text("api v2")
        (shared / "references/api.md").write_text("api v1")
        (vendor_root / "learnings/new.md").write_text("new recipe")
        warning = self.mod.vendor_drift(shared, vendor_root / "SKILL.md")[0]
        self.assertIn("references/api.md", warning)
        self.assertIn("learnings/new.md", warning)
        (shared / "references/api.md").write_text("api v2")
        (shared / "learnings/new.md").write_text("new recipe")
        self.assertEqual(self.mod.vendor_drift(shared, vendor_root / "SKILL.md"), [])
        (vendor_root / "learnings/new.md").unlink()
        warning = self.mod.vendor_drift(shared, vendor_root / "SKILL.md")[0]
        self.assertIn("learnings/new.md (removed upstream)", warning)
        self.assertTrue((shared / "learnings/new.md").exists())

    def test_version_compare(self) -> None:
        key = self.mod.version_key
        self.assertGreater(key("2.10.0"), key("2.9.9"))
        self.assertEqual(key(""), ())

    def test_linkedin_records_are_reported_and_old_locations_warned(self) -> None:
        # macOS temp dirs are symlinked (/var -> /private/var) and the module resolves
        # the paths it reports, so the expectation has to be resolved too.
        app = (Path(self.home.name) / "app").resolve()
        skill = app / "vendor-skills" / "ego-browser"
        skill.mkdir(parents=True)
        (app / "app.json").write_text("{}", encoding="utf-8")
        old = app / "skills" / "linkedin" / "state"
        old.mkdir(parents=True)
        with mock.patch.dict(self.mod.os.environ, {"LINKEDIN_DESK_STATE": ""}):
            self.assertEqual(self.mod.linkedin_records(skill), (str(app / "data" / "linkedin"), []))
            (old / "posts.jsonl").write_text("{}\n", encoding="utf-8")
            root, warns = self.mod.linkedin_records(skill)
        self.assertEqual(root, str(app / "data" / "linkedin"))
        self.assertEqual(len(warns), 1)
        self.assertIn(f"LinkedIn records still at {old}", warns[0])
        self.assertIn("Do not delete them", warns[0])
        code, out, _ = self.run_pf("/fake/ego-browser", run=self.ready(), argv=["--json"])
        self.assertTrue(json.loads(out)["linkedin_records"].endswith(str(Path("data") / "linkedin")))


class RunEgoRetryTests(unittest.TestCase):
    """Round 9: bounded retry with backoff on transient errors only, one budget, JSON errors."""

    def setUp(self) -> None:
        self.mod = load("run_ego")

    def go(self, argv, results, script="console.log(1)", clock=None):
        procs = []
        for code, out, err in results:
            proc = mock.Mock(pid=7, returncode=code)
            if code == "timeout":
                proc.communicate.side_effect = [subprocess.TimeoutExpired(["ego-browser"], 1), ("", "")]
            else:
                proc.communicate.return_value = (out, err)
            procs.append(proc)
        sleeps = []
        with mock.patch.object(self.mod, "locate_binary", return_value=("/fake/ego-browser", "")), \
                mock.patch.object(self.mod.subprocess, "Popen", side_effect=procs) as popen, \
                mock.patch.object(self.mod, "_kill_tree"), \
                mock.patch.object(self.mod.sys, "stdin", io.StringIO(script)):
            code, out = run_main(self.mod.main, argv, sleep=sleeps.append, clock=clock or (lambda: 0.0))
        return code, out, popen, sleeps

    def last_json(self, out):
        line = [ln for ln in out.splitlines() if ln.startswith("run_ego: {")][-1]
        return json.loads(line[len("run_ego: "):])

    def test_transient_error_is_retried_with_backoff_when_idempotent(self) -> None:
        code, out, popen, sleeps = self.go(["--idempotent", "--retries", "2"],
                                            [(1, "", "Error: connect ECONNREFUSED 127.0.0.1\n"), (0, "ok\n", "")])
        self.assertEqual(code, 0, out)
        self.assertEqual(popen.call_count, 2)
        self.assertEqual(sleeps, [2.0])
        self.assertIn("retry 1/2 after ECONNREFUSED", out)

    def test_retries_need_idempotent(self) -> None:
        code, out, popen, _ = self.go(["--retries", "1"], [])
        self.assertEqual(code, 2)
        self.assertEqual(self.last_json(out)["code"], "bad_args")
        popen.assert_not_called()

    def test_retries_are_capped(self) -> None:
        code, out, popen, _ = self.go(["--idempotent", "--retries", "3"], [])
        self.assertEqual(code, 2)
        popen.assert_not_called()

    def test_a_script_error_is_never_retried(self) -> None:
        code, out, popen, sleeps = self.go(["--idempotent", "--retries", "2"],
                                            [(3, "", "TypeError: page.click is not a function\n")])
        self.assertEqual(code, 3)
        self.assertEqual(popen.call_count, 1)
        self.assertEqual(sleeps, [])
        self.assertEqual(self.last_json(out), {"attempts": 1, "code": "script_failed", "exit": 3})

    def test_retries_exhausted_exit_75_with_doubling_backoff(self) -> None:
        down = (1, "", "Error: read ECONNRESET\n")
        code, out, popen, sleeps = self.go(["--idempotent", "--retries", "2"], [down, down, down])
        self.assertEqual(code, 75)
        self.assertEqual(popen.call_count, 3)
        self.assertEqual(sleeps, [2.0, 4.0])
        data = self.last_json(out)
        self.assertEqual((data["code"], data["attempts"], data["error"]), ("ego_transient", 3, "ECONNRESET"))

    def test_without_retries_a_transient_error_reports_once(self) -> None:
        code, out, popen, _ = self.go([], [(1, "", "socket hang up\n")])
        self.assertEqual((code, popen.call_count), (75, 1))

    def test_a_timeout_is_never_retried(self) -> None:
        code, out, popen, _ = self.go(["--idempotent", "--retries", "2"], [("timeout", "", "")])
        self.assertEqual(code, 124)
        self.assertEqual(popen.call_count, 1)
        self.assertEqual(self.last_json(out)["code"], "ego_timeout")

    def test_all_attempts_share_one_budget(self) -> None:
        ticks = iter([0.0, 0.0, 200.0, 200.0, 200.0])
        code, out, popen, _ = self.go(["--idempotent", "--retries", "2", "--timeout", "120"],
                                       [(1, "", "ECONNREFUSED\n"), (0, "", "")], clock=lambda: next(ticks))
        self.assertEqual(code, 124)
        self.assertEqual(popen.call_count, 1)

    def test_helpers_prelude_defines_reuse_or_goto(self) -> None:
        code, _out, _popen, _ = self.go(["--helpers"], [(0, "", "")], script="await reuseOrGoto(page, 'https://x.test/')")
        self.assertEqual(code, 0)
        self.assertTrue(self.mod.HELPERS.startswith("// run_ego.py --helpers"))
        self.assertIn("async function reuseOrGoto(page, url, options = {})", self.mod.HELPERS)
        # Idempotent reuse: navigate only when the Page is elsewhere.
        self.assertIn("if ((await page.url()) === want) return { reused: true, url: want };", self.mod.HELPERS)

    def test_move_lease_is_inherited_by_browser_client(self) -> None:
        with tempfile.TemporaryFile() as lease, mock.patch.dict(os.environ, {"PERSONAL_CREW_YOUTUBE_LEASE_FD": str(lease.fileno())}):
            code, out, popen, _ = self.go([], [(0, "ok\n", "")])
            self.assertEqual(code, 0, out)
            self.assertEqual(popen.call_args.kwargs["pass_fds"], (lease.fileno(),))

    def test_helpers_are_sent_before_the_script(self) -> None:
        proc = mock.Mock(pid=1, returncode=0)
        proc.communicate.return_value = ("", "")
        with mock.patch.object(self.mod, "locate_binary", return_value=("/fake/ego-browser", "")), \
                mock.patch.object(self.mod.subprocess, "Popen", return_value=proc), \
                mock.patch.object(self.mod.sys, "stdin", io.StringIO("console.log(3)")):
            run_main(self.mod.main, ["--helpers"], clock=lambda: 0.0)
        sent = proc.communicate.call_args.args[0]
        self.assertTrue(sent.startswith(self.mod.HELPERS))
        self.assertTrue(sent.endswith("console.log(3)"))

    def test_unusable_env_var_is_reported(self) -> None:
        with mock.patch.object(self.mod, "locate_binary", return_value=("", "EGO_BROWSER_BIN=/x is not an executable file")), \
                mock.patch.object(self.mod.sys, "stdin", io.StringIO("console.log(1)")):
            code, out = run_main(self.mod.main, [])
        self.assertEqual(code, 78)
        self.assertIn("EGO_BROWSER_BIN=/x", self.last_json(out)["detail"])


class RefreshProtectionTests(unittest.TestCase):
    """Round 9: a refresh never writes references/linkedin/, tools/ or state/."""

    setUp = RefreshTests.setUp
    snapshot = RefreshTests.snapshot

    def test_vendor_copies_of_local_paths_are_ignored(self) -> None:
        for rel in ("references/linkedin/desk.md", "tools/linkedin/state.py", "state/posts.jsonl"):
            (self.new / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.new / rel).write_bytes(b"vendor wrote this\n")
        (self.skill / "state").mkdir(exist_ok=True)
        (self.skill / "state" / "posts.jsonl").write_bytes(b"{}\n")
        before = self.snapshot()
        code, out = run_main(self.mod.main, ["--from", str(self.new), "--apply"], skill_dir=self.skill)
        self.assertEqual(code, 0, out)
        after = self.snapshot()
        for rel in ("references/linkedin/desk.md", "tools/linkedin/state.py", "state/posts.jsonl"):
            self.assertEqual(after[rel], before[rel], rel)

    def test_a_planned_write_to_a_protected_path_is_refused_before_writing(self) -> None:
        (self.new / "references" / "linkedin").mkdir(parents=True, exist_ok=True)
        (self.new / "references" / "linkedin" / "desk.md").write_bytes(b"vendor\n")
        before = self.snapshot()
        with mock.patch.object(self.mod, "VENDOR_FILES", self.mod.VENDOR_FILES + ("references/linkedin/desk.md",)):
            code, out = run_main(self.mod.main, ["--from", str(self.new), "--apply"], skill_dir=self.skill)
        self.assertEqual(code, 1, out)
        self.assertIn("refused to write protected paths: references/linkedin/desk.md", out)
        self.assertEqual(self.snapshot(), before)

    def test_is_protected(self) -> None:
        for rel in ("SKILL.md", "UPSTREAM.md", "tools/run_ego.py", "references/linkedin/voice.md",
                    "references/linkedin/templates/post-brief.md", "state/posts.jsonl"):
            self.assertTrue(self.mod.is_protected(rel), rel)
        for rel in ("references/api.md", "references/vendor-SKILL.md", "learnings/x/notes.md",
                    "references/linkedin-notes.md", "scripts/install.sh"):
            self.assertFalse(self.mod.is_protected(rel), rel)

    def test_digest_covers_the_linkedin_desk(self) -> None:
        digest = self.mod.protected_digest(self.skill)
        self.assertIn("references/linkedin/desk.md", digest)
        self.assertIn("tools/linkedin/lint_post.py", digest)

    def make_app(self) -> Path:
        """Make the temp copy look installed: <tmp>/app.json and <tmp>/data/linkedin beside vendor-skills/."""
        app = self.skill.parents[1]
        (app / "app.json").write_text('{"name": "personal-crew"}', encoding="utf-8")
        records = app / "data" / "linkedin"
        records.mkdir(parents=True)
        (records / "posts.jsonl").write_bytes(b'{"type": "post"}\n')
        return records

    def test_records_are_user_data_and_survive_a_refresh(self) -> None:
        records = self.make_app()
        with mock.patch.dict(self.mod.os.environ, {"LINKEDIN_DESK_STATE": ""}):
            self.assertEqual(self.mod.records_root(self.skill), records.resolve())
            code, out = run_main(self.mod.main, ["--from", str(self.new), "--apply"], skill_dir=self.skill)
        self.assertEqual(code, 0, out)
        self.assertEqual((records / "posts.jsonl").read_bytes(), b'{"type": "post"}\n')

    def test_a_write_into_the_records_folder_is_refused(self) -> None:
        # LINKEDIN_DESK_STATE pointed (by mistake) at a vendor-owned folder of this skill.
        before = self.snapshot()
        with mock.patch.dict(self.mod.os.environ, {"LINKEDIN_DESK_STATE": str(self.skill / "references")}):
            code, out = run_main(self.mod.main, ["--from", str(self.new), "--apply"], skill_dir=self.skill)
        self.assertEqual(code, 1, out)
        self.assertIn("refused to write protected paths", out)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
