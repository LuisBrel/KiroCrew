"""Route regressions for the moved skills (ported from agents tests/consolidation).

Source-only checks: they never contact a provider or alter host state.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def flat(relative: str) -> str:
    """The file with every run of whitespace collapsed, so a re-wrapped line still matches."""
    return " ".join(text(relative).split())


class RouteRegressionTests(unittest.TestCase):
    def test_date_planning_uses_available_capabilities_not_deleted_paths(self) -> None:
        main = text("skills/date-planner/SKILL.md")
        reference = text("skills/date-planner/references/date-planning-adapters.md")
        self.assertIn("former Monitoring MCP is retired", main)
        self.assertIn("mutual availability unverified", main)
        self.assertNotIn("mcps/monitoring/features/shared/tools.py", reference)
        self.assertNotIn("Drive both MCP tools directly", reference)

    def test_briefing_does_not_restore_monitoring(self) -> None:
        # Since round 12 the router keeps a summary and sends the agent to
        # references/operating-rules.md first; the full rule lives there.
        router = flat("skills/briefing/SKILL.md")
        rules = flat("skills/briefing/references/operating-rules.md")
        self.assertIn("read `references/operating-rules.md`", router)
        self.assertIn("former Monitoring MCP is retired", rules)
        self.assertIn("must not be invoked or automatically reinstalled", rules)
        self.assertIn("nothing outbound", router.lower())
        self.assertIn("Nothing outbound", rules)

    def test_google_immediate_cli_writes_are_not_implicit_authorization(self) -> None:
        body = text("skills/google-workspace/SKILL.md")
        self.assertNotIn("Act immediately (no gate", body)
        self.assertIn("still require the user's explicit authorization", body)
        self.assertIn("Source capability versus account acceptance", body)
        self.assertIn("historical records dated", body)


if __name__ == "__main__":
    unittest.main()
