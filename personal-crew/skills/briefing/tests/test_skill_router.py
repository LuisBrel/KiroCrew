"""SKILL.md is a router: small, every pointer resolves, and no old rule was lost.

`tests/fixtures/skill-rules-2026-10-01.txt` freezes every rule sentence of
SKILL.md as it stood before R12. Each must still appear, whitespace-normalised,
in SKILL.md or a references/ file. A rule changed on purpose is listed there as
SUPERSEDED, with why and where its replacement lives, and that replacement must
exist.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL_MD = SKILL_DIR / "SKILL.md"
REFS = SKILL_DIR / "references"
FIXTURE = SKILL_DIR / "tests" / "fixtures" / "skill-rules-2026-10-01.txt"
MAX_BYTES = 8 * 1024


def _norm(text: str) -> str:
    return " ".join(text.split())


def _corpus() -> str:
    parts = [SKILL_MD.read_text(encoding="utf-8")] + [p.read_text(encoding="utf-8") for p in sorted(REFS.glob("*.md"))]
    return _norm("\n".join(parts))


class RouterTests(unittest.TestCase):
    def test_skill_md_is_at_most_8_kb(self) -> None:
        self.assertLessEqual(len(SKILL_MD.read_bytes()), MAX_BYTES)

    def test_every_referenced_file_exists(self) -> None:
        text = SKILL_MD.read_text(encoding="utf-8")
        paths = set(re.findall(r"`((?:references|scripts|config|assets|tests)/[^`\s]+?\.(?:md|py|yaml|txt))`", text))
        self.assertTrue(paths)
        missing = sorted(p for p in paths if not (SKILL_DIR / p).is_file())
        self.assertEqual(missing, [])

    def test_reference_docs_point_at_files_that_exist(self) -> None:
        missing = []
        for doc in [SKILL_MD, *REFS.glob("*.md")]:
            for ref in re.findall(r"`(references/[A-Za-z0-9_.-]+\.md)`", doc.read_text(encoding="utf-8")):
                if not (SKILL_DIR / ref).is_file():
                    missing.append(f"{doc.name} -> {ref}")
        self.assertEqual(missing, [])

    def test_no_pointer_to_the_missing_conventions_file(self) -> None:
        docs = [SKILL_MD, *(p for p in REFS.glob("*.md") if p.name != "conventions.md")]
        offenders = [doc.name for doc in docs
                     if re.search(r"`(?:desks/)?CONVENTIONS\.md`", doc.read_text(encoding="utf-8"))]
        self.assertEqual(offenders, [])


class RulePreservationTest(unittest.TestCase):
    def test_no_rule_from_the_old_skill_md_was_lost(self) -> None:
        corpus = _corpus()
        lost, superseded = [], 0
        for line in FIXTURE.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            if line.startswith("SUPERSEDED |"):
                _tag, _old, why, where = [part.strip() for part in line.split("|", 3)]
                doc, _, marker = where.partition(" ")
                self.assertTrue(why, line)
                self.assertTrue((SKILL_DIR / doc).is_file(), where)
                self.assertIn(marker.strip('"'), (SKILL_DIR / doc).read_text(encoding="utf-8"), where)
                superseded += 1
                continue
            if _norm(line) not in corpus:
                lost.append(line)
        self.assertEqual(lost, [], f"{len(lost)} rule(s) from the old SKILL.md are gone")
        self.assertLessEqual(superseded, 6, "too many rules marked superseded; review them")


if __name__ == "__main__":
    unittest.main()
