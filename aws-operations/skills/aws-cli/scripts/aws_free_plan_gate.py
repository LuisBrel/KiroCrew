#!/usr/bin/env python3
"""Fail-closed AWS Free Plan pre-write gate.

The gate performs read-only AWS calls and emits JSON evidence. It never writes
AWS state and never reads or prints credential values.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import unittest
from typing import Any, Sequence


ACCOUNT_ID_RE = re.compile(r"^[0-9]{12}$")
AWS_CALL_TIMEOUT_SECONDS = 120

FORBIDDEN_ACTIONS = {
    "freetier:upgradeaccountplan",
    "organizations:createorganization",
    "organizations:accepthandshake",
    "organizations:inviteaccounttoorganization",
    "organizations:createaccount",
    "organizations:creategovcloudaccount",
    "guardduty:createdetector",
    "guardduty:enableorganizationadminaccount",
    "securityhub:enablesecurityhub",
    "securityhub:batchenablestandards",
    "securityhub:enableorganizationadminaccount",
    "inspector2:enable",
    "inspector2:enabledelegatedadminaccount",
    "config:putconfigurationrecorder",
    "config:putdeliverychannel",
    "config:startconfigurationrecorder",
    "cloudtrail:createtrail",
    "cloudtrail:updatetrail",
    "cloudtrail:startlogging",
    "cloudtrail:createeventdatastore",
    "access-analyzer:createanalyzer",
    "macie2:enablemacie",
    "detective:creategraph",
    "shield:createsubscription",
}

FORBIDDEN_PREFIXES = (
    "controltower:",
    "sso:",
    "sso-admin:",
)


# CLI namespaces whose IAM action prefix differs, after hyphens are dropped.
CLI_TO_IAM_PREFIX = {"configservice": "config"}


def normalize_action(value: str) -> str:
    """`service:Action`, `service action`, or a full `aws service action --flags` line."""
    tokens = value.strip().lower().split()
    if tokens and tokens[0] == "aws":
        tokens = tokens[1:]
    if not tokens:
        return ""
    if ":" in tokens[0] or len(tokens) == 1:
        action = tokens[0]
    else:
        action = tokens[0] + ":" + tokens[1]
    service, colon, name = action.replace("-", "").partition(":")
    return CLI_TO_IAM_PREFIX.get(service, service) + colon + name


# Both sides go through normalize_action, which drops hyphens: comparing a
# normalised action with the raw names would never match `access-analyzer:`
# or `sso-admin:`, so those actions would pass the gate unblocked.
_FORBIDDEN_NORMALIZED = frozenset(normalize_action(action) for action in FORBIDDEN_ACTIONS)
_FORBIDDEN_PREFIXES_NORMALIZED = tuple(normalize_action(prefix) for prefix in FORBIDDEN_PREFIXES)


def blocked_action(value: str) -> bool:
    stripped = value.strip()
    action = normalize_action(value)
    service, colon, name = action.partition(":")
    if not colon or not service or not name or stripped.startswith("-"):
        return True  # not a recognisable service:Action, so it cannot be cleared
    return action in _FORBIDDEN_NORMALIZED or action.startswith(_FORBIDDEN_PREFIXES_NORMALIZED)


def run_aws(arguments: Sequence[str], profile: str) -> subprocess.CompletedProcess[str]:
    """Run one bounded read-only AWS CLI call; a timeout fails closed as a non-zero result."""
    env = os.environ.copy()
    env["AWS_PAGER"] = ""
    env["AWS_CLI_AUTO_PROMPT"] = "off"
    command = ["aws", *arguments, "--profile", profile, "--no-cli-pager"]
    try:
        return subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            env=env,
            timeout=AWS_CALL_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, 124, "", "AWS CLI request timed out")


def parse_json_result(result: subprocess.CompletedProcess[str], label: str) -> Any:
    if result.returncode != 0:
        raise RuntimeError(f"{label} unavailable")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{label} malformed") from exc


def evaluate_snapshot(
    caller: dict[str, Any],
    plan: dict[str, Any],
    expected_account: str,
    organization_state: str,
    planned_actions: Sequence[str],
) -> tuple[bool, list[str]]:
    failures: list[str] = []
    if caller.get("Account") != expected_account:
        failures.append("caller account does not match expected account")
    if plan.get("accountId") != expected_account:
        failures.append("plan account does not match expected account")
    if plan.get("accountPlanType") != "FREE":
        failures.append("account plan is not FREE")
    if plan.get("accountPlanStatus") != "ACTIVE":
        failures.append("account plan is not ACTIVE")
    credits = plan.get("accountPlanRemainingCredits")
    if not isinstance(credits, dict):
        failures.append("remaining credits are unknown")
    else:
        amount = credits.get("amount")
        unit = credits.get("unit")
        if not isinstance(amount, (int, float)) or amount <= 0 or unit != "USD":
            failures.append("remaining credits are zero, invalid, or not USD")
    if organization_state != "NOT_IN_USE":
        failures.append("Organizations state is not confirmed as NOT_IN_USE")
    if not planned_actions:
        failures.append("no planned write named: pass --planned-action service:Action for each write")
    blocked = [action for action in planned_actions if blocked_action(action)]
    if blocked:
        failures.append("blocked planned actions: " + ", ".join(blocked))
    return not failures, failures


def check(args: argparse.Namespace) -> int:
    if not ACCOUNT_ID_RE.fullmatch(args.expected_account):
        print("expected account must be a 12-digit AWS account ID", file=sys.stderr)
        return 2

    observed_at = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        caller = parse_json_result(
            run_aws(["sts", "get-caller-identity", "--output", "json"], args.profile),
            "caller identity",
        )
        plan = parse_json_result(
            run_aws(
                [
                    "freetier",
                    "get-account-plan-state",
                    "--region",
                    args.billing_region,
                    "--output",
                    "json",
                ],
                args.profile,
            ),
            "account plan",
        )
        organization = run_aws(
            ["organizations", "describe-organization", "--output", "json"],
            args.profile,
        )
        if organization.returncode == 0:
            organization_state = "MEMBER"
        elif "AWSOrganizationsNotInUseException" in organization.stderr:
            organization_state = "NOT_IN_USE"
        else:
            organization_state = "UNKNOWN"
    except RuntimeError as exc:
        evidence = {
            "status": "FAIL",
            "observed_at": observed_at,
            "profile": args.profile,
            "expected_account": args.expected_account,
            "failures": [str(exc)],
        }
        print(json.dumps(evidence, indent=2, sort_keys=True))
        return 1

    passed, failures = evaluate_snapshot(
        caller,
        plan,
        args.expected_account,
        organization_state,
        args.planned_action,
    )
    credits = plan.get("accountPlanRemainingCredits")
    evidence = {
        "status": "PASS" if passed else "FAIL",
        "observed_at": observed_at,
        "profile": args.profile,
        "caller_account": caller.get("Account"),
        "caller_arn": caller.get("Arn"),
        "plan_type": plan.get("accountPlanType"),
        "plan_status": plan.get("accountPlanStatus"),
        "remaining_credits": credits,
        "plan_expiration": plan.get("accountPlanExpirationDate"),
        "organizations_state": organization_state,
        "planned_actions": list(args.planned_action),
        "failures": failures,
    }
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


class GateTests(unittest.TestCase):
    def valid_snapshot(self) -> tuple[dict[str, Any], dict[str, Any]]:
        return (
            {"Account": "123456789012", "Arn": "arn:aws:iam::123456789012:user/test"},
            {
                "accountId": "123456789012",
                "accountPlanType": "FREE",
                "accountPlanStatus": "ACTIVE",
                "accountPlanRemainingCredits": {"amount": 100.0, "unit": "USD"},
            },
        )

    def test_valid_free_account_passes(self) -> None:
        caller, plan = self.valid_snapshot()
        passed, failures = evaluate_snapshot(
            caller, plan, "123456789012", "NOT_IN_USE", ["iam:UpdateAccountPasswordPolicy"]
        )
        self.assertTrue(passed)
        self.assertEqual(failures, [])

    def test_organization_membership_fails(self) -> None:
        caller, plan = self.valid_snapshot()
        passed, failures = evaluate_snapshot(
            caller, plan, "123456789012", "MEMBER", []
        )
        self.assertFalse(passed)
        self.assertIn("Organizations", failures[0])

    def test_zero_credits_fail(self) -> None:
        caller, plan = self.valid_snapshot()
        plan["accountPlanRemainingCredits"]["amount"] = 0
        passed, _ = evaluate_snapshot(caller, plan, "123456789012", "NOT_IN_USE", [])
        self.assertFalse(passed)

    def test_plan_upgrade_is_blocked(self) -> None:
        caller, plan = self.valid_snapshot()
        passed, failures = evaluate_snapshot(
            caller,
            plan,
            "123456789012",
            "NOT_IN_USE",
            ["freetier:UpgradeAccountPlan"],
        )
        self.assertFalse(passed)
        self.assertIn("freetier:UpgradeAccountPlan", failures[0])

    def test_control_tower_is_blocked(self) -> None:
        self.assertTrue(blocked_action("controltower:CreateLandingZone"))

    def test_read_action_is_not_blocked(self) -> None:
        self.assertFalse(blocked_action("iam:GetUser"))

    def test_full_command_lines_and_odd_spacing_are_blocked(self) -> None:
        for action in (
            "organizations create-organization --feature-set ALL",
            "aws organizations create-organization",
            "organizations  create-organization",
            "guardduty create-detector --enable",
            "securityhub enable-security-hub --enable-default-standards",
            "",
            "organizations",
            "--profile x",
        ):
            self.assertTrue(blocked_action(action), action)
        self.assertFalse(blocked_action("aws iam get-user --user-name=x"))

    def test_no_planned_action_fails(self) -> None:
        caller, plan = self.valid_snapshot()
        passed, failures = evaluate_snapshot(caller, plan, "123456789012", "NOT_IN_USE", [])
        self.assertFalse(passed)
        self.assertIn("no planned write", failures[-1])

    def test_hyphenated_service_names_are_blocked(self) -> None:
        for action in (
            "access-analyzer:CreateAnalyzer",
            "accessanalyzer create-analyzer",
            "sso-admin:CreatePermissionSet",
            "sso-admin create-instance",
            "organizations create-organization",
            "configservice put-configuration-recorder",
        ):
            self.assertTrue(blocked_action(action), action)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    check_parser = subparsers.add_parser("check", help="run the live read-only gate")
    check_parser.add_argument("--profile", required=True)
    check_parser.add_argument("--expected-account", required=True)
    check_parser.add_argument("--billing-region", default="us-east-1")
    check_parser.add_argument(
        "--planned-action", action="append", default=[],
        help="service:Action of a planned write; repeat once per write (none named = FAIL)",
    )
    subparsers.add_parser("self-test", help="run deterministic tests without AWS calls")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(GateTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
