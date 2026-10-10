"""Round 14 fixes in the crons and the README (scan of 2026-10-02). No launch, no network."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CRONS = ROOT / "crons"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RadarTests(unittest.TestCase):
    def setUp(self) -> None:
        self.radar = load(CRONS / "protocol_research_radar.py", "pc_radar_r14")

    def test_a_failure_keeps_stderr_after_partial_stdout(self) -> None:
        done = subprocess.CompletedProcess(["bash"], 1, stdout="scanned 3 sources\n", stderr="codex: pin mismatch\n")
        with mock.patch.object(self.radar.subprocess, "run", return_value=done):
            code, output = self.radar._run_scan()
        self.assertEqual(code, 1)
        self.assertIn("scanned 3 sources", output)
        self.assertIn("codex: pin mismatch", output)

    def test_keychain_stops_are_reported_as_blocked(self) -> None:
        for code in (3, 4):
            with self.subTest(exit=code), tempfile.TemporaryDirectory() as tmp:
                notes: list[str] = []
                ctx = mock.Mock()
                ctx.notify.side_effect = lambda text, *a, **k: notes.append(text)
                with mock.patch.object(self.radar, "_run_scan", return_value=(code, "keychain item missing")), \
                        mock.patch.object(self.radar, "RADAR_DIR", Path(tmp)):
                    self.radar.main(ctx)
                self.assertTrue(notes)
                self.assertIn("blocked (fail-closed): Keychain requirement unmet (exit %d)" % code, notes[0])


class TriageTests(unittest.TestCase):
    def test_a_full_page_of_unread_says_twenty_or_more(self) -> None:
        src = (CRONS / "google_workspace_triage.py").read_text(encoding="utf-8")
        self.assertIn("{'+' if inbox_count >= 20 else ''} unread", src)
        self.assertIn('"--max", "20"', src)  # the cap the "+" stands for


class ReadmeTests(unittest.TestCase):
    def test_readme_lists_every_agent_and_the_page(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        flat = " ".join(readme.split())
        self.assertNotIn("It has no UI, no backend", flat)
        app = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
        for agent in app["agents"]:
            with self.subTest(agent=agent):
                self.assertIn("`%s`" % agent, readme)
        for part in ("`ui/`", "`backend/`", "`setup/session-folders`"):
            with self.subTest(part=part):
                self.assertIn(part, readme)


if __name__ == "__main__":
    unittest.main()
