"""Bundled personal-protocol and voice-brief: manifest paths, the sealed checksum list, the import alias."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
PROTOCOL = ROOT / "personal-protocol"
ENGINE = PROTOCOL / "lifeos-engine"
# Entry count of lifeos-engine/MANIFEST.sha256 when the tree moved here (2026-09-30).
SEALED_ENTRIES = 684


def _clean_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in {"AGENTS_ROOT", "PROTOCOL_REPO", "PROTOCOL_ROOT", "PYTHONPATH"}}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


class NewManifestPathTests(unittest.TestCase):
    def test_new_skills_are_declared_and_exist(self) -> None:
        for value in ("skills/personal-protocol", "skills/voice-brief"):
            self.assertIn(value, MANIFEST["skills"])
            self.assertTrue((ROOT / value / "SKILL.md").is_file(), value)

    def test_router_skill_points_at_the_bundled_tree(self) -> None:
        text = (ROOT / "skills" / "personal-protocol" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("../../personal-protocol/", text)
        for relative in ("protocol/RETIREMENT_STATUS_20260925.md", "protocol/CURRENT_STATUS.md",
                         "lifeos-engine/CURRENT_STATUS.md", "lifeos-engine/PROJECT_CHECKPOINT.md",
                         "lifeos-engine/scripts/preflight.py", "knowledge/README.md"):
            self.assertIn(relative.split("/")[-1], text, relative)
            self.assertTrue((PROTOCOL / relative).is_file(), relative)

    def test_bundled_tree_layout(self) -> None:
        for relative in ("README.md", "protocol", "lifeos-engine", "knowledge", "releases"):
            self.assertTrue((PROTOCOL / relative).exists(), relative)

    def test_voice_brief_names_the_script_it_needs(self) -> None:
        # The gatherer is copied in by hand on the Mac (or not at all);
        # tests/test_voice_brief.py covers the launcher that stops without it.
        text = (ROOT / "skills" / "voice-brief" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("scripts/voice_brief.py", text)
        self.assertNotIn("~/.kiro/crew/workspace/tools/voice_brief.py", text)
        home = ROOT / "skills" / "voice-brief" / "scripts"
        self.assertEqual([p for p in ROOT.rglob("voice_brief.py") if p.parent != home], [])


class SealedEngineTests(unittest.TestCase):
    def test_checksum_list_verifies(self) -> None:
        entries, bad = 0, []
        for line in (ENGINE / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, relative = line.split("  ", 1)
            entries += 1
            path = ENGINE.joinpath(*relative.split("/"))
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                bad.append(relative)
        self.assertEqual(entries, SEALED_ENTRIES)
        self.assertEqual(bad, [])


class ImportAliasTests(unittest.TestCase):
    def test_personal_protocol_imports_resolve_from_the_app_root(self) -> None:
        code = ("import pathlib, personal.protocol.runtime.protocol_gate as g; "
                "print(pathlib.Path(g.__file__).resolve())")
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, env=_clean_env(),
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(result.stdout.strip()),
                         (PROTOCOL / "protocol" / "runtime" / "protocol_gate.py").resolve())

    def test_runtime_discovers_this_app_as_its_repository_root(self) -> None:
        code = ("from personal.protocol.runtime.protocol_runtime_paths import repository_root, protocol_root; "
                "print(repository_root()); print(protocol_root())")
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, env=_clean_env(),
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        repo, protocol = (Path(line) for line in result.stdout.split("\n")[:2])
        self.assertEqual(repo, ROOT.resolve())
        self.assertEqual(protocol, (PROTOCOL / "protocol").resolve())


if __name__ == "__main__":
    unittest.main()
