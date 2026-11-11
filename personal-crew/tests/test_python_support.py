"""Syntax support: the app claims Python 3.11+, so 3.11 must be able to compile it.

Python 3.12 accepted PEP 701 (quotes and backslashes inside f-string expressions).
Two renderers used it, so on a 3.11 runtime they failed with a SyntaxError before
any code ran - while every other check was green.
"""

from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("skills", "lib", "backend", "crons", "scripts")


def interpreter(name: str) -> str | None:
    return shutil.which(name)


class ThreeElevenCompileTests(unittest.TestCase):
    def test_the_app_compiles_under_python_3_11(self) -> None:
        py = interpreter("python3.11")
        if not py:
            self.skipTest("python3.11 is not installed on this host")
        proc = subprocess.run([py, "-m", "compileall", "-q", *TREES], cwd=ROOT,
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertNotIn("Error compiling", proc.stdout + proc.stderr)


class VersionGuardTests(unittest.TestCase):
    def test_the_two_clis_explain_an_old_interpreter(self) -> None:
        for rel, name in (("skills/trip-planner/scripts/trip.py", "trip.py"),
                          ("skills/household-finance/scripts/finance.py", "finance.py")):
            with self.subTest(file=rel):
                text = (ROOT / rel).read_text()
                self.assertIn("sys.version_info < (3, 11)", text)
                self.assertIn('needs Python 3.11 or newer', text)
                self.assertIn(name, text)


if __name__ == "__main__":
    unittest.main()
