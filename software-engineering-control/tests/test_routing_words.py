"""Routing words (setup/routing.json): what the host's route_crew would match, and nothing it should not.

route_crew matches a crew when every word of at least one of its trigger phrases occurs in the task text.
That model reproduced 16 of 16 live route_crew answers on 2026-10-22 (reviews/knowledge-consolidation/
scratch-C/q3b.py), so the checks below use it instead of a live call.
"""
import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]


def words(text: str) -> set:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def match(triggers: dict, task: str) -> list:
    seen = words(task)
    return sorted(crew for crew, phrases in triggers.items()
                  if any(words(p) <= seen for p in phrases.split(",") if p.strip()))


# task -> the crews that must match (2026-10-22 audit: 6 of 16 sample tasks reached nobody, 4 tied)
EXPECTED = {
    "review this diff for security problems before merge": ["code-reviewer-swe", "security-reviewer-swe"],
    "refactor the grid module to remove duplicated code": ["refactoring-engineer-swe"],
    "resolve the merge conflict on my branch": ["repo-maintainer-swe"],
    "add a Lambda handler with unit tests": ["implementation-engineer-swe", "test-engineer-swe"],
    "fix the CSS layout of the contacts page": ["ui-engineer-swe"],
    "fix a flaky pytest test in the backend": ["test-engineer-swe"],
    "update the README for the new CLI flags": ["documentation-engineer-swe"],
    "the report page is slow, find out why": ["debugging-engineer-swe"],
    "design the module boundaries for the new sync service": ["software-architect-swe"],
    "optimize a slow SQL query": [],  # on purpose: the database specialist is PostgreSQL only
    "clean up dead code and duplication in the repo": ["repo-maintainer-swe"],
    "implement a new feature in the importer": ["implementation-engineer-swe"],
    "fix a regression in the Python backend": ["debugging-engineer-swe"],
    "edit the JavaScript view to add a column to the table": ["ui-engineer-swe"],
    "there is a bug in the css of the dashboard": ["debugging-engineer-swe", "ui-engineer-swe"],
    "add unit tests for the parser": ["test-engineer-swe"],
    "write a pytest for the date parser": ["test-engineer-swe"],
    "why is the dashboard crashing with a traceback": ["debugging-engineer-swe"],
    "add a changelog entry": ["documentation-engineer-swe"],
    "find vulnerabilities in the upload handler": ["security-reviewer-swe"],
    "build a react component for the table": ["ui-engineer-swe"],
    "implement the new endpoint": ["implementation-engineer-swe"],
}


class RoutingWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.triggers = json.loads((APP / "setup" / "routing.json").read_text(encoding="utf-8"))["triggers"]

    def test_the_sample_tasks_reach_the_intended_specialists(self):
        for task, crews in EXPECTED.items():
            with self.subTest(task=task):
                self.assertEqual(match(self.triggers, task), crews)

    def test_backend_is_not_a_routing_word(self):  # it tied implementation with test and debugging
        for crew, phrases in self.triggers.items():
            with self.subTest(crew=crew):
                self.assertNotIn("backend", [p.strip() for p in phrases.split(",")])

    def test_every_specialist_has_words_and_the_lead_has_none(self):
        manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
        specialists = {Path(rel).stem for rel in manifest["agents"]} - {"software-engineering-lead-swe"}
        self.assertEqual(set(self.triggers), specialists)
        for crew, phrases in self.triggers.items():
            self.assertTrue([p for p in phrases.split(",") if p.strip()], crew)


if __name__ == "__main__":
    unittest.main()
