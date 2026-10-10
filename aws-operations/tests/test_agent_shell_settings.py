"""Agent shell settings and conductor routing (round 2).

Offline: reads the agent JSON files only. The deny/allow patterns are kiro-cli
regexes; Python's ``re`` reads the same syntax for every construct used here
((?is), classes, alternation, \\b, ^ and $), so a search here stands in for the
CLI's own match whether or not the CLI anchors the pattern.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = 'python "D:/My Apps/kirocrew/skills/aws-operations/aws-cli/scripts/aws_command_guard.py"'


def load(name: str) -> dict:
    return json.loads((ROOT / "agents" / name).read_text(encoding="utf-8"))


def denied(spec: dict, command: str) -> bool:
    return any(re.search(p, command) for p in spec["toolsSettings"]["execute_bash"]["deniedCommands"])


def auto_approved(spec: dict, command: str) -> bool:
    return any(re.search(p, command) for p in spec["toolsSettings"]["execute_bash"]["allowedCommands"])


class ShellSettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.specs = {"aws-agent": load("aws-agent.json"), "conductor": load("aws-operations-conductor.json")}

    def test_direct_aws_cli_calls_are_denied_in_every_shell_shape(self) -> None:
        for name, spec in self.specs.items():
            for command in (
                "aws s3 rm s3://b --recursive --profile p",
                "AWS iam list-users --profile p",
                "cd x && aws ec2 terminate-instances --instance-ids i-1",
                "echo y | aws s3 rb s3://b",
                "& 'C:\\Program Files\\Amazon\\AWSCLIV2\\aws.exe' s3 ls",
                'bash -c "aws sts get-session-token"',
                "C:/tools/aws.cmd configure export-credentials",
                "aws",
            ):
                with self.subTest(agent=name, command=command):
                    self.assertTrue(denied(spec, command))

    def test_guard_calls_and_aws_named_paths_are_not_denied(self) -> None:
        for name, spec in self.specs.items():
            for command in (
                f"{GUARD} run -- s3api list-buckets --profile kirocrew-audit",
                f"{GUARD} check -- iam list-users --profile kirocrew-audit",
                "python C:/apps/aws-operations/setup/session-folders/session_folders.py check --app aws-operations",
            ):
                with self.subTest(agent=name, command=command):
                    self.assertFalse(denied(spec, command))

    def test_other_routes_around_the_guard_are_denied(self) -> None:
        for name, spec in self.specs.items():
            for command in (
                "python -c \"import boto3; boto3.client('s3').delete_bucket(Bucket='b')\"",
                "sam deploy --no-confirm-changeset",
                "npx cdk deploy --require-approval never",
                "cdk destroy --force",
                "type %USERPROFILE%\\.aws\\credentials",
                "cat ~/.aws/sso/cache/token.json",
                "ada credentials print --account 1",
            ):
                with self.subTest(agent=name, command=command):
                    self.assertTrue(denied(spec, command))
            for command in ("sam validate --lint", "sam build", "cdk synth", "cdk diff"):
                with self.subTest(agent=name, command=command):
                    self.assertFalse(denied(spec, command))

    def test_only_the_aws_free_check_is_auto_approved(self) -> None:
        for name, spec in self.specs.items():
            with self.subTest(agent=name):
                self.assertTrue(auto_approved(spec, f"{GUARD} check -- iam list-users --profile ro"))
                self.assertTrue(auto_approved(spec, "python3 aws_command_guard.py check -- ec2 describe-instances --profile ro --region eu-west-1"))
                for command in (
                    f"{GUARD} run -- iam list-users --profile ro",
                    f"{GUARD} check -- iam list-users --profile ro; Remove-Item -Recurse x",
                    f"{GUARD} check -- iam list-users --profile ro && aws s3 rb s3://b",
                    f"{GUARD} check -- iam list-users --profile $(whoami)",
                    f"{GUARD} check -- iam list-users (Remove-Item x)",
                    f"{GUARD} check -- iam list-users | sh",
                ):
                    with self.subTest(agent=name, command=command):
                        self.assertFalse(auto_approved(spec, command))
                self.assertFalse(spec["toolsSettings"]["execute_bash"]["autoAllowReadonly"])

    def test_the_conductor_can_never_approve_a_write_but_aws_agent_can_be_asked(self) -> None:
        write = f"{GUARD} run --approve-write --account 444455556666 -- ec2 run-instances --profile ops --region eu-west-1"
        self.assertTrue(denied(self.specs["conductor"], write))
        self.assertFalse(denied(self.specs["aws-agent"], write))
        self.assertFalse(auto_approved(self.specs["aws-agent"], write))

    def test_aws_agent_still_has_no_auto_approved_tool(self) -> None:
        self.assertNotIn("allowedTools", self.specs["aws-agent"])


class ConductorRoutingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = load("aws-operations-conductor.json")
        self.prompt = self.spec["prompt"]

    def test_routing_is_a_gated_session_start_with_a_handoff_fallback(self) -> None:
        for phrase in (
            "session_create with agent set to exactly aws-agent",
            "folder AWS Operations/aws-agent",
            "wait for the person's explicit yes",
            "session_send once",
            "Never send to any other session",
            "do not retry and do not look for another route",
            "session_read_message",
            "Routing never widens what you may do",
        ):
            self.assertIn(phrase, self.prompt)

    def test_manifest_lists_the_session_tools_but_still_no_spawn_or_cron(self) -> None:
        manifest = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
        tools = set(manifest["permissions"]["mcpTools"])
        for tool in ("@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send",
                     "@kirocrew-dashboard/session_read_message"):
            self.assertIn(tool, tools)
        self.assertFalse(manifest["permissions"]["spawn"])
        self.assertFalse(manifest["permissions"]["cron"])
        self.assertFalse(any("spawn" in tool or "cron" in tool for tool in self.spec["tools"]))

    def test_conductor_resolves_paths_instead_of_assuming_a_default_install(self) -> None:
        self.assertIn("AWS_OPERATIONS_DATA_DIR", self.prompt)
        self.assertIn("KIROCREW_HOME", self.prompt)
        self.assertIn("folder of the loaded aws-cli SKILL.md", self.prompt)

    def test_aws_agent_prompt_carries_the_guard_and_production_confirmation(self) -> None:
        prompt = load("aws-agent.json")["prompt"]
        for phrase in ("aws_command_guard.py", "--approve-write", "--confirm-production",
                       "is production", "auditProfile"):
            self.assertIn(phrase, prompt)
        # No AWS account ID of any kind is baked into the prompt.
        self.assertEqual(re.findall(r"(?<!\d)\d{12}(?!\d)", prompt), [])


if __name__ == "__main__":
    unittest.main()
