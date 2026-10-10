"""Guard active authoring entry points against retired output/depth instructions."""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / ".claude/agents"


class AuthoringEntrypointContractTests(unittest.TestCase):
    def text(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_all_changed_agents_preserve_identity_and_tool_grants(self):
        expected = {
            "validate-build": "Bash, Read, Grep",
            "conceptual-synthesis": "Bash, Read, Glob, Grep, Write, Edit",
            "procedural-synthesis": "Bash, Read, Glob, Grep, Write, Edit",
        }
        for name, tools in expected.items():
            with self.subTest(agent=name):
                text = (AGENTS / (name + ".md")).read_text(encoding="utf-8")
                self.assertIn("name: " + name + "\n", text)
                self.assertIn("tools: " + tools + "\n", text)
                self.assertIn("effort: xhigh\n", text)

    def test_active_entrypoints_read_shared_standards(self):
        for path in (".claude/agents/validate-build.md", ".claude/agents/conceptual-synthesis.md",
                     ".claude/agents/procedural-synthesis.md", ".claude/commands/goal.md"):
            with self.subTest(path=path):
                text = self.text(path)
                self.assertIn("docs/design/structured-reading-standard.md", text)
                self.assertIn("docs/design/digestible-teaching-standard.md", text)
                self.assertIn("Study_Guide.docx", text)
                self.assertIn("explicit user request", " ".join(text.split()))

    def test_no_active_four_document_default(self):
        for path in (".claude/agents/validate-build.md", ".claude/commands/goal.md"):
            text = self.text(path)
            self.assertNotIn("study_guide workbook revision assessment", text)
            self.assertNotIn("build all four", text.lower())
            self.assertIn("uv run --locked python aion.py course build <slug>", text)

    def test_conceptual_teaching_does_not_force_fixed_compression(self):
        text = self.text(".claude/agents/conceptual-synthesis.md")
        self.assertIn("Do not impose a fixed source-length percentage", text)
        self.assertNotIn("~25%", text)
        self.assertNotIn("1-2 plain lines", text)
        self.assertIn("conditions", text)
        self.assertIn("answer_explanation", text)
        self.assertIn("answer_example", text)

    def test_procedural_sources_keep_solutions_inside_guide(self):
        paths = [AGENTS / "procedural-synthesis.md",
                 ROOT.parent / "skills/course-factory/references/playbook-math-statistics.md"]
        for path in paths:
            with self.subTest(path=path):
                text = path.read_text(encoding="utf-8")
                self.assertIn("Study_Guide.docx", text)
                self.assertIn("without a forced ladder", text)
                self.assertNotIn("renders in `Worked_Examples.docx`", text)
                self.assertIn("format: code", text)
                self.assertIn("explicit user request", " ".join(text.split()))

    def test_audit_only_and_existing_build_do_not_resynthesise(self):
        text = self.text(".claude/commands/goal.md")
        self.assertIn("`audit-only` is read-only", text)
        self.assertIn("Do not bootstrap, transcribe, enrich", text)
        self.assertIn("Do not automatically", text)
        self.assertIn("re-synthesise", text)
        self.assertIn("Build/review does not register sources", text)

    def test_mac_handoff_covers_full_checks_and_safety(self):
        text = self.text("docs/release/MAC-READABILITY-HANDOFF.md")
        for required in ("--reproduce --all-courses --office", "git merge --ff-only",
                         "git status --porcelain", "git merge-base --is-ancestor",
                         "--force-with-lease=", "check-report.json", "GitHub Actions",
                         "not an all-course release approval", "every final page",
                         "PR #49", "Mac run"):
            self.assertIn(required, text)
        self.assertIn("MAC-READABILITY-HANDOFF.md", self.text("CLAUDE.md"))

    def test_mac_shell_examples_parse(self):
        import shutil
        bash = shutil.which("bash")
        if bash is None:
            self.skipTest("Bash unavailable; shell examples were not syntax-checked")
        text = self.text("docs/release/MAC-READABILITY-HANDOFF.md")
        blocks = re.findall(r"```bash\n(.*?)\n```", text, flags=re.S)
        self.assertEqual(len(blocks), 3)
        for index, block in enumerate(blocks):
            with self.subTest(block=index):
                # Bytes, not text=True: Windows text mode turns \n into \r\n on the pipe, and
                # bash then reads `in\r` and reports a syntax error the document does not have.
                # 60 s: a cold WSL bash (the Windows bash.exe launcher) took over 10 s to start.
                run = subprocess.run([bash, "-n"], input=block.encode("utf-8"),
                                     capture_output=True, timeout=60)
                self.assertEqual(run.returncode, 0, run.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
