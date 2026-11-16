"""The LinkedIn desk inside ego-browser: one owner, resolvable paths, 2.0.0 call names, records in data/.

Offline only: no browser, no Ego Lite, no network, no LinkedIn. The linter and the
state store run as local subprocesses against temp folders or the shipped fixtures.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
SKILL = ROOT / "vendor-skills" / "ego-browser"
ROUTER = SKILL / "SKILL.md"
DESK = SKILL / "references" / "linkedin"
TOOLS = SKILL / "tools" / "linkedin"
API = SKILL / "references" / "api.md"
SEALED = ROOT / "personal-protocol"
RETIRED_CALLS = re.compile(
    r"\b(openOrReuseTab|snapshotText|typeText|fillInput|captureScreenshot|waitForElement|useOrCreateTaskSpace"
    r"|cliLog|gotoAndWait|completeTaskSpace|closeTaskSpace|ensureRealTab)\b"
    r"|(?<![\w.])(js|cdp|wait)\(")
CALL = re.compile(r"\b((?:page|task)(?:\.(?:mouse|keyboard))?\.[A-Za-z]\w*)\s*\(")
ENTRY = re.compile(r"(?<![\w.])(taskSpace|listTaskSpaces|claimTaskSpace|takeOverTaskSpace|profiles)\s*\(")
LOCAL_HELPERS = {"reuseOrGoto"}


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def linkedin_texts():
    """(label, text) for every LinkedIn document an agent reads: the router's section 8 and the desk."""
    router = ROUTER.read_text(encoding="utf-8")
    yield "SKILL.md#8", router[router.index("## 8. LinkedIn"):router.index("## References")]
    for path in sorted(DESK.rglob("*.md")):
        yield path.relative_to(SKILL).as_posix(), path.read_text(encoding="utf-8")


def api_names() -> set[str]:
    names = set()
    for cell in re.findall(r"^\| `([^`]+)`", API.read_text(encoding="utf-8"), re.M):
        call = re.sub(r"^await\s+", "", cell)
        match = re.match(r"([A-Za-z][\w.]*)", call)
        if match:
            names.add(match.group(1))
    return names


def run(argv, cwd=SKILL, env_extra=None, timeout=120):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("LINKEDIN_DESK_STATE", None)
    env.update(env_extra or {})
    return subprocess.run([sys.executable, "-B", *argv], cwd=cwd, env=env, capture_output=True,
                          text=True, timeout=timeout)


class OneOwnerTests(unittest.TestCase):
    def test_linkedin_is_no_longer_a_skill(self) -> None:
        self.assertFalse((ROOT / "skills" / "linkedin").exists())
        self.assertNotIn("skills/linkedin", MANIFEST["skills"])
        self.assertIn("vendor-skills/ego-browser", MANIFEST["skills"])
        owners = 0
        for value in MANIFEST["agents"]:
            agent = json.loads((ROOT / value).read_text(encoding="utf-8"))
            self.assertNotIn("linkedin", agent["skills"])
            if agent["name"] == "personal-crew-conductor":
                # The front desk does no LinkedIn work: it hands it to the assistant and
                # touches LinkedIn only as the linkedin.voice parameter through configure.py.
                self.assertIn("LinkedIn posts belong to the personal-assistant agent", agent["prompt"])
                self.assertIn("Posting safety is read-only", agent["prompt"])
                continue
            if agent["name"] == "finance-analyst":
                # Finance may use the app-owned browser adapter for an explicitly
                # approved future bill read, but it does not own LinkedIn work and its
                # private interpretation stays on the pinned local model.
                self.assertIn("ego-browser", agent.get("skills", []))
                self.assertIn("External access is off by default", agent["prompt"])
                self.assertIn("qwen::qwen3.8-27b-solstice-oq4e", agent["prompt"])
                self.assertIn("Never fall back", agent["prompt"])
                continue
            if agent["name"] == "travel-agent":
                # Travel uses the browser adapter's read-only site packs but does
                # not own LinkedIn work.
                self.assertIn("ego-browser", agent.get("skills", []))
                self.assertNotIn("every LinkedIn task", agent["prompt"])
                continue
            if agent["name"] == "life-os":
                # Life OS is Luis's daily operating conductor and does not own LinkedIn work.
                continue
            owners += 1
            self.assertIn("ego-browser", agent["skills"])
            self.assertIn("every LinkedIn task", agent["prompt"])
        self.assertGreaterEqual(owners, 1)

    def test_no_second_linkedin_skill_anywhere_in_the_app(self) -> None:
        name = re.compile(r'(?m)^name:\s*"?[\w-]*linkedin', re.I)
        owners = [p for p in ROOT.rglob("SKILL.md") if SEALED not in p.parents
                  and name.search(p.read_text(encoding="utf-8", errors="replace"))]
        self.assertEqual(owners, [])

    def test_router_routes_linkedin_and_keeps_the_safety_rules(self) -> None:
        text = ROUTER.read_text(encoding="utf-8")
        description = re.search(r'^description: "(.*)"$', text, re.M).group(1)
        self.assertIn("LinkedIn", description)
        self.assertLess(len(description), 1024)
        section = text[text.index("## 8. LinkedIn"):]
        for rule in ("references/linkedin/desk.md", "references/linkedin/browser-ops.md",
                     "needs the\n  user's yes on that exact text or form", "await task.handOff()",
                     "Never send connection requests or DMs, never scrape profiles or feeds",
                     "LINKEDIN_DESK_STATE", "data/linkedin/", "Appendix A"):
            self.assertIn(rule, section, rule)

    def test_browser_ops_keeps_the_hard_rules(self) -> None:
        text = (DESK / "browser-ops.md").read_text(encoding="utf-8")
        for rule in ("**This skill installs nothing.**", "**Never handle credentials.**",
                     "No connection requests or DMs from this skill at all.",
                     "**Luis clicks the irreversible button by default.**",
                     "stops before its final submit", "https://www.linkedin.com/legal/user-agreement",
                     "https://www.linkedin.com/help/linkedin/answer/a1341387",
                     "LinkedIn publishes no numeric safe rate", "**Hard stop trigger.**",
                     "Do not click Post a second time", "### 1.2a ego-browser (Ego Lite)"):
            self.assertIn(rule, text, rule)

    def test_html_template_is_merged_not_kept(self) -> None:
        self.assertFalse((DESK / "html-template.md").exists())
        self.assertIn("this replaces the retired `html-template.md`", (DESK / "browser-ops.md").read_text(encoding="utf-8"))


class PathTests(unittest.TestCase):
    NAMED = re.compile(r"(?<![\w/.-])((?:references|tools|scripts|learnings)/[\w./<>-]*[\w/])")

    def test_every_skill_path_the_desk_names_exists(self) -> None:
        missing, seen = [], set()
        files = [(p, p.read_text(encoding="utf-8")) for p in sorted(DESK.rglob("*")) if p.is_file()]
        files += [(p, p.read_text(encoding="utf-8")) for p in sorted(TOOLS.glob("*.py"))]
        for path, text in files:
            for name in self.NAMED.findall(text):
                if "<" in name:
                    continue
                seen.add(name)
                if not (SKILL / name.rstrip("/.")).exists():
                    missing.append(f"{path.relative_to(SKILL)} -> {name}")
        self.assertGreater(len(seen), 15)
        self.assertEqual(missing, [])

    def test_no_stale_layout_paths(self) -> None:
        stale = re.compile(r"assets/templates|assets/fixtures|skills/linkedin/(?!state)|scripts/(lint_post|state|rich_copy)\.py"
                           r"|references/html-template\.md|(?<![\w./-])state/")
        offenders = []
        for path in [*DESK.rglob("*.md"), *TOOLS.glob("*.py"), ROUTER]:
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if stale.search(line):
                    offenders.append(f"{path.relative_to(SKILL)}:{n}: {line.strip()[:100]}")
        self.assertEqual(offenders, [])


class VerbMapTests(unittest.TestCase):
    """E-D6: every ego-browser call the LinkedIn section names exists in references/api.md (2.0.0)."""

    def test_api_md_parses(self) -> None:
        names = api_names()
        for expected in ("taskSpace", "page.goto", "page.snapshot", "page.keyboard.paste", "page.mouse.wheel",
                         "task.finish", "task.handOff", "takeOverTaskSpace", "page.evaluate"):
            self.assertIn(expected, names)

    def test_every_named_call_exists_in_api_md(self) -> None:
        names, used, unknown = api_names(), set(), []
        sources = list(linkedin_texts())
        sources.append(("run_ego.HELPERS", load(SKILL / "tools" / "run_ego.py", "pc_ego_run_ego_verbs").HELPERS))
        for label, text in sources:
            for call in CALL.findall(text) + ENTRY.findall(text):
                used.add(call)
                if call not in names:
                    unknown.append(f"{label}: {call}")
        self.assertGreaterEqual(len(used), 12, used)
        self.assertEqual(unknown, [])

    def test_local_helpers_are_defined(self) -> None:
        helpers = load(SKILL / "tools" / "run_ego.py", "pc_ego_run_ego_helpers").HELPERS
        for name in LOCAL_HELPERS:
            self.assertIn(f"async function {name}(", helpers)
        for label, text in linkedin_texts():
            for name in re.findall(r"(?<![\w.])([a-z]\w*)\(page", text):
                self.assertIn(name, LOCAL_HELPERS, f"{label}: {name}")

    def test_no_pre_2_0_helper_is_used(self) -> None:
        offenders = []
        for label, text in linkedin_texts():
            for n, line in enumerate(text.splitlines(), 1):
                if RETIRED_CALLS.search(line) and "pre-2.0" not in line:
                    offenders.append(f"{label}:{n}: {line.strip()[:100]}")
        self.assertEqual(offenders, [])

    def test_timeouts_are_milliseconds(self) -> None:
        for label, text in linkedin_texts():
            for value in re.findall(r"timeout:\s*([\d_]+)", text):
                if label == "references/linkedin/browser-ops.md" and value == "20":
                    continue  # the "timeout: 20 means 20 ms" warning itself
                self.assertGreaterEqual(int(value.replace("_", "")), 1000, f"{label}: timeout {value}")


class RecordsTests(unittest.TestCase):
    """Steering 2026-10-01: the records are user data in the app's data/linkedin/, which an app update keeps."""

    def setUp(self) -> None:
        self.paths = load(TOOLS / "desk_paths.py", "pc_desk_paths")

    def test_default_records_folder_is_under_the_apps_data(self) -> None:
        default = self.paths.DEFAULT_ROOT
        self.assertEqual(default, ROOT.resolve() / "data" / "linkedin")
        default.relative_to(ROOT.resolve() / "data")
        with self.assertRaises(ValueError):
            default.relative_to(SKILL.resolve())
        with mock.patch.dict(os.environ, {"LINKEDIN_DESK_STATE": ""}):
            self.assertEqual(self.paths.state_root(), default)

    def test_state_py_resolves_the_same_folder(self) -> None:
        proc = run([str(TOOLS / "state.py"), "where"])
        first = proc.stdout.splitlines()[0]
        self.assertEqual(first, "state root: " + str(ROOT.resolve() / "data" / "linkedin"))
        self.assertIn("resolved from: default <app>/data/linkedin", proc.stdout)

    def test_env_override_and_no_app_fails_loudly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = run([str(TOOLS / "state.py"), "where"], env_extra={"LINKEDIN_DESK_STATE": tmp})
            self.assertEqual(proc.stdout.splitlines()[0], "state root: " + os.path.abspath(tmp))
            skill = Path(tmp) / "nowhere" / "vendor-skills" / "ego-browser"
            with self.assertRaisesRegex(self.paths.StateRootError, "no app.json"):
                self.paths.state_root(env={}, skill_root=skill)

    def test_init_uses_the_moved_template_and_never_touches_the_real_folder(self) -> None:
        real_existed = self.paths.DEFAULT_ROOT.exists()
        with tempfile.TemporaryDirectory() as tmp:
            proc = run([str(TOOLS / "state.py"), "init", "--root", tmp])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual((Path(tmp) / "voice-profile.md").read_bytes(),
                             (DESK / "templates" / "voice-profile.md").read_bytes())
            self.assertEqual((Path(tmp) / ".gitignore").read_text(encoding="utf-8").strip().splitlines()[-1], "*")
        self.assertEqual(self.paths.DEFAULT_ROOT.exists(), real_existed)

    def test_state_self_test_passes(self) -> None:
        proc = run([str(TOOLS / "state.py"), "self-test"])
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:])
        self.assertIn("RESULT: PASS", proc.stdout)


class LinterTests(unittest.TestCase):
    def test_fixtures(self) -> None:
        clean = run([str(TOOLS / "lint_post.py"), "references/linkedin/fixtures/clean-post.txt"])
        slop = run([str(TOOLS / "lint_post.py"), "references/linkedin/fixtures/slop-post.txt"])
        self.assertEqual(clean.returncode, 0, clean.stdout)
        self.assertEqual(slop.returncode, 1, slop.stdout)
        self.assertIn("ERROR", slop.stdout)

    def test_linter_self_test_passes(self) -> None:
        proc = run([str(TOOLS / "lint_post.py"), "--self-test"])
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:])

    def test_markup_is_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "d.txt"
            draft.write_text("Hi **bold** x\n", encoding="utf-8")
            proc = run([str(TOOLS / "lint_post.py"), str(draft)])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("FMT001", proc.stdout)


class OneFormatterTests(unittest.TestCase):
    """rich_copy.py was merged into format_post.py: one formatter, no Quill write path."""

    def test_rich_copy_is_retired(self) -> None:
        self.assertFalse((TOOLS / "rich_copy.py").exists())
        self.assertTrue((TOOLS / "format_post.py").is_file())
        for label, text in linkedin_texts():
            for line in text.splitlines():
                if "rich_copy" in line:
                    self.assertIn("retired", line, label)
            self.assertNotIn("setContents(new Delta", text, label)


if __name__ == "__main__":
    unittest.main()
