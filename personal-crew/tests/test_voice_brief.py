"""voice-brief: it needs scripts/voice_brief.py and stops with a clear message without it."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "voice-brief"
LAUNCHER = SKILL / "scripts" / "run_voice_brief.py"


def launch(skill_dir: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(skill_dir / "scripts" / "run_voice_brief.py"), *args],
                          cwd=skill_dir, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)


class VoiceBriefTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.copy = Path(tmp.name) / "voice-brief"
        shutil.copytree(SKILL, self.copy, ignore=shutil.ignore_patterns("__pycache__", "voice_brief.py"))

    def test_skill_md_names_the_script_and_the_stop_rule(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("scripts/voice_brief.py", text)
        self.assertIn("python3 scripts/run_voice_brief.py", text)
        self.assertIn("The voice brief is unavailable", text)
        self.assertIn("Never compose a brief without it", text)
        self.assertNotIn("workspace/tools/voice_brief.py", text)

    def test_missing_gatherer_stops_with_a_clear_message(self) -> None:
        result = launch(self.copy, "--peek")
        self.assertEqual(result.returncode, 78)
        self.assertIn("The voice brief is unavailable", result.stdout)
        self.assertIn("scripts/voice_brief.py", result.stdout)

    def test_present_gatherer_runs_with_the_same_arguments(self) -> None:
        (self.copy / "scripts" / "voice_brief.py").write_text(
            "import sys\nprint('BRIEF', sys.argv[1:])\nsys.exit(0)\n", encoding="utf-8")
        result = launch(self.copy, "--chat", "chat-29", "--peek")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("BRIEF ['--chat', 'chat-29', '--peek']", result.stdout)


if __name__ == "__main__":
    unittest.main()
