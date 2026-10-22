"""The opportunity-alert skill, agent tool, host runner and manifest agree."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((APP / "app.json").read_text(encoding="utf-8"))
AGENT = json.loads((APP / "agents" / "personal-assistant.json").read_text(encoding="utf-8"))
SKILL = APP / "skills" / "opportunity-alerts" / "SKILL.md"
CRON = APP / "crons" / "opportunity_watch.py"


class OpportunityAlertWiringTests(unittest.TestCase):
    def test_manifest_declares_the_skill_and_i_message_tool(self) -> None:
        self.assertIn("skills/opportunity-alerts", MANIFEST["skills"])
        self.assertIn("send_message", MANIFEST["permissions"]["mcpTools"])
        self.assertFalse(MANIFEST["permissions"]["cron"])
        self.assertNotIn("crons", MANIFEST)

    def test_personal_assistant_loads_the_skill_and_both_delivery_tools(self) -> None:
        self.assertIn("opportunity-alerts", AGENT["skills"])
        self.assertIn(
            "skill://~/.kiro/crew/skills/personal-crew/opportunity-alerts/SKILL.md",
            AGENT["resources"],
        )
        self.assertIn("@kirocrew-core/send_message", AGENT["tools"])
        self.assertIn("@kirocrew-core/send_notification", AGENT["tools"])
        self.assertIn("event-only", AGENT["prompt"].lower())
        for trigger in (
            "presence",
            "price_direction",
            "price_delta_percent",
            "price_delta_amount",
            "max_price",
            "notify_on_first",
        ):
            self.assertIn(trigger, AGENT["prompt"])
        self.assertIn("never invent trigger names", AGENT["prompt"].lower())

    def test_skill_states_the_hard_boundaries(self) -> None:
        text = " ".join(SKILL.read_text(encoding="utf-8").split()).lower()
        for phrase in (
            "event-only",
            "one alert per transition",
            "never convert currencies",
            "never solve a captcha",
            "public https pages only",
            "do not book",
            "actual destination",
        ):
            self.assertIn(phrase, text)

    def test_one_generic_host_runner_is_source_but_not_declared_as_an_app_cron(self) -> None:
        self.assertTrue(CRON.is_file())
        text = CRON.read_text(encoding="utf-8")
        self.assertIn('ctx.notify(text, session="imessage")', text)
        self.assertIn("dashboard-fallback", text)


if __name__ == "__main__":
    unittest.main()
