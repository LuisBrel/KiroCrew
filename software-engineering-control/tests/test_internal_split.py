"""The host-only internal/ folder stays behind on export, and nothing shipped depends on it."""
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
URI = re.compile(r"skill://~/\.kiro/crew/skills/software-engineering-control/([^/]+)/SKILL\.md$")


def _tool():
    spec = importlib.util.spec_from_file_location("export_app", APP / "tools" / "export_app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class InternalSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = _tool()
        cls.manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
        cls.agents = {Path(rel).stem: json.loads((APP / rel).read_text(encoding="utf-8"))
                      for rel in cls.manifest["agents"]}

    def test_nothing_shipped_points_into_internal(self):
        self.assertNotIn("internal", json.dumps(self.manifest["skills"]))
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([u for u in spec["resources"] if "internal" in u], [])
        for rel in self.manifest["skills"]:
            for path in sorted((APP / rel).rglob("*.md")):
                with self.subTest(file=path.relative_to(APP).as_posix()):
                    self.assertNotIn("internal/", path.read_text(encoding="utf-8"))

    def test_shippable_tree_names_no_host_detail(self):
        self.assertEqual(self.tool.scan_tree(APP, self.tool.load_patterns(APP)), [])

    def test_export_leaves_internal_behind(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "app"
            self.assertEqual(self.tool.export(out, APP), 0)
            self.assertTrue((out / "app.json").is_file())
            self.assertFalse((out / "internal").exists())
            self.assertEqual(list(out.rglob("__pycache__")), [])

    def test_exported_copy_passes_its_own_checks(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / APP.name
            self.assertEqual(self.tool.export(out, APP), 0)
            for tool in ("tools/validate_kit.py", "tools/check_agent_system_drift.py"):
                with self.subTest(tool=tool):
                    proc = subprocess.run([sys.executable, "-B", tool], cwd=out, capture_output=True,
                                          text=True, timeout=120)
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_zip_holds_the_app_folder_without_internal(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "app.zip"
            self.assertEqual(self.tool.export_zip(out, APP), 0)
            names = zipfile.ZipFile(out).namelist()
            self.assertIn(f"{APP.name}/app.json", names)
            self.assertTrue(all(n.startswith(f"{APP.name}/") for n in names))
            self.assertFalse([n for n in names if f"{APP.name}/internal/" in n or "__pycache__" in n])
            self.assertEqual(self.tool.export_zip(out, APP), 2)  # never overwrites

    def test_scan_catches_a_home_path_and_a_host_word(self):  # negative control
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp)
            (app / "internal").mkdir()
            (app / "internal" / "leak-terms.txt").write_text("# host words\nZEBRA-HOST-42\n", encoding="utf-8")
            (app / "internal" / "notes.md").write_text("ZEBRA-HOST-42 may appear here\n", encoding="utf-8")
            (app / "skills").mkdir()
            home = "C:" + "\\" + "Users" + "\\" + "someone"
            (app / "skills" / "a.md").write_text(f"see {home}\\x\n", encoding="utf-8")
            (app / "skills" / "b.md").write_text("ZEBRA-HOST-42\n", encoding="utf-8")
            found = self.tool.scan_tree(app, self.tool.load_patterns(app))
            self.assertEqual(sorted(f[0] for f in found), ["skills/a.md", "skills/b.md"])

    def test_coding_lessons_load_wherever_brel_skill_does(self):
        self.assertIn("skills/coding-lessons", self.manifest["skills"])

    def test_approved_lessons_ship_in_coding_lessons(self):
        text = (APP / "skills" / "coding-lessons" / "SKILL.md").read_text(encoding="utf-8")
        for trigger in ("use the operator's own identity", "busy shared main",
                        "mutation tests against a shared tree", "os.kill(pid, 0)",
                        "Git for Windows' bash.exe", "known memory runaway",
                        "comparing a full-suite run with a baseline"):
            with self.subTest(trigger=trigger):
                self.assertIn(trigger, text)
        lessons = [l for l in text.splitlines() if l.startswith("- When ")]
        self.assertGreaterEqual(len(lessons), 12)
        for line in lessons:
            with self.subTest(line=line[:60]):
                self.assertIn("Not:", line)
        for name, spec in self.agents.items():
            loaded = {m.group(1) for m in map(URI.match, spec["resources"]) if m}
            with self.subTest(agent=name):
                self.assertEqual("brel-skill" in loaded, "coding-lessons" in loaded)

    def test_shipped_text_names_no_chat_round_or_issue_id(self):  # C-wiring F2, F11
        patterns = [re.compile(p) for p in (r"\bchat-\d{3,}\b", r"KiroCrew #\d+", r"\b_cc_recovery\b",
                                            r"(?i)\bpersonal[- ]crew\b")]
        for path in self.tool.shippable_files(APP):
            if path.suffix not in (".md", ".py", ".json", ".yaml", ".txt") or "migration" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            for pattern in patterns:
                with self.subTest(file=path.relative_to(APP).as_posix(), pattern=pattern.pattern):
                    self.assertIsNone(pattern.search(text))

    def test_no_shipped_skill_points_at_an_app_that_is_not_here(self):  # C-wiring F10
        self.assertFalse((APP / "skills" / "security-review" / "references" / "sloplib-quarantine-engine.md").exists())
        self.assertNotIn("sloplib", (APP / "skills" / "security-review" / "SKILL.md").read_text(encoding="utf-8"))

    @unittest.skipUnless((APP / "internal" / "leak-terms.txt").is_file(), "host-only file; not in an export")
    def test_leak_terms_catch_chat_ids_issue_numbers_and_the_absent_app(self):  # C-wiring F11
        patterns = self.tool.load_patterns(APP)
        for sample in ("see chat-" + "1323 for it", "KiroCrew " + "#6509", "lost in _cc" + "_recovery.py",
                       "the Personal " + "Crew lib", "personal" + "-crew lib"):
            with self.subTest(sample=sample):
                self.assertTrue(self.tool.scan_text(sample, patterns), sample)


if __name__ == "__main__":
    unittest.main()
