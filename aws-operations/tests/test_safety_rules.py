"""Safety rules carried by the docs, the gate script and the session-folder file.

Offline: reads package files only. Nothing here runs the AWS CLI.
"""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/aws-cli"
# An `aws` token that starts a command, not part of a path such as /aws/lambda.
COMMAND = re.compile(r"(?<![\w/.$-])aws\s+(?=[a-z-])")


def doc_commands(text: str):
    """Yield (line, command) for each aws invocation in a code span or fence."""
    lines = text.splitlines()
    in_fence = False
    for index, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        spans = [line] if in_fence else re.findall(r"`([^`]*)`", line)
        for span in spans:
            for match in COMMAND.finditer(span):
                command = span[match.start():]
                follow = index
                while in_fence and command.rstrip().endswith("\\") and follow + 1 < len(lines):
                    follow += 1
                    command = command.rstrip()[:-1] + " " + lines[follow].strip()
                yield index + 1, command.strip()


def needs_profile(command: str) -> bool:
    tokens = command.split()
    words = [token for token in tokens[1:] if not token.startswith("--")]
    if "--version" in tokens[:3] or not words or len(tokens) == 2:
        return False  # version, or a bare namespace named in prose
    if words[0] == "help" or (len(words) > 1 and words[1] == "help"):
        return False  # local help never contacts AWS
    return True


class ProfileOnEveryCommandTests(unittest.TestCase):
    def test_every_documented_aws_command_names_a_profile(self) -> None:
        missing = []
        for path in sorted(ROOT.rglob("*.md")):
            if {"node_modules", "dist"} & set(path.parts):
                continue
            for line, command in doc_commands(path.read_text(encoding="utf-8")):
                if needs_profile(command) and "--profile" not in command:
                    missing.append(f"{path.relative_to(ROOT).as_posix()}:{line}: {command[:90]}")
        self.assertEqual(missing, [])

    def test_no_documented_command_prints_environment_values(self) -> None:
        # Lambda and ECS reads print environment values, which can hold secrets,
        # unless a --query leaves them out.
        risky = re.compile(r"lambda get-function(-configuration)?\b|ecs describe-task-definition\b")
        missing = []
        for path in sorted(ROOT.rglob("*.md")):
            if {"node_modules", "dist"} & set(path.parts):
                continue
            for line, command in doc_commands(path.read_text(encoding="utf-8")):
                if risky.search(command) and "--query" not in command:
                    missing.append(f"{path.relative_to(ROOT).as_posix()}:{line}: {command[:90]}")
        self.assertEqual(missing, [])

    def test_the_scanner_sees_a_profileless_command(self) -> None:
        sample = "Run `aws iam list-users` then\n```bash\naws s3api put-bucket-policy \\\n  --bucket b\n```\n"
        commands = [command for _line, command in doc_commands(sample) if needs_profile(command)]
        self.assertEqual(len(commands), 2)
        self.assertFalse(any("--profile" in command for command in commands))
        self.assertFalse(needs_profile("aws --version"))
        self.assertFalse(needs_profile("aws lambda help"))
        self.assertFalse(needs_profile("aws ec2"))


class PerimeterRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.perimeter = (SKILL / "references/aws-perimeter-and-production.md").read_text(encoding="utf-8")

    def test_every_reference_the_skill_names_exists(self) -> None:
        names = set(re.findall(r"references/([\w.-]+\.md)", self.skill))
        self.assertIn("aws-perimeter-and-production.md", names)
        self.assertEqual(sorted(name for name in names if not (SKILL / "references" / name).is_file()), [])
        script = re.findall(r"scripts/([\w.-]+\.py)", self.skill)
        self.assertTrue(script)
        self.assertTrue(all((SKILL / "scripts" / name).is_file() for name in script))

    def test_skill_carries_the_hard_perimeter_rules(self) -> None:
        for text in (self.skill, self.perimeter):
            self.assertIn("dataTraceEnabled", text)
            self.assertIn("get-export", text)
            self.assertIn("health checks", text.lower())
            self.assertIn("explicit yes", text)
        self.assertIn("Unknown environment means production", self.skill)
        self.assertIn("ReadOnly role", self.skill)

    def test_destructive_rule_states_impact_and_reversibility(self) -> None:
        rule = next(line for line in self.skill.splitlines() if line.startswith("3. Destructive"))
        for phrase in ("deletion protection", "termination protection", "backups", "what is lost or exposed",
                       "can be undone", "account ID", "Region"):
            self.assertIn(phrase, rule)

    def test_perimeter_reference_documents_preview_rollback_and_singleton(self) -> None:
        for phrase in ("describe-change-set", "--template-stage Processed", "deploymentId",
                       "update-stage", "AWS::ApiGateway::Account", "OpenApiVersion", "MOCK"):
            self.assertIn(phrase, self.perimeter)

    def test_write_playbooks_are_gated(self) -> None:
        ops = (SKILL / "references/aws-deployment-and-ops.md").read_text(encoding="utf-8")
        self.assertIn("wait for an explicit yes", ops)
        service_map = (SKILL / "references/aws-service-map.md").read_text(encoding="utf-8")
        for line in service_map.splitlines():
            if "start-instances" in line or "stop-instances" in line:
                self.assertIn("WRITE", line)

    def test_daily_scan_classifies_open_routes_and_data_trace_as_critical(self) -> None:
        sop = (ROOT / "sops/daily-security-scan.md").read_text(encoding="utf-8")
        critical = next(line for line in sop.splitlines() if line.startswith("- `CRITICAL`"))
        self.assertIn("unauthenticated", critical)
        self.assertIn("data tracing", critical)


class FreePlanGateBlockListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        path = SKILL / "scripts/aws_free_plan_gate.py"
        spec = importlib.util.spec_from_file_location("aws_free_plan_gate_r13", path)
        cls.gate = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(cls.gate)

    def test_every_forbidden_action_is_blocked_in_iam_and_cli_spelling(self) -> None:
        for action in self.gate.FORBIDDEN_ACTIONS:
            service, _, name = action.partition(":")
            with self.subTest(action=action):
                self.assertTrue(self.gate.blocked_action(action))
                self.assertTrue(self.gate.blocked_action(f"{service} {name}"))
        for prefix in self.gate.FORBIDDEN_PREFIXES:
            with self.subTest(prefix=prefix):
                self.assertTrue(self.gate.blocked_action(prefix + "AnyAction"))


class BackendInputTests(unittest.TestCase):
    def test_malformed_proxy_headers_fail_closed_instead_of_raising(self) -> None:
        from backend import proxy_auth

        for header in ("\u00b2:abc", "1:\u00e9\u00e9", "99999999999999:abc", "abc:def", "1:"):
            with self.subTest(header=header):
                self.assertFalse(
                    proxy_auth.verify_proxy_request(header, method="GET", target="/api/report", body=b"", secret="s")
                )

    def test_handler_has_a_socket_timeout(self) -> None:
        from backend import server

        self.assertEqual(server.Handler.timeout, 30)


class ConductorAgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = json.loads((ROOT / "agents/aws-operations-conductor.json").read_text(encoding="utf-8"))
        self.prompt = self.spec["prompt"]

    def test_conductor_follows_the_app_agent_pattern(self) -> None:
        manifest = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
        self.assertIn("agents/aws-operations-conductor.json", manifest["agents"])
        aws_agent = json.loads((ROOT / "agents/aws-agent.json").read_text(encoding="utf-8"))
        # Same keys as aws-agent, plus allowedTools (the software-engineering-control pattern).
        self.assertEqual(set(self.spec), set(aws_agent) | {"allowedTools"})
        self.assertEqual(self.spec["name"], "aws-operations-conductor")
        self.assertEqual(self.spec["skills"], ["aws-cli", "session-folders"])
        self.assertTrue(set(self.spec["tools"]) <= set(manifest["permissions"]["mcpTools"]) | {"thinking"})

    def test_conductor_cannot_run_shell_or_reach_the_network_without_approval(self) -> None:
        self.assertNotIn("execute_bash", self.spec["allowedTools"])
        self.assertFalse({"web_fetch", "web_search"} & set(self.spec["tools"]))
        self.assertFalse(self.spec["includeMcpJson"])
        self.assertEqual(self.spec["mcpServers"], {})

    def test_conductor_folder_tools_are_least_privilege(self) -> None:
        dashboard = [tool for tool in self.spec["tools"] if tool.startswith("@")]
        self.assertEqual(dashboard, [
            "@kirocrew-dashboard/chat_folder_tree",
            "@kirocrew-dashboard/chat_folder_create",
            "@kirocrew-dashboard/session_create",
            "@kirocrew-dashboard/session_send",
            "@kirocrew-dashboard/session_read_message",
        ])
        self.assertIn("@kirocrew-dashboard/chat_folder_tree", self.spec["allowedTools"])
        self.assertNotIn("@kirocrew-dashboard/chat_folder_create", self.spec["allowedTools"])
        # Starting or messaging a session always asks the person first.
        self.assertNotIn("@kirocrew-dashboard/session_create", self.spec["allowedTools"])
        self.assertNotIn("@kirocrew-dashboard/session_send", self.spec["allowedTools"])
        self.assertIn("skill://~/.kiro/crew/skills/aws-operations/session-folders/SKILL.md", self.spec["resources"])
        self.assertIn("never move, rename or delete a folder", self.prompt)
        self.assertIn("AWS Operations/aws-agent", self.prompt)

    def test_conductor_keeps_every_safety_rule(self) -> None:
        for rule in (
            "Read-only by default",
            "explicit --profile",
            "kirocrew-audit",
            "preview, explicit yes, apply, read back",
            "what is lost or exposed, and whether it can be undone",
            "never run an AWS write yourself",
            "health checks are not an exception",
            "never enable dataTraceEnabled",
            "deployed export",
            "Never create, enable or edit a cron",
            "Never print, store or pass on credentials",
            "An unknown account, stage or resource is production",
        ):
            self.assertIn(rule, self.prompt)

    def test_conductor_explains_the_app_and_carries_the_modes(self) -> None:
        for fact in ("Scan now", "auditAccount", "auditRegion", "auditProfile", "allowProductionScan",
                     "Configure the scanner", "AWS_OPERATIONS_DATA_DIR", "last-report.json", "no app cron",
                     "aws-account-connect.md", "daily-security-scan.md", "aws-agent"):
            self.assertIn(fact, self.prompt.replace("There is no app cron", "no app cron"))
        # The app ships no account or Region of its own.
        self.assertEqual(re.findall(r"(?<!\d)\d{12}(?!\d)", self.prompt), [])
        self.assertNotIn("eu-north-1", self.prompt)
        contract = (ROOT.parent / "docs/shared-team-working-modes.md")
        self.assertEqual(self.prompt.count("<!-- canonical-team-modes:v1 -->"), 1)
        self.assertEqual(self.prompt.count("<!-- /canonical-team-modes:v1 -->"), 1)
        if contract.is_file():  # present in the kirocrew_apps checkout, not in an installed copy
            self.assertIn(contract.read_text(encoding="utf-8").rstrip(), self.prompt)


class SessionFolderTests(unittest.TestCase):
    def test_session_folders_follow_the_shared_contract(self) -> None:
        manifest = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
        doc = json.loads((ROOT / "setup/session-folders.json").read_text(encoding="utf-8"))
        agents = [json.loads((ROOT / rel).read_text(encoding="utf-8"))["name"] for rel in manifest["agents"]]
        self.assertEqual(doc["schema"], 1)
        self.assertEqual(doc["app"], manifest["name"])
        folders = doc["folders"]
        self.assertLessEqual(len(folders), 40)
        self.assertEqual(folders[0], {"path": "AWS Operations", "default_agent": None})
        # The app ships its own conductor; the Conductor folder opens it.
        self.assertIn({"path": "AWS Operations/Conductor", "default_agent": "aws-operations-conductor"}, folders)
        allowed = {None, "kirocrew-conductor", "kirocrew-worker", *agents}
        for folder in folders:
            self.assertEqual(set(folder), {"path", "default_agent"})
            self.assertIn(folder["default_agent"], allowed)
            parts = folder["path"].split("/")
            self.assertEqual(parts[0], "AWS Operations")
            self.assertTrue(all(0 < len(part) <= 100 for part in parts))
        for agent in agents:
            if agent == "aws-operations-conductor":
                continue  # its folder is Conductor
            self.assertIn({"path": f"AWS Operations/{agent}", "default_agent": agent}, folders)
        self.assertEqual(len({folder["path"] for folder in folders}), len(folders))


if __name__ == "__main__":
    unittest.main()
