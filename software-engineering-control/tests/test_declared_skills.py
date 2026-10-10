"""Installed skill folders and the app manifest must agree.

The app ships ``skills/<skill>`` (maintained here),
``github-public-skills/<skill>`` (third-party, each with LICENSE/UPSTREAM.md) and
``setup/session-folders`` (the shared folder skill, vendored identically into every app)
and declares every one in ``app.json``. These tests fail when a skill is
malformed, when a folder is not declared or a declared one is missing, or when
an installed skill shadows a reference card in the drift-gated library.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_SKILL = 'skills/software-engineering-control'
TREES = ('skills', 'github-public-skills', 'setup')


def shipped_skills() -> list[str]:
    found = []
    for tree in TREES:
        root = ROOT / tree
        if root.is_dir():
            found += [f'{tree}/{p.name}' for p in sorted(root.iterdir(), key=lambda p: p.name) if p.is_dir()]
    return found


class SkillTrees(unittest.TestCase):
    def test_every_skill_has_skill_md(self):
        for rel in shipped_skills():
            self.assertTrue((ROOT / rel / 'SKILL.md').is_file(), f'{rel} has no SKILL.md')

    def test_skill_folder_names_are_unique(self):
        names = [Path(rel).name for rel in shipped_skills()]
        self.assertEqual(len(names), len(set(names)), names)

    def test_installed_skills_are_not_in_the_drift_gated_library(self):
        # library/agent-system/skills must stay a subset of the Apple kit
        # (tools/check_agent_system_drift.py); installed skills live outside it,
        # and must not share a name with one of its reference cards.
        cards = {p.name for p in (ROOT / 'library/agent-system/skills').iterdir() if p.is_dir()}
        for rel in shipped_skills():
            self.assertNotIn(Path(rel).name, cards, f'{rel} duplicates a library skill card name')


class Manifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((ROOT / 'app.json').read_text(encoding='utf-8'))

    def test_manifest_declares_exactly_the_shipped_skills(self):
        others = [rel for rel in shipped_skills() if rel != APP_SKILL]
        self.assertEqual(self.manifest['skills'], [APP_SKILL, *others])

    def test_every_declared_skill_path_exists(self):
        for rel in self.manifest['skills']:
            path = (ROOT / rel).resolve()
            self.assertTrue(path.is_relative_to(ROOT.resolve()), f'{rel} escapes the app root')
            self.assertTrue((path / 'SKILL.md').is_file(), f'declared skill {rel} does not exist')


if __name__ == '__main__':
    unittest.main()
