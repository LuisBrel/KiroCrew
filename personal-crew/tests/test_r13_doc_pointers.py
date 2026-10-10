"""Round 13 bug sweep: pointers and claims that had drifted from the code.

Source-only checks; the one shell run uses a missing interpreter on purpose, so
nothing is executed beyond the wrapper itself.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


class PointerTests(unittest.TestCase):
    def test_briefing_bootstrap_is_named_by_its_current_file(self) -> None:
        self.assertTrue((ROOT / "skills" / "briefing" / "scripts" / "app_paths.py").is_file())
        for rel in ("AGENTS.md", "lib/README.md", "lib/agent-core/README.md"):
            with self.subTest(doc=rel):
                body = text(rel)
                self.assertIn("app_paths.py", body)
                self.assertNotIn("agents_root.py", body)

    def test_protocol_router_points_at_the_radar_in_this_app(self) -> None:
        body = " ".join(text("skills/personal-protocol/SKILL.md").split())
        self.assertIn("`crons/protocol_research_radar.py`", body)
        self.assertNotIn("cron in the agents repository", body)
        self.assertTrue((ROOT / "crons" / "protocol_research_radar.py").is_file())

    def test_seed_does_not_name_a_wrapper_that_is_not_here(self) -> None:
        body = text("lib/agent-core/core/seed.py")
        self.assertNotIn("the CLI wrapper lives in", body)
        self.assertFalse((ROOT / "lib" / "agent-core" / "scripts" / "seed.py").exists())


class SafetyClaimTests(unittest.TestCase):
    def test_readme_does_not_claim_every_write_previews(self) -> None:
        body = " ".join(text("README.md").split())
        self.assertNotIn("Every write previews unless", body)
        self.assertIn("Write-path gates", body)
        gates = text("skills/google-workspace/SKILL.md")
        gated, immediate = gates.split("The following CLI commands write immediately", 1)
        # R13-Q-D1 (round 14): `drive share --user` and attendee writes moved to the gated list
        self.assertIn("`drive share --user`", gated.split("## Write-path gates", 1)[1])
        self.assertNotIn("share --user", immediate.split("\n## ", 1)[0])
        self.assertIn("`drive share --user`, `cal create --attendees`", body)
        self.assertNotIn("`drive share --user`, `cal create` with attendees, `tasks add`) run at once", body)
        app = json.loads(text("app.json"))
        claim = next(h for h in app["highlights"] if h.startswith("Writes are gated"))
        self.assertIn("drive share --user", claim.split("while its other writes", 1)[0])
        self.assertNotIn("drive share --user", claim.split("while its other writes", 1)[1])


class CanaryWrapperTests(unittest.TestCase):
    SH = ROOT / "skills" / "apple" / "scripts" / "apple-readonly-canary.sh"

    def test_no_machine_specific_interpreter_path(self) -> None:
        body = self.SH.read_text(encoding="utf-8")
        self.assertNotIn("/opt/", body)
        self.assertNotIn("anaconda", body)

    def test_a_missing_interpreter_stops_with_a_clear_error(self) -> None:
        # Same rule as test_moved_crons.bash(): Git Bash on Windows (WSL's bash cannot
        # read a Windows path), the PATH bash elsewhere.
        if os.name == "nt":
            git_bash = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"
            bash = str(git_bash) if git_bash.is_file() else None
        else:
            bash = shutil.which("bash")
        if not bash:
            self.skipTest("no bash on this host")
        env = dict(os.environ, PYTHON="/nonexistent/python3")
        result = subprocess.run([bash, str(self.SH)], capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('"error": "python_missing"', result.stdout)


if __name__ == "__main__":
    unittest.main()
