"""The Trip Desk router: every pointer resolves, and nothing is orphaned.

An agent reads SKILL.md first and only then opens a reference, so a reference no
router row mentions is unreachable in practice. The router is therefore checked
against the directory in both directions.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SKILL_DIR = APP / "skills" / "trip-planner"
SKILL = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"
MANIFEST = json.loads((APP / "app.json").read_text(encoding="utf-8"))


def pointers() -> list[str]:
    """Every relative markdown link in the router (the SOP link and the references)."""
    links = re.findall(r"\]\(([^)\s]+\.md)\)", SKILL.read_text(encoding="utf-8"))
    return [link for link in links if not link.startswith(("http://", "https://"))]


def front_matter() -> dict[str, str]:
    """Top-level front-matter keys, with folded (`>-`) values joined."""
    lines = SKILL.read_text(encoding="utf-8").splitlines()
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    out: dict[str, str] = {}
    key = None
    for line in lines[1:end]:
        match = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if match:
            key, value = match.group(1), match.group(2).strip()
            out[key] = "" if value in (">", ">-", "|", "|-") else value
        elif key and line.startswith((" ", "\t")):
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def flat(text: str) -> str:
    return " ".join(text.split())


class RouterTests(unittest.TestCase):
    def test_front_matter_names_the_skill(self) -> None:
        self.assertTrue(SKILL.read_text(encoding="utf-8").startswith("---\n"))
        meta = front_matter()
        self.assertEqual(meta.get("name"), "trip-planner")
        self.assertGreater(len(meta.get("description", "")), 40)

    def test_every_pointer_resolves(self) -> None:
        missing = [p for p in pointers() if not (SKILL_DIR / p).resolve().is_file()]
        self.assertEqual(missing, [])

    def test_every_reference_is_named_by_the_router(self) -> None:
        named = {Path(p).name for p in pointers()}
        on_disk = {path.name for path in REFERENCES.glob("*.md")}
        self.assertEqual(on_disk - named, set(), "a reference no router row names is unreachable")

    def test_the_router_links_the_shared_contract(self) -> None:
        self.assertIn("../../sops/venue-verification.md", SKILL.read_text(encoding="utf-8"))

    def test_the_gates_and_the_budget_are_declared(self) -> None:
        text = flat(SKILL.read_text(encoding="utf-8"))
        for phrase in (
            "at most 8 per wave",
            "two waves or 16 child runs",
            "depth 1",
            "Two checkpoints",
            "Nothing is booked",
            "unknown spend",
            "No login, CAPTCHA or bot-check is ever worked around",
            "no CAPTCHA solving",
            "no detection evasion",
            "Delivery phases and artifact gates",
            "Silence is not approval for a later phase",
            "Carried review edition",
            "explicitly approves the route, prices and locations",
            "conductor owns these gates",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_the_check_command_is_documented_with_its_path(self) -> None:
        self.assertIn("skills/trip-planner/scripts/trip.py check", SKILL.read_text(encoding="utf-8"))

    def test_the_shell_root_and_skill_loader_path_are_unambiguous(self) -> None:
        text = flat(SKILL.read_text(encoding="utf-8"))
        self.assertIn("The gateway resets the shell working directory between calls", text)
        self.assertIn("Do not call a `Skill`, `skill_load` or `skill_search` tool", text)
        self.assertIn("Do not import `tripdesk` modules", text)
        self.assertIn("complete multi-phase plan is conductor-owned", text)

    def test_working_mode_is_honoured(self) -> None:
        self.assertIn("Teach me, Build with me, Execute and report", SKILL.read_text(encoding="utf-8"))

    def test_discovery_and_probes_run_before_the_priced_shortlist(self) -> None:
        from tripdesk.limits import STAGES

        self.assertLess(STAGES.index("research"), STAGES.index("shortlist"))
        text = flat(SKILL.read_text(encoding="utf-8"))
        self.assertIn("Broad discovery → Informed probes", text)
        self.assertIn("three to six questions based on that research", text)

    def test_the_manifest_declares_the_skill(self) -> None:
        self.assertIn("skills/trip-planner", MANIFEST["skills"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
