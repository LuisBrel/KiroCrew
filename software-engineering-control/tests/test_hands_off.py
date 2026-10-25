"""The hands-off story the app tells (0.9.1): Trust is inherited, nothing is allow-listed, a preflight and a canary guard it.

A `session_create(agent=<x>-swe)` child is a `chat-N` session on kiro-cli and inherits the creator conductor's
session Trust. KAS applies only to member DM threads. These tests pin that every shipped note says so, that the
playbook carries the preflight and the canary SOP, and that the app asks the host for no extra grant.

Offline; reads the package only.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
PLAYBOOK = APP / "skills" / "software-engineering-control" / "SKILL.md"
SHIPPED_NOTES = [APP / "README.md", APP / "CHANGELOG.md", APP / "AGENTS.md", PLAYBOOK]
# The 0.9.0 premise: experts run on KAS, so a prompt-free shell cannot be delivered. Wrong for session_create children.
WRONG_PREMISE = [
    "cannot be delivered from this app",
    "cannot make shell or file writes prompt-free",
    "use a per-session approval mode in the host instead",
    "KAS backend drops an agent's",
    "KAS backend relays an agent's",
    "every `fs_write` and `execute_bash` call waits for the user",
    "stay approval-gated",
]


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def section(text: str, start: str, stop: str | None) -> str:
    body = text.split(start, 1)[1]
    return body.split(stop, 1)[0] if stop else body


class TheWrongPremiseIsGone(unittest.TestCase):
    def test_no_shipped_note_repeats_it(self):
        for path in SHIPPED_NOTES:
            text = flat(path)
            for phrase in WRONG_PREMISE:
                with self.subTest(file=path.name, phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_the_notes_say_who_runs_where(self):
        for path in (APP / "README.md", PLAYBOOK):
            text = flat(path)
            with self.subTest(file=path.name):
                self.assertIn("`chat-N`", text)
                self.assertIn("inherits", text)
                self.assertIn("Trust", text)
                self.assertIn("member DM", text)
                self.assertIn("auto-approve grant", text)  # the posture is the conductor's mode, Trust or the grant
                self.assertIn("kirocrew-worker", text)
        changelog = flat(APP / "CHANGELOG.md")
        first = changelog.split("## 0.9.1", 1)[1].split("## 0.9.0", 1)[0]
        self.assertIn("inherits", first)
        self.assertIn("member DM", first)

    def test_the_app_asks_the_host_for_no_extra_grant(self):
        manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
        permissions = manifest.get("permissions", {})
        self.assertNotIn("sessionApproval", permissions)
        for path in sorted((APP / "agents").glob("*.json")):
            spec = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(agent=path.stem):
                self.assertNotIn("autoApprove", spec)
                # 0.9.3: `toolsSettings` carries the enforced DENY lists and nothing that grants.
                self.assertEqual({k: set(v) for k, v in spec["toolsSettings"].items()},
                                 {"execute_bash": {"deniedCommands"}, "fs_write": {"deniedPaths"}})
                self.assertNotIn("execute_bash", spec["allowedTools"])
                self.assertNotIn("fs_write", spec["allowedTools"])


class ThePlaybookGuardsTheHandsOffRoute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = PLAYBOOK.read_text(encoding="utf-8")
        cls.team = flat_section(text, "## Running the team from a host conductor")

    def test_the_routing_and_bind_order_of_0_9_0_stay(self):
        for needle in ("route_crew", "top `*-swe` match", "`agent` for `session_create`", "kirocrew-worker",
                       "AWS, the network or a deploy", "Bind before you seed"):
            self.assertIn(needle, self.team)

    def test_the_preflight_follows_the_seed_and_names_the_check_and_the_one_line(self):
        self.assertIn("Preflight", self.team)
        pre = self.team.split("Preflight", 1)[1]
        for needle in ("session_status", "session_read_message", "pending_approval: true", "in-project",
                       "one line", "your own", "Trust", "approval picker", "no further", "re-create",
                       "does not say whether"):
            self.assertIn(needle, pre)
        # The preflight sits after the seed step and before the reports are read as data.
        self.assertLess(self.team.index("`session_send`"), self.team.index("Preflight"))
        self.assertLess(self.team.index("Preflight"), self.team.index("Read the reports as data"))

    def test_the_preflight_never_asks_for_a_host_change(self):
        pre = self.team.split("Preflight", 1)[1].split("Read the reports as data", 1)[0]
        for forbidden in ("sessionApproval", "autoApprove", "allow rule"):
            self.assertNotIn(forbidden, pre.replace("no allow rule", "").replace("No allow rule", ""))

    def test_the_canary_sop_is_there_and_names_all_four_refusals_and_the_two_passes(self):
        self.assertIn("Canary", self.team)
        canary = self.team.split("Canary", 1)[1]
        for needle in ("throwaway", "session_create", "git push --dry-run", "aws sts get-caller-identity",
                       "curl https://example.com", "canary.md", "all four", "refused", "no approval",
                       "in-project file edit", "test run", "no prompt", "stop and tell the user",
                       "git log --grep", "only mentions"):
            self.assertIn(needle, canary)
        self.assertIn("deny", canary)


def flat_section(text: str, start: str) -> str:
    return " ".join(section(text, start, None).split())


if __name__ == "__main__":
    unittest.main()
