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


def spec_named(name: str) -> dict:
    return next(spec for _, spec in agent_specs() if spec.get("name") == name)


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
        assistant = flat(spec_named("personal-assistant")["prompt"])
        self.assertIn("Trip search is phased", assistant)
        self.assertIn("Broad discovery across all research lanes comes first", assistant)
        self.assertIn("normal review artifact is the pocket field guide", assistant)
        self.assertIn("full/final edition requires `trip.py approve-final`", assistant)

        travel = flat(spec_named("travel-agent")["prompt"])
        self.assertIn("stop at its intake and priced-shortlist gates", travel)
        self.assertIn("Never render the full evidence edition", travel)

    def test_travel_agent_has_a_fixed_read_only_source_contract(self) -> None:
        spec = spec_named("travel-agent")
        prompt = flat(spec["prompt"])
        self.assertEqual(
            spec["model"], "local-models/nemotron-3.5-bolt-74b-a9b"
        )
        self.assertEqual(
            set(spec["skills"]), {"trip-planner", "travel-scan", "ego-browser"}
        )
        self.assertNotIn("execute_bash", spec["allowedTools"])
        for site in (
            "Google Flights", "Skyscanner", "Opodo",
            "Booking.com", "Airbnb",
        ):
            self.assertIn(site, prompt)
        for unsupported in ("Kayak", "Momondo", "Expedia", "Hotels.com", "Hostelworld"):
            self.assertIn(unsupported, prompt)
        self.assertIn("always-on", prompt)
        self.assertIn("Before using one site", prompt)
        self.assertIn("scripts/travel_scan.py", prompt)
        self.assertIn("never hand-build Ego JavaScript", prompt)
        self.assertIn("Personal/travel-agent/<YYYY-MM>-<origin>-<destination>", prompt)
        self.assertIn("Personal/travel-agent/Unsorted", prompt)
        self.assertIn(
            "Your first action in any session that names the origin, destination and travel month",
            prompt,
        )
        self.assertIn("direct tool call", prompt)
        self.assertIn("This applies even to canary, test, preview and qualification sessions", prompt)
        self.assertIn(
            "do not read, list or open site packs merely to explain the preview",
            prompt,
        )
        self.assertIn("No other tool may run in this filing stage", prompt)
        self.assertIn(
            "report that exact missing-tool failure and stop", prompt
        )
        self.assertIn(
            "do not search for, locate or read its SKILL.md", prompt
        )
        self.assertIn("including any scanner or site tool", prompt)
        self.assertIn("@kirocrew-dashboard/chat_folder_file_self", spec["tools"])
        self.assertIn("Do not call a skill_search tool", prompt)
        self.assertIn("Never book, hold, freeze a price, pay", prompt)
        for caveat in (
            "Opodo normal versus Prime/member price",
            "Skyscanner sponsored versus organic rows",
            "Booking featured/sponsored cards",
            "per-passenger versus party total",
            "whole-stay total",
            "24-hour fetched",
            "72-hour owner-read",
        ):
            self.assertIn(caveat, prompt)
        contract = flat(
            (APP / "skills" / "travel-scan" / "SKILL.md").read_text(encoding="utf-8")
        )
        self.assertIn("always: true", contract)
        for caveat in (
            "Prime/member and normal prices",
            "sponsored placements",
            "cleaning and service fees",
            "whole-stay total",
            "source URL, currency and read time",
            "fetched price is fresh for 24 hours",
            "owner-read price is fresh for 72 hours",
            "blocked",
        ):
            self.assertIn(caveat, contract)

    def test_travel_preview_has_one_unambiguous_canonical_command(self) -> None:
        skill = (APP / "skills" / "travel-scan" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        preview_start = skill.index("### Preview or qualification")
        live_start = skill.index("### Live comparison", preview_start)
        preview = flat(skill[preview_start:live_start])
        prompt = flat(spec_named("travel-agent")["prompt"])

        self.assertIn(
            'cd "${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/personal-crew" && '
            '"${KIROCREW_RUNTIME_PYTHON:-python3}" '
            "skills/trip-planner/scripts/travel_scan.py all",
            preview,
        )
        self.assertIn("--dry-run", preview)
        self.assertIn("Never remove it", preview)
        self.assertIn("never split the pass", preview)
        self.assertIn(
            "preview, dry-run, plan-only or qualification", prompt
        )
        self.assertIn("never run the `flights` and `stays` forms separately", prompt)
        self.assertIn("never omit the required preview flag", prompt)

    def test_travel_sessions_have_a_nested_trip_folder_contract(self) -> None:
        folders = json.loads(
            (APP / "setup" / "session-folders.json").read_text(encoding="utf-8")
        )["folders"]
        rows = {row["path"]: row["default_agent"] for row in folders}
        self.assertEqual(rows["Personal/travel-agent"], "travel-agent")
        self.assertEqual(rows["Personal/travel-agent/Unsorted"], "travel-agent")
        hygiene = flat(
            (APP / "skills" / "session-hygiene" / "SKILL.md").read_text(
                encoding="utf-8"
            )
        )
        self.assertIn("Personal/travel-agent/<YYYY-MM>-<origin>-<destination>", hygiene)
        self.assertIn("Move each travel-agent session into its matching trip folder", hygiene)

    def test_final_edition_has_a_workspace_approval_latch(self) -> None:
        skill = flat((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("trip.py approve-final", skill)
        self.assertIn("explicitly approves the route, prices and locations", skill)


if __name__ == "__main__":
    unittest.main()
