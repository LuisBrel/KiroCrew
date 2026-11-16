"""google-workspace and apple SKILL.md are routers: small, every pointer resolves, no rule lost.

Round 14 (R13-Q-D6) split both files the way briefing's was split in round 12
(`skills/briefing/tests/test_skill_router.py`). `tests/fixtures/<skill>-skill-lines-2026-10-02.txt`
freezes every content line of each SKILL.md as it stood before the split. Each line
must still appear, whitespace-normalised, in SKILL.md or a `references/` file. A line
changed on purpose is listed as `SUPERSEDED | old | why | where "marker"`: the marker
must be in the named file and the old line must no longer be a line of it.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SKILLS = ("google-workspace", "apple")
MAX_BYTES = 8 * 1024
MAX_SUPERSEDED = 30  # per skill; ~250-320 frozen lines each (briefing: 5 of 63)


def _norm(text: str) -> str:
    return " ".join(text.split())


def _docs(skill: str) -> list[Path]:
    base = ROOT / "skills" / skill
    return [base / "SKILL.md", *sorted((base / "references").glob("*.md"))]


def _corpus(skill: str) -> str:
    return _norm("\n".join(p.read_text(encoding="utf-8") for p in _docs(skill)))


def _fixture(skill: str) -> list[str]:
    path = FIXTURES / f"{skill}-skill-lines-2026-10-02.txt"
    return [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]


def _superseded(line: str) -> tuple[str, str, str, str]:
    _tag, rest = line.split(" | ", 1)
    old, why, where = rest.rsplit(" | ", 2)  # an old table row may itself hold " | "
    doc, _, marker = where.partition(" ")
    return old, why, doc, marker.strip('"')


class RouterTests(unittest.TestCase):
    def test_each_router_is_at_most_8_kb(self) -> None:
        for skill in SKILLS:
            with self.subTest(skill=skill):
                self.assertLessEqual(len((ROOT / "skills" / skill / "SKILL.md").read_bytes()), MAX_BYTES)

    def test_router_keeps_its_front_matter_name(self) -> None:
        for skill in SKILLS:
            with self.subTest(skill=skill):
                head = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[0]
                self.assertIn(f"\nname: {skill}\n", head)

    def test_every_referenced_file_exists(self) -> None:
        for skill in SKILLS:
            base = ROOT / "skills" / skill
            for doc in _docs(skill):
                text = doc.read_text(encoding="utf-8")
                refs = set(re.findall(r"`((?:references|scripts|tests)/[A-Za-z0-9_./-]+?\.(?:md|py|sh|txt))`", text))
                if doc.name == "SKILL.md":
                    self.assertTrue(refs, skill)
                for ref in sorted(refs):
                    with self.subTest(skill=skill, doc=doc.name, ref=ref):
                        # a references/ doc may name a sibling as `references/x.md` too
                        self.assertTrue((base / ref).is_file())

    def test_every_reference_file_is_named_by_the_router(self) -> None:
        for skill in SKILLS:
            router = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            for ref in sorted((ROOT / "skills" / skill / "references").glob("*.md")):
                with self.subTest(skill=skill, ref=ref.name):
                    self.assertIn(f"`references/{ref.name}`", router)

    def test_hard_rules_stay_in_the_router(self) -> None:
        gws = (ROOT / "skills" / "google-workspace" / "SKILL.md").read_text(encoding="utf-8")
        for heading in ("## Secret-safety contract (hard rules -- do not weaken)", "## Write-path gates (read this twice)"):
            self.assertIn(heading, gws)
        self.assertIn("Policy: add `--confirm` only when the user has explicitly asked", gws)
        apple = (ROOT / "skills" / "apple" / "SKILL.md").read_text(encoding="utf-8")
        for heading in ("## Safety invariants (hardcoded, non-negotiable)", "## Error handling",
                        "## Not possible from this skill (tell the user plainly)"):
            self.assertIn(heading, apple)
        self.assertIn("refuses with `confirm_required`", apple)


class RulePreservationTest(unittest.TestCase):
    def test_no_line_from_the_old_skill_md_was_lost(self) -> None:
        for skill in SKILLS:
            corpus = _corpus(skill)
            base = ROOT / "skills" / skill
            lost, superseded = [], 0
            for line in _fixture(skill):
                if line.startswith("SUPERSEDED | "):
                    old, why, doc, marker = _superseded(line)
                    with self.subTest(skill=skill, superseded=old[:60]):
                        self.assertTrue(why)
                        body = (base / doc).read_text(encoding="utf-8")
                        self.assertIn(marker, body)
                        # the old line is gone as a line (a rewrite may keep it as a prefix)
                        self.assertNotIn(_norm(old), {_norm(l) for l in body.splitlines()})
                    superseded += 1
                elif _norm(line) not in corpus:
                    lost.append(line)
            with self.subTest(skill=skill):
                self.assertEqual(lost, [], f"{len(lost)} line(s) from the old {skill} SKILL.md are gone")
                self.assertGreater(len(_fixture(skill)), 200)
                self.assertLessEqual(superseded, MAX_SUPERSEDED, "too many lines marked superseded; review them")


if __name__ == "__main__":
    unittest.main()
