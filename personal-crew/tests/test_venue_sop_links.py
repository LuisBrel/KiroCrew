"""The venue-verification contract lives once, and both skills point at it.

Same pattern as `sops/mail-triage.md`: the rules are written down in one file, and
the skills that depend on them carry a link rather than a copy. This test enforces
the link, the front matter and the declaration, so a future refactor that quietly
re-forks the rules fails here.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOP = ROOT / "sops" / "venue-verification.md"
LINK = "../../sops/venue-verification.md"
SKILLS = (ROOT / "skills" / "date-planner" / "SKILL.md", ROOT / "skills" / "trip-planner" / "SKILL.md")
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))


class VenueSopTests(unittest.TestCase):
    def test_the_sop_exists_with_front_matter(self) -> None:
        text = SOP.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), "SOP needs front matter")
        meta = dict(re.findall(r"^([a-z][\w-]*):\s*(.+)$", text.split("---")[1], re.M))
        self.assertEqual(meta.get("name"), "venue-verification")
        self.assertGreater(len(meta.get("description", "")), 40)

    def test_the_manifest_declares_it(self) -> None:
        self.assertIn("sops/venue-verification.md", MANIFEST["sops"])

    def test_both_skills_link_it(self) -> None:
        for skill in SKILLS:
            with self.subTest(skill=skill.parent.name):
                self.assertTrue(skill.is_file(), skill)
                self.assertIn(LINK, skill.read_text(encoding="utf-8"))

    def test_the_contract_is_defined_in_the_sop(self) -> None:
        text = SOP.read_text(encoding="utf-8")
        for heading in (
            "## 1. The five facts",
            "## 2. Where a fact may come from",
            "## 3. Recording it",
            "## 4. The unverified label",
            "## 5. When nothing can be verified",
        ):
            with self.subTest(heading=heading):
                self.assertIn(heading, text)
        self.assertIn("⚠ unverified — call first", text)
        self.assertIn("no override", text.lower())
        # The five facts keep their numbering, which date-planner's craft refers to.
        for fact in ("hours for **that weekday and that date**", "price for **the specific thing**"):
            self.assertIn(fact, text.lower().replace("Price for", "price for"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
