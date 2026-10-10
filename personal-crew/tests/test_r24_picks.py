"""Round 24 written picks R14-X1-D1..D3: the radar's Codex pin fails closed, the LinkedIn
state store is as strict as its docs, and the three doc-vs-doc conflicts are settled.

Offline only. The radar runs stop at the pin guard (a fake Python, a fake Codex and, where a
hash is needed, a fake `shasum` on PATH), so no Keychain, engine or network call is reached.
The LinkedIn checks run `state.py` as a subprocess against temp roots.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RADAR_BIN = ROOT / "crons" / "protocol-research-breakthrough-radar" / "bin"
RUN_SCAN = RADAR_BIN / "run-scan.sh"
RADAR_README = ROOT / "crons" / "protocol-research-breakthrough-radar" / "README.md"
UNSET_MESSAGE = "Codex executable pin PROTOCOL_CODEX_EXECUTABLE_SHA256 is not set"


def bash() -> str | None:
    if os.name == "nt":
        git_bash = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"
        return str(git_bash) if git_bash.is_file() else None
    return shutil.which("bash")


def script(path: Path, body: str) -> Path:
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


class RadarCodexPinTests(unittest.TestCase):
    """R14-X1-D1: no pin means no run (exit 78), never trust-on-first-use."""

    def launch(self, pin: str | None) -> tuple[subprocess.CompletedProcess, Path]:
        sh = bash()
        if sh is None:
            self.skipTest("no bash on this host")
        tmp = Path(tempfile.mkdtemp(prefix="pc-r24-radar-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        fake_bin = tmp / "bin"
        fake_bin.mkdir()
        # A Python that "imports" cryptography and jsonschema, a Codex, and a shasum that
        # prints a fixed digest: enough to reach the pin guard and nothing past it.
        python = script(tmp / "fake-python", "exit 0\n")
        codex = script(tmp / "codex", "exit 0\n")
        script(fake_bin / "shasum", ': > "$(dirname "$0")/shasum-called"\n'
                                    'printf "%s  %s\\n" "' + "0" * 64 + '" "$3"\n')
        env = dict(os.environ, HOME=str(tmp), USER="radar-test",
                   PATH=fake_bin.as_posix() + os.pathsep + os.environ.get("PATH", ""))
        for name in ("AGENTS_ROOT", "AGENTS_REPO_ROOT", "PROTOCOL_RADAR_DEPLOYMENT_CONFIG",
                     "PROTOCOL_CODEX_EXECUTABLE_SHA256"):
            env.pop(name, None)
        env.update(PROTOCOL_RADAR_PYTHON=python.as_posix(), PROTOCOL_CODEX_EXECUTABLE=codex.as_posix(),
                   LIFEOS_DATA_DIR=(tmp / "state").as_posix(),
                   LIFEOS_RESEARCH_EXPORT_ROOT=(tmp / "exports").as_posix())
        if pin is not None:
            env["PROTOCOL_CODEX_EXECUTABLE_SHA256"] = pin
        done = subprocess.run([sh, RUN_SCAN.as_posix()], env=env, capture_output=True, text=True,
                              timeout=60)
        return done, tmp

    def test_unset_pin_exits_78_and_names_the_profile_script(self) -> None:
        done, tmp = self.launch(None)
        self.assertEqual(done.returncode, 78, done.stderr)
        self.assertIn(UNSET_MESSAGE, done.stderr)
        self.assertIn("bin/codex-machine-profile.sh", done.stderr)
        self.assertFalse((tmp / "bin" / "shasum-called").exists(), "hashed the found codex without a pin")
        self.assertFalse((tmp / "state").exists())

    def test_empty_pin_is_the_same_as_unset(self) -> None:
        done, tmp = self.launch("")
        self.assertEqual(done.returncode, 78, done.stderr)
        self.assertIn(UNSET_MESSAGE, done.stderr)
        self.assertFalse((tmp / "bin" / "shasum-called").exists())
        self.assertFalse((tmp / "state").exists())

    def test_wrong_pin_still_exits_78_on_the_hash_check(self) -> None:
        done, tmp = self.launch("f" * 64)
        self.assertEqual(done.returncode, 78, done.stderr)
        self.assertIn("Codex executable hash does not match the local reviewed pin", done.stderr)
        self.assertNotIn(UNSET_MESSAGE, done.stderr)
        self.assertTrue((tmp / "bin" / "shasum-called").exists())
        self.assertFalse((tmp / "state").exists())

    def test_launcher_no_longer_exports_the_found_hash(self) -> None:
        text = RUN_SCAN.read_text(encoding="utf-8")
        self.assertNotIn('export PROTOCOL_CODEX_EXECUTABLE_SHA256="$CODEX_BIN_SHA256"', text)
        self.assertEqual(text.count(UNSET_MESSAGE), 1)
        following = text.split(UNSET_MESSAGE, 1)[1].split("\n", 2)[1]
        self.assertEqual(following.strip(), "exit 78")
        # The pin is checked before the hash is taken, so no shasum runs without one.
        self.assertLess(text.index(UNSET_MESSAGE), text.index('CODEX_BIN_SHA256="$(shasum'))

    def test_readme_says_the_launcher_needs_the_pin(self) -> None:
        text = " ".join(RADAR_README.read_text(encoding="utf-8").split())
        self.assertIn("`bin/run-scan.sh` exits 78 until `PROTOCOL_CODEX_EXECUTABLE_SHA256` is set", text)
        self.assertIn("`bin/codex-machine-profile.sh`", text)


EGO = ROOT / "vendor-skills" / "ego-browser"
DESK = EGO / "references" / "linkedin"
STATE_PY = EGO / "tools" / "linkedin" / "state.py"
_spec = importlib.util.spec_from_file_location("pc_r24_state_py", STATE_PY)
STATE = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = STATE
_spec.loader.exec_module(STATE)


def doc(name: str) -> str:
    return (DESK / name).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


class StoreCase(unittest.TestCase):
    """A fresh state root per test; every call is a real `state.py` subprocess."""

    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="pc-r24-linkedin-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.assertEqual(self.state("init").returncode, 0)
        self.count = 0

    def state(self, *argv: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.pop("LINKEDIN_DESK_STATE", None)
        return subprocess.run([sys.executable, "-B", str(STATE_PY), argv[0], "--root", self.root, *argv[1:]],
                              env=env, capture_output=True, text=True, timeout=120)

    def post(self, archetype: int, hook_pattern: str) -> str:
        n = self.count
        self.count += 1
        slug = "2026-06-%02d-r24-post-%d" % (n + 1, n)
        done = self.state("add-post", "--now", "2026-06-%02dT09:00:00Z" % (n + 1), "--slug", slug,
                          "--archetype", str(archetype), "--subject", "subject-%d" % n,
                          "--url", "https://example.com/%d" % n, "--thesis", "t", "--char-count", "1200",
                          "--hook-pattern", hook_pattern, "--approved")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return slug

    def corrections(self) -> list[dict]:
        path = Path(self.root) / "corrections.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        return [json.loads(line) for line in lines if line.strip()]


class PositiveSignalDebtTests(StoreCase):
    """R14-X1-D2: discovery.md -- if none of the last 3 posts is #7 or #8, the next one must be."""

    def test_none_of_the_last_3_fails_even_with_a_7_four_back(self) -> None:
        for arch in (7, 1, 2, 3):
            self.post(arch, "number_first")
        done = self.state("rotation-check")
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("[FAIL] none of the last 3 posts is #7 (Quiet Release) or #8 (Correction).", done.stdout)
        self.assertIn("RESULT: FAIL (positive-quota)", done.stdout)
        self.assertIn("recommended next archetype: 7 The Quiet Release", done.stdout)

    def test_a_7_in_the_last_3_passes(self) -> None:
        for arch in (1, 7, 2, 3):
            self.post(arch, "number_first")
        done = self.state("rotation-check")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("[PASS] >=1 of last 3 posts is #7/#8 (found: #7)", done.stdout)


class HookReuseTests(StoreCase):
    """R14-X1-D2: review-cadence.md -- no hook pattern reused within 5 posts; 2 of the last 5 is flagged."""

    FILLERS = ("number_first", "price_comparison", "quote_from_source", "line_reference", "spec_contradiction")

    def check(self, pattern: str | None) -> subprocess.CompletedProcess:
        argv = ["saturation-check", "--subject", "zzz", "--now", "2026-07-30"]
        return self.state(*argv, *(["--hook-pattern", pattern] if pattern else []))

    def test_a_pattern_five_posts_back_is_blocked(self) -> None:
        self.post(1, "license_clause")
        for pattern in self.FILLERS[:4]:
            self.post(1 if pattern != "price_comparison" else 2, pattern)
        done = self.check("license_clause")
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("[FAIL] hook pattern license_clause already used in the last 5 posts", done.stdout)

    def test_a_pattern_six_posts_back_passes(self) -> None:
        self.post(1, "license_clause")
        for n, pattern in enumerate(self.FILLERS):
            self.post(1 + n % 2, pattern)
        done = self.check("license_clause")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("[PASS] hook pattern license_clause unused in the last 5 posts", done.stdout)

    def test_two_of_the_last_5_is_flagged(self) -> None:
        for arch, pattern in ((1, "price_comparison"), (2, "number_first"), (1, "quote_from_source"),
                              (2, "number_first"), (1, "line_reference")):
            self.post(arch, pattern)
        done = self.check(None)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("[WARN] number_first used 2 of the last 5.", done.stdout)
        self.assertNotIn("[WARN] price_comparison", done.stdout)


class DeleteNeedsApprovalTests(StoreCase):
    """R14-X1-D2: state-schema.md 8a -- `delete` requires the user's explicit approval (Gate 4)."""

    def correction(self, *extra: str) -> subprocess.CompletedProcess:
        slug = self.post(1, "number_first")
        return self.state("add-correction", "--now", "2026-07-01T09:00:00Z", "--slug", slug,
                          "--wrong", "named the wrong team", "--correct", "team B did it", *extra)

    def test_harmful_delete_without_approval_is_refused_and_writes_nothing(self) -> None:
        done = self.correction("--severity", "harmful", "--remedy", "delete")
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertIn("REFUSED: no correction record written.", done.stdout)
        self.assertIn("Gate 4", done.stdout)
        self.assertIn("--approved", done.stdout)
        self.assertEqual(self.corrections(), [])

    def test_any_delete_needs_approval(self) -> None:
        done = self.correction("--severity", "minor", "--remedy", "delete")
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertEqual(self.corrections(), [])

    def test_approved_delete_is_recorded_as_approved(self) -> None:
        done = self.correction("--severity", "harmful", "--remedy", "delete", "--approved",
                               "--approved-by", "luis")
        self.assertEqual(done.returncode, 0, done.stdout)
        [record] = self.corrections()
        self.assertEqual((record["remedy"], record["approved"], record["approved_by"]), ("delete", True, "luis"))
        self.assertNotIn("does not need Gate 4", done.stdout)
        self.assertEqual(self.state("validate").returncode, 0)

    def test_harmful_next_step_asks_for_the_delete_approval(self) -> None:
        done = self.correction("--severity", "harmful", "--remedy", "new_post")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertNotIn("does not need Gate 4", done.stdout)
        self.assertIn("ask the user to approve deleting the post now", flat(done.stdout))
        [record] = self.corrections()
        self.assertIs(record["approved"], False)

    def test_other_remedies_still_need_no_flag(self) -> None:
        done = self.correction("--severity", "number", "--remedy", "thread_reply")
        self.assertEqual(done.returncode, 0, done.stdout)


class ConfigDefaultPostTests(StoreCase):
    """R14-X1-D3: a post-anatomy H4 (config default) hook can be recorded under its own id."""

    def test_add_post_accepts_config_default_and_validate_passes(self) -> None:
        self.post(1, "config_default")
        done = self.state("validate")
        self.assertEqual(done.returncode, 0, done.stdout)


class DocsMatchTheToolTests(unittest.TestCase):
    """The docs that described the looser tool now state the tightened limits."""

    def test_constants(self) -> None:
        self.assertEqual((STATE.POSITIVE_WINDOW, STATE.HOOK_PATTERN_WINDOW, STATE.HOOK_PATTERN_WARN_COUNT),
                         (3, 5, 2))

    def test_state_schema_9a_rows(self) -> None:
        text = doc("state-schema.md")
        self.assertIn("| Hook pattern | Same `hook_pattern` in the last **5** posts → blocked | None. Rewrite the hook. |",
                      text)
        self.assertIn("| Archetype balance | None of archetype 7 or 8 in the last 3 posts → the next post must be "
                      "7 or 8 | None. |", text)

    def test_no_window_of_four_is_left_for_the_7_or_8_rule(self) -> None:
        for name in ("discovery.md", "review-cadence.md", "templates/idea-pitch.md", "state-schema.md"):
            text = flat(doc(name))
            for stale in ("7 or 8 in the last 4", "7 or 8 in the last four", "last four posts contain no 7",
                          "7-or-8 in last four", "of the last 4 posts were #7 or #8"):
                self.assertFalse(stale in text, "%s: %s" % (name, stale))

    def test_no_doc_lets_the_agent_delete_before_approval(self) -> None:
        for path in sorted(DESK.rglob("*.md")):
            text = flat(path.read_text(encoding="utf-8"))
            for loose in ("do not wait for approval", "act before the user approves", "(except `harmful`",
                          "does not need Gate 4"):
                self.assertFalse(loose in text, "%s: %s" % (path.name, loose))
        rung = [line for line in doc("engagement.md").splitlines() if line.startswith("| d | `harmful`")]
        self.assertEqual(len(rung), 1)
        self.assertIn("--remedy delete --approved", rung[0])


class DocConflictTests(unittest.TestCase):
    """R14-X1-D3: dated slugs; `config_default` is a hook id; severity `number` -> `thread_reply`."""

    def test_config_default_is_a_hook_pattern_and_9b_lists_exactly_the_tool_ids(self) -> None:
        self.assertIn("config_default", STATE.HOOK_PATTERNS)
        text = doc("state-schema.md")
        block = text.split("### 9b. `hook_pattern` values (controlled vocabulary)", 1)[1].split("Pick the", 1)[0]
        self.assertEqual(re.findall(r"`([a-z_]+)`", block), list(STATE.HOOK_PATTERNS))

    def test_every_post_anatomy_hook_names_its_id(self) -> None:
        heads = re.findall(r"^### Pattern (H\d) — .*$", doc("post-anatomy.md"), re.M)
        ids = dict(re.findall(r"^### Pattern (H\d) — .*\(`([a-z_]+)`\)$", doc("post-anatomy.md"), re.M))
        self.assertEqual(heads, ["H%d" % n for n in range(1, 9)])
        self.assertEqual(sorted(ids), heads)
        self.assertEqual(ids["H4"], "config_default")
        self.assertTrue(set(ids.values()) <= set(STATE.HOOK_PATTERNS), ids)
        self.assertFalse("has no id yet" in flat(doc("review-cadence.md")))

    def test_slugs_are_dated_everywhere(self) -> None:
        for name in ("state-schema.md", "post-anatomy.md", "research-protocol.md", "templates/post-brief.md"):
            self.assertIn("YYYY-MM-DD-<kebab-subject>", doc(name), name)
        for path in sorted(DESK.rglob("*.md")):
            text = flat(path.read_text(encoding="utf-8"))
            for stale in ("never in the slug", "3-6 words, no date", "append `-2`, not a date"):
                self.assertFalse(stale in text, "%s: %s" % (path.name, stale))

    def test_post_anatomy_slug_check_accepts_a_dated_slug_only(self) -> None:
        section = doc("post-anatomy.md").split("## 7. Slug rules", 1)[1]
        command = section.split("```bash\n", 1)[1].split("\n```", 1)[0].strip()
        self.assertTrue(command.startswith('python -c "') and command.endswith('"'), command)
        code = command[len('python -c "'):-1]
        good = re.findall(r"^\| Archetype \d example \| .* \| `([^`]+)` \|$", section, re.M)
        self.assertEqual(len(good), 4)
        for slug, expected in [(s, "OK") for s in good] + [("corvid-mini-cache-pricing", "BAD"),
                                                         ("2026-07-27-Corvid_Mini", "BAD")]:
            done = subprocess.run([sys.executable, "-c", code.replace("<slug>", slug)], capture_output=True,
                                  text=True, timeout=60)
            self.assertEqual(done.stdout.strip(), expected, slug)
            if expected == "OK":
                self.assertIsNotNone(STATE.SLUG_RE.match(slug), slug)

    def test_number_severity_is_a_thread_reply_in_both_docs(self) -> None:
        rungs = dict(re.findall(r"^\| [a-d] \| `([a-z]+)` \| .*? \| `([a-z_]+)` \|", doc("engagement.md"), re.M))
        self.assertEqual(rungs, {"minor": "thread_reply", "number": "thread_reply", "thesis": "new_post",
                                 "harmful": "delete"})
        schema = dict(re.findall(r"^\| `([a-z]+)` \| [^|]+ \| `([a-z_]+)`", doc("state-schema.md"), re.M))
        self.assertEqual(schema["number"], "thread_reply")
        for path in sorted(DESK.rglob("*.md")):
            text = flat(path.read_text(encoding="utf-8"))
            for stale in ("--severity number --remedy first_comment", "severity=number remedy=first_comment",
                          "`severity=number`, `remedy=first_comment`"):
                self.assertFalse(stale in text, "%s: %s" % (path.name, stale))


if __name__ == "__main__":
    unittest.main()
