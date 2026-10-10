"""R14 regressions for the scanner, the Free Plan gate and the dashboard bundle.

Offline: ``subprocess.run`` is patched to fail loudly and every AWS read is faked.
"""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from backend import audit

from backend import settings as scan_settings

# The app ships no account, Region or profile; tests configure one explicitly.
SETTINGS = scan_settings.ScanSettings(
    account="444455556666",
    region="eu-north-1",
    profile="kirocrew-audit",
    non_production_accounts=frozenset({"444455556666"}),
)
_SETTINGS_PATCH = patch.object(audit, "_load_settings", return_value=SETTINGS)


def setUpModule() -> None:
    _SETTINGS_PATCH.start()


def tearDownModule() -> None:
    _SETTINGS_PATCH.stop()

ROOT = Path(__file__).resolve().parents[1]
ACCOUNT = "111122223333"


def _gate():
    spec = importlib.util.spec_from_file_location("aws_free_plan_gate_r14", ROOT / "skills/aws-cli/scripts/aws_free_plan_gate.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class Offline(unittest.TestCase):
    def setUp(self) -> None:
        guard = patch.object(audit.subprocess, "run", side_effect=AssertionError("real AWS CLI call"))
        guard.start()
        self.addCleanup(guard.stop)

    def scan(self) -> audit._Scan:
        return audit._Scan(ACCOUNT, SETTINGS.profile, SETTINGS.region)

    @staticmethod
    def fake(scan: audit._Scan, table: dict[tuple[str, str], Any]) -> None:
        def read(service: str, operation: str, *args: str, **_kwargs: Any) -> Any:
            value = table.get((service, operation))
            return value(args) if callable(value) else value
        scan.read = read  # type: ignore[method-assign]


class GateTests(unittest.TestCase):
    gate = _gate()

    def test_full_command_lines_and_odd_spellings_are_blocked(self) -> None:
        for action in (
            "organizations create-organization --feature-set ALL",
            "aws organizations create-organization",
            "organizations  create-organization",
            "guardduty create-detector --enable",
            "securityhub enable-security-hub --enable-default-standards",
            "", "organizations", "--profile x",
        ):
            with self.subTest(action=action):
                self.assertTrue(self.gate.blocked_action(action))
        for action in ("iam:GetUser", "aws iam get-user --user-name=x", "s3api put-bucket-tagging"):
            with self.subTest(action=action):
                self.assertFalse(self.gate.blocked_action(action))

    def test_a_check_that_names_no_write_fails(self) -> None:
        caller = {"Account": "123456789012"}
        plan = {"accountId": "123456789012", "accountPlanType": "FREE", "accountPlanStatus": "ACTIVE",
                "accountPlanRemainingCredits": {"amount": 10, "unit": "USD"}}
        passed, failures = self.gate.evaluate_snapshot(caller, plan, "123456789012", "NOT_IN_USE", [])
        self.assertFalse(passed)
        self.assertIn("no planned write", failures[-1])
        passed, _ = self.gate.evaluate_snapshot(caller, plan, "123456789012", "NOT_IN_USE", ["iam:CreateRole"])
        self.assertTrue(passed)

    def test_docs_tell_the_agent_to_name_the_planned_write(self) -> None:
        skill = (ROOT / "skills/aws-cli/SKILL.md").read_text(encoding="utf-8")
        bootstrap = (ROOT / "skills/aws-cli/references/aws-free-plan-account-bootstrap.md").read_text(encoding="utf-8")
        self.assertIn("--planned-action", skill)
        self.assertIn("--planned-action", bootstrap)


class ScannerTests(Offline):
    def test_a_later_disabled_answer_keeps_an_earlier_failed_read_unavailable(self) -> None:
        scan = self.scan()
        answers = iter([(124, "", "timed out"), (254, "", "An error occurred (NoSuchEntity) when calling")])
        with patch.object(audit, "_run_aws", side_effect=lambda *a, **k: next(answers)):
            self.assertIsNone(scan.read("iam", "get-account-summary"))
            self.assertEqual(scan.read("iam", "get-account-password-policy", disabled_is_empty=True,
                                       empty_status="checked"), {})
        self.assertEqual(scan.coverage["iam"], "unavailable")

    def test_unreadable_budget_recipients_are_a_gap_not_a_high_finding(self) -> None:
        scan = self.scan()
        self.fake(scan, {
            ("freetier", "get-account-plan-state"): {"accountPlanType": "FREE", "accountPlanStatus": "ACTIVE",
                                                     "accountPlanRemainingCredits": {"amount": 90, "unit": "USD"}},
            ("budgets", "describe-budgets"): {"Budgets": [{"BudgetName": "Monthly", "BudgetLimit": {"Amount": "5", "Unit": "USD"}}]},
            ("budgets", "describe-notifications-for-budget"): {"Notifications": [{"NotificationType": "ACTUAL"}]},
            ("budgets", "describe-subscribers-for-notification"): None,
        })
        scan.scan_financial_boundary()
        self.assertNotIn("budget_notification_missing", {item["id"] for item in scan.findings})
        self.assertIsNone(scan.budgets[0]["subscriberCount"])
        self.assertIsNone(scan.budgets[0]["notifications"][0]["subscriberCount"])

    def test_a_budget_with_readable_empty_recipients_is_still_high(self) -> None:
        scan = self.scan()
        self.fake(scan, {
            ("freetier", "get-account-plan-state"): {"accountPlanType": "FREE", "accountPlanStatus": "ACTIVE",
                                                     "accountPlanRemainingCredits": {"amount": 90, "unit": "USD"}},
            ("budgets", "describe-budgets"): {"Budgets": [{"BudgetName": "Monthly", "BudgetLimit": {"Amount": "5", "Unit": "USD"}}]},
            ("budgets", "describe-notifications-for-budget"): {"Notifications": [{"NotificationType": "ACTUAL"}]},
            ("budgets", "describe-subscribers-for-notification"): {"Subscribers": []},
        })
        scan.scan_financial_boundary()
        self.assertEqual({item["id"]: item["severity"] for item in scan.findings}, {"budget_notification_missing": "high"})
        self.assertEqual(scan.budgets[0]["subscriberCount"], 0)

    def test_terminated_instances_are_not_inventoried_or_flagged(self) -> None:
        scan = self.scan()
        self.fake(scan, {
            ("ec2", "describe-instances"): {"Reservations": [{"Instances": [
                {"State": {"Name": "terminated"}},
                {"State": {"Name": "shutting-down"}},
                {"State": {"Name": "running"}, "MetadataOptions": {"HttpTokens": "optional"}},
            ]}]},
        })
        scan.scan_compute_and_network()
        self.assertEqual(scan.inventory["ec2Instances"], 1)
        self.assertEqual([item["id"] for item in scan.findings].count("ec2_instance_imdsv1_allowed"), 1)

    def test_inspector_status_is_read_from_the_nested_state(self) -> None:
        source = (ROOT / "backend/audit.py").read_text(encoding="utf-8")
        self.assertIn('(item.get("state") or {}).get("status") == "ENABLED"', source)


class DashboardBundleTests(unittest.TestCase):
    def test_src_and_dist_carry_the_same_r14_fixes(self) -> None:
        src = (ROOT / "ui/src/App.tsx").read_text(encoding="utf-8")
        dist = (ROOT / "ui/dist/index.mjs").read_text(encoding="utf-8")
        for text in (src, dist):
            self.assertNotIn("budgetSpend", text)
            self.assertIn("budgets overlap, so they are not summed", text)
            self.assertIn("formatMoney(topBudget.actualAmount, topBudget.unit)", text)
            self.assertIn("budget.subscriberCount === null", text)
            self.assertIn("report.findings.map((finding, index) =>", text)
        self.assertIn("${finding.id}:${finding.resource || ''}:${index}", src)
        self.assertIn('${finding.id}:${finding.resource || ""}:${index}', dist)


if __name__ == "__main__":
    unittest.main()
