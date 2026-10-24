"""The Trip Desk delivery promise, against the tools that have to back it.

The notification row used to instruct the agent to post with
`send_notification(...)` while no agent spec listed the tool and the specs set
`includeMcpJson: false`, so the instruction was unexecutable and nothing failed:
the skill read as a promise, the config held nothing, and only a reader who
checked both at once could see it. A host-managed server is how an app agent
gets such a tool (the gateway copies the spec out of the host agent config into
the materialized agent), so both sides are pinned together here.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((APP / "app.json").read_text(encoding="utf-8"))
SKILL_DIR = APP / "skills" / "trip-planner"
HOST_TOOL_REF = "@kirocrew-core/send_notification"


def agent_specs() -> list[tuple[str, dict]]:
    out = []
    for rel in MANIFEST.get("agents") or []:
        path = APP / rel
        out.append((rel, json.loads(path.read_text(encoding="utf-8"))))
    return out


def text_naming_the_tool() -> list[str]:
    """Skill files that instruct the agent to post with `send_notification`."""
    return [
        str(path.relative_to(APP))
        for path in sorted(SKILL_DIR.rglob("*.md"))
        if "send_notification(" in path.read_text(encoding="utf-8")
    ]


def flat(text: str) -> str:
    return " ".join(text.split())


class DeliveryWiringTests(unittest.TestCase):
    def test_someone_still_promises_the_notification(self) -> None:
        # If the promise is dropped the grant below must go too, so the pair is
        # asserted in both directions rather than only where it exists today.
        self.assertTrue(text_naming_the_tool())

    def test_the_promise_and_the_grant_agree_in_both_directions(self) -> None:
        # Equal sets, not a subset: an agent that loads the skill without the
        # tool inherits the unexecutable promise, and an agent that holds the
        # tool without the skill is capability creep on the host's channel.
        loads_skill = {
            rel for rel, spec in agent_specs() if "trip-planner" in (spec.get("skills") or [])
        }
        holds_tool = {
            rel for rel, spec in agent_specs() if HOST_TOOL_REF in (spec.get("tools") or [])
        }
        self.assertTrue(loads_skill, "no agent loads trip-planner")
        self.assertEqual(loads_skill, holds_tool)

    def test_the_manifest_permission_names_the_tool(self) -> None:
        granted = (MANIFEST.get("permissions") or {}).get("mcpTools") or []
        self.assertIn("send_notification", granted)

    def test_the_agent_is_not_asked_to_silently_improvise(self) -> None:
        # The skill must say what to do when the tool is absent, because the
        # failure this file exists for was invisible: the row read as a promise
        # while nothing held the tool.
        text = flat((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("If the tool is not mounted, say exactly that and stop", text)

    def test_the_trip_agent_waits_for_review_before_the_full_audit_edition(self) -> None:
        prompt = flat(next(
            spec["prompt"]
            for _, spec in agent_specs()
            if spec.get("name") == "personal-assistant"
        ))
        self.assertIn("Trip search is phased", prompt)
        self.assertIn("Broad discovery across all research lanes comes first", prompt)
        self.assertIn("normal review artifact is the pocket field guide", prompt)
        self.assertIn("full/final edition requires `trip.py approve-final`", prompt)

    def test_final_edition_has_a_workspace_approval_latch(self) -> None:
        skill = flat((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("trip.py approve-final", skill)
        self.assertIn("explicitly approves the route, prices and locations", skill)


if __name__ == "__main__":
    unittest.main()
