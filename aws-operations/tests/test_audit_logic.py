"""Unit tests for the scanner's pure logic. No test here may reach AWS.

Every test runs with ``subprocess.run`` patched to fail loudly, so a missed stub
raises instead of calling the AWS CLI. Scanner methods are driven through a fake
``_Scan.read`` keyed on ``(service, operation)``.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from unittest.mock import Mock, patch

from backend import audit, server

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


def _days_ago(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat().replace("+00:00", "Z")


class NoAwsTestCase(unittest.TestCase):
    """Base class: any real subprocess call is a test failure."""

    def setUp(self) -> None:
        guard = patch.object(audit.subprocess, "run", side_effect=AssertionError("real AWS CLI call"))
        guard.start()
        self.addCleanup(guard.stop)

    def scan(self) -> audit._Scan:
        return audit._Scan(ACCOUNT, SETTINGS.profile, SETTINGS.region)

    @staticmethod
    def fake_reads(scan: audit._Scan, table: dict[tuple[str, str], Any]) -> list[tuple]:
        """Replace ``scan.read`` with a lookup; values may be callables of ``args``."""
        calls: list[tuple] = []

        def read(service: str, operation: str, *args: str, **_kwargs: Any) -> Any:
            calls.append((service, operation, args))
            value = table.get((service, operation))
            return value(args) if callable(value) else value

        scan.read = read  # type: ignore[method-assign]
        return calls

    @staticmethod
    def ids(scan: audit._Scan) -> dict[str, str]:
        return {item["id"]: item["severity"] for item in scan.findings}


class SubprocessEnvironmentTests(NoAwsTestCase):
    AMBIENT = {
        "AWS_ACCESS_KEY_ID": "AKIAEXAMPLEEXAMPLE",
        "AWS_SECRET_ACCESS_KEY": "not-a-real-secret",
        "AWS_SESSION_TOKEN": "not-a-real-token",
        "AWS_PROFILE": "default",
        "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI": "/v2/credentials",
        "AWS_WEB_IDENTITY_TOKEN_FILE": "/tmp/token",
        "AWS_SHARED_CREDENTIALS_FILE": "/home/someone/.aws/credentials",
        "AWS_CONFIG_FILE": "/home/someone/.aws/config",
        "AWS_EC2_METADATA_DISABLED": "false",
    }

    def test_audit_env_refuses_file_ambient_and_instance_credentials(self) -> None:
        with patch.dict(os.environ, self.AMBIENT):
            env = audit._audit_env()
        self.assertEqual(env["AWS_SHARED_CREDENTIALS_FILE"], os.devnull)
        self.assertEqual(env["AWS_EC2_METADATA_DISABLED"], "true")
        self.assertFalse(set(env) & audit._STRIPPED_ENV)
        for key in self.AMBIENT:
            if key not in {"AWS_SHARED_CREDENTIALS_FILE", "AWS_CONFIG_FILE", "AWS_EC2_METADATA_DISABLED"}:
                self.assertNotIn(key, env)
        # The profile's own config file is still needed to resolve the audit profile.
        self.assertEqual(env["AWS_CONFIG_FILE"], "/home/someone/.aws/config")

    def test_run_aws_is_bounded_and_uses_only_the_named_profile(self) -> None:
        done = subprocess.CompletedProcess([], 0, "{}", "")
        with patch.dict(os.environ, self.AMBIENT):
            with patch.object(audit, "_aws_binary", return_value="/fake/aws"):
                with patch.object(audit.subprocess, "run", return_value=done) as run:
                    result = audit._run_aws(["sts", "get-caller-identity"], SETTINGS.profile, 7, region=SETTINGS.region)
        self.assertEqual(result, (0, "{}", ""))
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["/fake/aws", "sts", "get-caller-identity", "--profile", SETTINGS.profile])
        self.assertEqual(kwargs["timeout"], 7)
        self.assertIs(kwargs["stdin"], subprocess.DEVNULL)
        self.assertEqual(kwargs["env"]["AWS_SHARED_CREDENTIALS_FILE"], os.devnull)
        self.assertEqual(kwargs["env"]["AWS_DEFAULT_REGION"], SETTINGS.region)
        self.assertNotIn("AWS_ACCESS_KEY_ID", kwargs["env"])

    def test_run_aws_timeout_is_a_result_not_an_exception(self) -> None:
        with patch.object(audit, "_aws_binary", return_value="/fake/aws"):
            with patch.object(audit.subprocess, "run", side_effect=subprocess.TimeoutExpired("aws", 1)):
                self.assertEqual(audit._run_aws(["sts"], SETTINGS.profile, 1), (124, "", "AWS CLI request timed out"))

    def test_configured_region_reads_the_profile_not_an_injected_region(self) -> None:
        done = subprocess.CompletedProcess([], 0, SETTINGS.region + "\n", "")
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AWS_DEFAULT_REGION", None)
            with patch.object(audit, "_aws_binary", return_value="/fake/aws"):
                with patch.object(audit.subprocess, "run", return_value=done) as run:
                    self.assertEqual(audit._configured_region(SETTINGS), SETTINGS.region)
        env = run.call_args.kwargs["env"]
        self.assertNotIn("AWS_DEFAULT_REGION", env)
        self.assertEqual(env["AWS_SHARED_CREDENTIALS_FILE"], os.devnull)

    def test_configured_region_refuses_another_region(self) -> None:
        done = subprocess.CompletedProcess([], 0, "us-east-1\n", "")
        with patch.object(audit, "_aws_binary", return_value="/fake/aws"):
            with patch.object(audit.subprocess, "run", return_value=done):
                with self.assertRaisesRegex(audit.AuditProfileRequired, "must use"):
                    audit._configured_region(SETTINGS)

    def test_configured_region_unset_falls_back_to_the_configured_region(self) -> None:
        done = subprocess.CompletedProcess([], 1, "", "")
        with patch.object(audit, "_aws_binary", return_value="/fake/aws"):
            with patch.object(audit.subprocess, "run", return_value=done):
                self.assertEqual(audit._configured_region(SETTINGS), SETTINGS.region)

    def test_configured_region_timeout_fails_closed(self) -> None:
        with patch.object(audit, "_aws_binary", return_value="/fake/aws"):
            with patch.object(audit.subprocess, "run", side_effect=subprocess.TimeoutExpired("aws", 10)):
                with self.assertRaisesRegex(audit.AuditProfileRequired, "timed out"):
                    audit._configured_region(SETTINGS)


class ProfileResolutionTests(NoAwsTestCase):
    def resolve(self, rc: int, stdout: str) -> tuple[str, str, str]:
        with patch.object(audit, "_configured_region", return_value=SETTINGS.region):
            with patch.object(audit, "_run_aws", return_value=(rc, stdout, "")):
                return audit._resolve_profile(SETTINGS)

    def identity(self, account: str, arn: str) -> str:
        return json.dumps({"Account": account, "Arn": arn})

    def test_authentication_failure_never_falls_back(self) -> None:
        with self.assertRaisesRegex(audit.AuditProfileRequired, "admin profiles are never used"):
            self.resolve(255, "")

    def test_malformed_identity_is_refused(self) -> None:
        with self.assertRaisesRegex(audit.AuditProfileRequired, "invalid identity"):
            self.resolve(0, "not json")

    def test_non_account_identity_is_refused(self) -> None:
        with self.assertRaisesRegex(audit.AuditProfileRequired, "12-digit"):
            self.resolve(0, self.identity("12345", "arn:aws:sts::12345:assumed-role/a/b"))

    def test_long_lived_user_credentials_are_refused(self) -> None:
        arn = f"arn:aws:iam::{SETTINGS.account}:user/audit"
        with self.assertRaisesRegex(audit.AuditProfileRequired, "temporary STS"):
            self.resolve(0, self.identity(SETTINGS.account, arn))

    def test_configured_account_assumed_role_is_accepted(self) -> None:
        arn = f"arn:aws:sts::{SETTINGS.account}:assumed-role/kirocrew-audit/session"
        self.assertEqual(
            self.resolve(0, self.identity(SETTINGS.account, arn)),
            (SETTINGS.account, SETTINGS.profile, SETTINGS.region),
        )


class HelperTests(NoAwsTestCase):
    def test_safe_name_strips_control_characters_and_bounds_length(self) -> None:
        self.assertEqual(audit._safe_name("bad\x00\x1bname\n"), "badname")
        self.assertEqual(len(audit._safe_name("x" * 500)), 100)
        self.assertEqual(audit._safe_name(None), "AWS resource")
        self.assertEqual(audit._safe_name("", fallback=""), "")

    def test_parse_time_accepts_zulu_and_rejects_garbage(self) -> None:
        self.assertEqual(audit._parse_time("2026-01-01T00:00:00Z"), datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertIsNone(audit._parse_time("yesterday"))
        self.assertIsNone(audit._parse_time(None))  # type: ignore[arg-type]

    def test_access_denied_is_a_coverage_gap_not_a_disabled_service(self) -> None:
        self.assertFalse(audit._disabled_error("An error occurred (AccessDeniedException) when calling"))
        self.assertTrue(audit._disabled_error("NoSuchPublicAccessBlockConfiguration: none"))


class ReadTests(NoAwsTestCase):
    def test_read_builds_a_bounded_json_command(self) -> None:
        scan = self.scan()
        with patch.object(audit, "_run_aws", return_value=(0, '{"ok": 1}', "")) as run:
            self.assertEqual(scan.read("freetier", "get-account-plan-state", region="us-east-1"), {"ok": 1})
        command, profile, timeout = run.call_args.args
        self.assertEqual(
            command,
            ["freetier", "get-account-plan-state", "--region", "us-east-1", "--output", "json", "--no-cli-pager"],
        )
        self.assertEqual((profile, timeout), (SETTINGS.profile, 30))
        self.assertEqual(scan.coverage["freetier"], "checked")

    def test_denied_read_is_unavailable_even_when_disabled_is_empty(self) -> None:
        scan = self.scan()
        with patch.object(audit, "_run_aws", return_value=(254, "", "AccessDeniedException")):
            self.assertIsNone(scan.read("guardduty", "list-detectors", disabled_is_empty=True))
        report = scan.report()
        self.assertEqual(scan.coverage["guardduty"], "unavailable")
        gap = next(item for item in report["findings"] if item["id"] == "audit_coverage_incomplete")
        self.assertIn("guardduty", gap["detail"])

    def test_malformed_and_non_object_payloads(self) -> None:
        scan = self.scan()
        with patch.object(audit, "_run_aws", return_value=(0, "{not json", "")):
            self.assertIsNone(scan.read("iam", "list-users"))
        self.assertEqual(scan.coverage["iam"], "unavailable")
        scan = self.scan()
        with patch.object(audit, "_run_aws", return_value=(0, "[1, 2]", "")):
            self.assertEqual(scan.read("iam", "list-users"), {})


class IamTests(NoAwsTestCase):
    def test_root_and_password_findings(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("iam", "get-account-summary"): {"SummaryMap": {"AccountMFAEnabled": 0, "AccountAccessKeysPresent": 1}},
            ("iam", "get-account-password-policy"): {},
            ("iam", "list-users"): {"Users": []},
        })
        scan.scan_iam()
        self.assertEqual(
            self.ids(scan),
            {"root_mfa_missing": "critical", "root_access_key_present": "critical", "password_policy_missing": "medium"},
        )

    def test_only_active_keys_of_ninety_days_or_more_are_findings(self) -> None:
        keys = {
            "old-active": [{"Status": "Active", "CreateDate": _days_ago(120)}],
            "old-inactive": [{"Status": "Inactive", "CreateDate": _days_ago(400)}],
            "new-active": [{"Status": "Active", "CreateDate": _days_ago(30)}],
        }
        scan = self.scan()
        self.fake_reads(scan, {
            ("iam", "get-account-summary"): {"SummaryMap": {"AccountMFAEnabled": 1, "AccountAccessKeysPresent": 0}},
            ("iam", "get-account-password-policy"): {"PasswordPolicy": {}},
            ("iam", "list-users"): {"Users": [{"UserName": name} for name in keys]},
            ("iam", "list-access-keys"): lambda args: {"AccessKeyMetadata": keys[args[0].split("=", 1)[1]]},
        })
        scan.scan_iam()
        stale = [item for item in scan.findings if item["id"] == "stale_access_key"]
        self.assertEqual([item["resource"] for item in stale], ["old-active"])
        self.assertEqual(scan.inventory["iamUsers"], 3)
        self.assertEqual(len(scan.access_keys), 3)

    def test_unreadable_summary_raises_no_false_finding(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {})
        scan.scan_iam()
        self.assertEqual(scan.findings, [])


class FinancialTests(NoAwsTestCase):
    def budgets(self, scan: audit._Scan, plan: dict[str, Any]) -> None:
        self.fake_reads(scan, {
            ("freetier", "get-account-plan-state"): plan,
            ("budgets", "describe-budgets"): {"Budgets": [
                {"BudgetName": "Watched", "BudgetLimit": {"Amount": "50", "Unit": "USD"},
                 "CalculatedSpend": {"ActualSpend": {"Amount": "1", "Unit": "USD"}}},
                {"BudgetName": "Silent", "BudgetLimit": {"Amount": "0", "Unit": "USD"}},
            ]},
            ("budgets", "describe-notifications-for-budget"): lambda args: (
                {"Notifications": [{"NotificationType": "ACTUAL", "Threshold": 80}]}
                if args[2] == "--budget-name=Watched" else {"Notifications": []}
            ),
            ("budgets", "describe-subscribers-for-notification"): {"Subscribers": [{"Address": "x@example.com"}]},
        })
        scan.scan_financial_boundary()

    def test_paid_plan_and_budget_gaps(self) -> None:
        scan = self.scan()
        self.budgets(scan, {"accountPlanType": "PAID", "accountPlanStatus": "ACTIVE"})
        found = self.ids(scan)
        self.assertEqual(found["free_plan_not_active"], "critical")
        self.assertEqual(found["multiple_cost_budgets"], "medium")
        silent = [item for item in scan.findings if item["id"] == "budget_notification_missing"]
        self.assertEqual([item["resource"] for item in silent], ["Silent"])
        watched = next(item for item in scan.budgets if item["name"] == "Watched")
        self.assertEqual(watched["percentUsed"], 2.0)
        self.assertIsNone(next(item for item in scan.budgets if item["name"] == "Silent")["percentUsed"])

    def test_usage_budget_is_checked_but_kept_out_of_the_money_view(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("freetier", "get-account-plan-state"): {"accountPlanType": "FREE", "accountPlanStatus": "ACTIVE",
                                                     "accountPlanRemainingCredits": {"amount": 90, "unit": "USD"}},
            ("budgets", "describe-budgets"): {"Budgets": [
                {"BudgetName": "Data", "BudgetType": "USAGE", "BudgetLimit": {"Amount": "5", "Unit": "GB"}},
            ]},
            ("budgets", "describe-notifications-for-budget"): {"Notifications": []},
        })
        scan.scan_financial_boundary()
        self.assertEqual(scan.budgets, [])
        self.assertEqual(scan.inventory["costBudgets"], 1)
        self.assertEqual(self.ids(scan), {"budget_notification_missing": "high"})

    def test_low_credits_on_an_active_free_plan(self) -> None:
        scan = self.scan()
        self.budgets(scan, {
            "accountPlanType": "FREE",
            "accountPlanStatus": "ACTIVE",
            "accountPlanRemainingCredits": {"amount": "4.5", "unit": "USD"},
        })
        found = self.ids(scan)
        self.assertEqual(found["free_plan_credits_low"], "high")
        self.assertNotIn("free_plan_not_active", found)
        self.assertEqual(scan.plan["remainingAmount"], 4.5)


class GuardrailTests(NoAwsTestCase):
    def test_incomplete_account_guardrails(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("s3control", "get-public-access-block"): {"PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": False,
                "RestrictPublicBuckets": True,
            }},
            ("ec2", "get-ebs-encryption-by-default"): {"EbsEncryptionByDefault": False},
            ("ec2", "get-snapshot-block-public-access-state"): {"State": "unblocked"},
            ("ec2", "get-instance-metadata-defaults"): {"AccountLevel": {"HttpTokens": "optional"}},
        })
        scan.scan_guardrails()
        self.assertEqual(set(self.ids(scan)), {
            "s3_account_public_block_incomplete", "ebs_default_encryption_off",
            "public_snapshot_block_incomplete", "imdsv2_default_not_required",
        })

    def test_unreadable_guardrails_are_not_reported_as_failures(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {})
        scan.scan_guardrails()
        self.assertEqual(scan.findings, [])


class ExposureTests(NoAwsTestCase):
    def test_compute_network_and_function_urls(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("ec2", "describe-instances"): {"Reservations": [{"Instances": [{
                "PublicIpAddress": "203.0.113.10",
                "MetadataOptions": {"HttpTokens": "optional"},
                "Tags": [{"Key": "Name", "Value": "web-1"}],
            }]}]},
            ("ec2", "describe-security-groups"): {"SecurityGroups": [
                {"GroupName": "ssh", "IpPermissions": [{"FromPort": 22, "ToPort": 22, "IpRanges": [{"CidrIp": "0.0.0.0/0"}]}]},
                {"GroupName": "https", "IpPermissions": [{"FromPort": 443, "ToPort": 443, "Ipv6Ranges": [{"CidrIpv6": "::/0"}]}]},
                {"GroupName": "all", "IpPermissions": [{"IpProtocol": "-1", "IpRanges": [{"CidrIp": "0.0.0.0/0"}]}]},
                {"GroupName": "private", "IpPermissions": [{"FromPort": 22, "ToPort": 22, "IpRanges": [{"CidrIp": "10.0.0.0/8"}]}]},
            ]},
            ("lambda", "list-functions"): {"Functions": [{"FunctionName": "open"}, {"FunctionName": "iam"}]},
            # The second config stands for an alias URL, which only the list call returns.
            ("lambda", "list-function-url-configs"): lambda args: {"FunctionUrlConfigs": [
                {"AuthType": "AWS_IAM"},
                {"AuthType": "NONE" if args[0] == "--function-name=open" else "AWS_IAM"},
            ]},
        })
        scan.scan_compute_and_network()
        by_resource = {(item["id"], item["resource"]): item["severity"] for item in scan.findings}
        self.assertEqual(by_resource, {
            ("ec2_public_ip", "web-1"): "medium",
            ("ec2_instance_imdsv1_allowed", "web-1"): "high",
            ("security_group_public_ingress", "ssh"): "high",
            ("security_group_public_ingress", "https"): "medium",
            ("security_group_public_ingress", "all"): "high",
            ("lambda_url_unauthenticated", "open"): "critical",
        })

    EXPORT = {
        "openapi": "3.0.1",
        "components": {"securitySchemes": {
            "sigv4": {"type": "apiKey", "name": "Authorization", "in": "header",
                      "x-amazon-apigateway-authtype": "awsSigv4"},
            "Midway": {"type": "apiKey", "name": "x-midway-token", "in": "header",
                       "x-amazon-apigateway-authtype": "custom",
                       "x-amazon-apigateway-authorizer": {"type": "request"}},
            "api_key": {"type": "apiKey", "name": "x-api-key", "in": "header"},
        }},
        "paths": {
            "/keyed": {"get": {"security": [{"api_key": []}]}},
            "/both": {"get": {"security": [{"api_key": [], "Midway": []}]}},
            "/ghost": {"get": {"security": [{"Undefined": []}]}},
            "/": {
                "get": {"responses": {}},
                "post": {"security": [{"sigv4": []}]},
                "options": {"x-amazon-apigateway-integration": {"type": "mock"}},
            },
            "/health": {"get": {"security": []}},
            "/items": {"x-amazon-apigateway-any-method": {"security": [{"Midway": []}, {}]}},
            "/admin": {"get": {"security": [{"NONE": []}]}},
            "/ok": {"get": {"security": [{"Midway": []}]}, "parameters": []},
        },
    }

    def rest_table(self, stages: dict[str, Any]) -> dict[tuple[str, str], Any]:
        return {
            ("apigateway", "get-rest-apis"): {"items": [{"id": "live", "name": "Live"}, {"id": "draft", "name": "Draft"}]},
            ("apigateway", "get-stages"): lambda args: stages if args[1] == "live" else {"item": []},
            ("apigateway", "get-resources"): {"items": [{"path": "/open", "resourceMethods": {
                "GET": {"authorizationType": "NONE"},
                "OPTIONS": {"authorizationType": "NONE", "methodIntegration": {"type": "MOCK"}},
                "POST": {"authorizationType": "CUSTOM"},
            }}]},
            ("apigatewayv2", "get-apis"): {"Items": []},
        }

    LOGGED_STAGE = {"stageName": "prod", "accessLogSettings": {"destinationArn": "arn:aws:logs:x"}}

    def test_unauthenticated_operations_follow_openapi_semantics(self) -> None:
        found = audit._unauthenticated_operations(self.EXPORT)
        self.assertEqual(sorted(found), [
            ("ANY", "/items", False),
            ("GET", "/", False),
            ("GET", "/admin", False),
            ("GET", "/ghost", False),
            ("GET", "/health", False),
            ("GET", "/keyed", False),
            ("OPTIONS", "/", True),
        ])
        inherited = {"security": [{"Midway": []}], "components": self.EXPORT["components"], "paths": {"/a": {"get": {}}}}
        self.assertEqual(audit._unauthenticated_operations(inherited), [])
        self.assertEqual(audit._unauthenticated_operations({"paths": "bad"}), [])

    def test_rest_routes_are_audited_from_the_deployed_export(self) -> None:
        scan = self.scan()
        calls = self.fake_reads(scan, self.rest_table({"item": [self.LOGGED_STAGE]}))
        exports: list[tuple] = []
        scan._export = lambda *args: exports.append(args) or self.EXPORT  # type: ignore[method-assign]
        scan.scan_api_gateway()
        critical = sorted(item["detail"].split(" on stage")[0] for item in scan.findings if item["severity"] == "critical")
        self.assertEqual(critical, ["ANY /items", "GET /", "GET /admin", "GET /ghost", "GET /health", "GET /keyed"])
        self.assertTrue(all(item["id"] == "api_gateway_unauthenticated_route" for item in scan.findings if item["severity"] == "critical"))
        self.assertEqual(self.ids(scan)["api_gateway_cors_preflight_open"], "info")
        self.assertEqual(exports, [(
            "apigateway", "get-export", "--rest-api-id", "live", "--stage-name=prod",
            "--export-type", "oas30", "--parameters", "extensions=apigateway", "--accepts", "application/json",
        )])
        # The live export answered, so the undeployed resource tree is not consulted,
        # and an API with no stage serves nothing and is not exported.
        self.assertNotIn("get-resources", {operation for _service, operation, _args in calls})

    def test_stage_data_trace_missing_access_log_and_implicit_sam_stage(self) -> None:
        scan = self.scan()
        stages = {"item": [
            {"stageName": "prod", "methodSettings": {"*/*": {"dataTraceEnabled": True, "loggingLevel": "INFO"}},
             "accessLogSettings": {"destinationArn": "arn:aws:logs:x"}},
            {"stageName": "Stage"},
        ]}
        self.fake_reads(scan, self.rest_table(stages))
        scan._export = lambda *args: {"paths": {}}  # type: ignore[method-assign]
        scan.scan_api_gateway()
        by_id = [(item["id"], item["severity"]) for item in scan.findings]
        self.assertEqual(sorted(by_id), [
            ("api_gateway_access_logs_off", "medium"),
            ("api_gateway_data_trace_enabled", "critical"),
            ("api_gateway_implicit_sam_stage", "medium"),
        ])

    def test_unreadable_export_falls_back_to_the_resource_tree(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, self.rest_table({"item": [self.LOGGED_STAGE]}))
        scan._export = lambda *args: None  # type: ignore[method-assign]
        scan.scan_api_gateway()
        self.assertEqual(
            [(item["id"], item["severity"], item["detail"].split(" has")[0]) for item in scan.findings],
            [("api_gateway_unauthenticated_route", "critical", "GET /open")],
        )
        self.assertIn("could not be read", scan.findings[0]["detail"])

    def test_http_api_export_and_websocket_connect_only(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("apigateway", "get-rest-apis"): {"items": []},
            ("apigatewayv2", "get-apis"): {"Items": [
                {"ApiId": "h1", "Name": "Http", "ProtocolType": "HTTP"},
                {"ApiId": "w1", "Name": "Socket", "ProtocolType": "WEBSOCKET"},
            ]},
            ("apigatewayv2", "get-stages"): lambda args: {"Items": [{
                "StageName": "$default", "AccessLogSettings": {"DestinationArn": "arn:aws:logs:x"},
                "DefaultRouteSettings": {"DataTraceEnabled": args[1] == "w1"},
            }]},
            ("apigatewayv2", "get-routes"): {"Items": [
                {"RouteKey": "$connect", "AuthorizationType": "NONE"},
                {"RouteKey": "$default", "AuthorizationType": "NONE"},
            ]},
        })
        exports: list[tuple] = []
        scan._export = lambda *args: exports.append(args) or {"paths": {"/open": {"get": {}}}}  # type: ignore[method-assign]
        scan.scan_api_gateway()
        self.assertEqual(
            sorted((item["id"], item["resource"], item["severity"]) for item in scan.findings),
            [
                ("api_gateway_data_trace_enabled", "Socket", "critical"),
                ("api_gateway_v2_unauthenticated_route", "Http", "critical"),
                ("api_gateway_v2_unauthenticated_route", "Socket", "critical"),
            ],
        )
        socket = next(item for item in scan.findings if item["resource"] == "Socket" and "Route" in item["detail"])
        self.assertIn("$connect", socket["detail"])
        self.assertEqual([args[:4] for args in exports], [("apigatewayv2", "export-api", "--api-id", "h1")])

    def test_export_reads_a_temporary_outfile_and_removes_it(self) -> None:
        scan = self.scan()
        seen: dict[str, Any] = {}

        def fake_run(command: list[str], profile: str, timeout: int) -> tuple[int, str, str]:
            outfile = command[command.index("--region") - 1]
            seen["outfile"] = outfile
            seen["command"] = command
            Path(outfile).write_text(json.dumps(self.EXPORT), encoding="utf-8")
            return 0, '{"contentType": "application/json"}', ""

        with patch.object(audit, "_run_aws", side_effect=fake_run):
            document = scan._export("apigateway", "get-export", "--rest-api-id", "a", "--stage-name", "prod")
        self.assertEqual(document, self.EXPORT)
        self.assertFalse(Path(seen["outfile"]).exists())
        self.assertFalse(Path(seen["outfile"]).parent.exists())
        self.assertEqual(seen["command"][:2], ["apigateway", "get-export"])
        self.assertEqual(scan.coverage["apigateway"], "checked")

    def test_export_with_unparseable_file_is_a_coverage_gap(self) -> None:
        scan = self.scan()

        def fake_run(command: list[str], profile: str, timeout: int) -> tuple[int, str, str]:
            Path(command[command.index("--region") - 1]).write_text("not json", encoding="utf-8")
            return 0, "{}", ""

        with patch.object(audit, "_run_aws", side_effect=fake_run):
            self.assertIsNone(scan._export("apigatewayv2", "export-api", "--api-id", "h1"))
        self.assertEqual(scan.coverage["apigatewayv2"], "unavailable")
        gap = next(item for item in scan.report()["findings"] if item["id"] == "audit_coverage_incomplete")
        self.assertIn("apigatewayv2", gap["detail"])

    def test_private_rest_api_routes_are_medium_not_critical(self) -> None:
        scan = self.scan()
        table = self.rest_table({"item": [self.LOGGED_STAGE]})
        table[("apigateway", "get-rest-apis")] = {"items": [
            {"id": "live", "name": "Live", "endpointConfiguration": {"types": ["PRIVATE"]}},
        ]}
        self.fake_reads(scan, table)
        scan._export = lambda *args: {"paths": {"/": {"get": {}}}}  # type: ignore[method-assign]
        scan.scan_api_gateway()
        self.assertEqual(self.ids(scan), {"api_gateway_unauthenticated_route": "medium"})

    def test_websocket_api_without_connect_route_is_critical(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("apigateway", "get-rest-apis"): {"items": []},
            ("apigatewayv2", "get-apis"): {"Items": [{"ApiId": "w1", "Name": "Socket", "ProtocolType": "WEBSOCKET"}]},
            ("apigatewayv2", "get-stages"): {"Items": [{"StageName": "prod", "AccessLogSettings": {"DestinationArn": "x"}}]},
            ("apigatewayv2", "get-routes"): {"Items": [{"RouteKey": "$default", "AuthorizationType": "NONE"}]},
        })
        scan.scan_api_gateway()
        self.assertEqual([item["title"] for item in scan.findings], ["WebSocket API has no $connect route"])
        self.assertEqual(scan.findings[0]["severity"], "critical")

    def test_failed_read_never_puts_cli_stderr_in_the_report(self) -> None:
        scan = self.scan()
        leak = "AKIAFAKEFAKEFAKE aws_session_token=FAKE-SECRET-VALUE"
        with patch.object(audit, "_run_aws", return_value=(255, "", leak)):
            self.assertIsNone(scan.read("iam", "list-users"))
        serialized = json.dumps(scan.report())
        self.assertNotIn("FAKE-SECRET-VALUE", serialized)
        self.assertNotIn("AKIAFAKE", serialized)

    def test_public_data_stores_and_edges(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("elbv2", "describe-load-balancers"): {"LoadBalancers": [
                {"LoadBalancerName": "public", "Scheme": "internet-facing"},
                {"LoadBalancerName": "inside", "Scheme": "internal"},
            ]},
            ("elb", "describe-load-balancers"): {"LoadBalancerDescriptions": []},
            ("rds", "describe-db-instances"): {"DBInstances": [{"DBInstanceIdentifier": "db1", "PubliclyAccessible": True}]},
            ("rds", "describe-db-clusters"): {"DBClusters": [{"DBClusterIdentifier": "c1", "PubliclyAccessible": False}]},
            ("redshift", "describe-clusters"): {"Clusters": [{"ClusterIdentifier": "rs1", "PubliclyAccessible": True}]},
            ("eks", "list-clusters"): {"clusters": ["open", "narrow"]},
            ("eks", "describe-cluster"): lambda args: {"cluster": {"resourcesVpcConfig": {
                "endpointPublicAccess": True,
                "publicAccessCidrs": ["0.0.0.0/0"] if args[0] == "--name=open" else ["198.51.100.0/24"],
            }}},
            ("opensearch", "list-domain-names"): {"DomainNames": [{"DomainName": "search"}]},
            ("opensearch", "describe-domain"): {"DomainStatus": {"DomainName": "search"}},
        })
        scan.scan_data_and_edges()
        self.assertEqual(
            sorted((item["id"], item["resource"]) for item in scan.findings),
            [
                ("eks_public_endpoint_unrestricted", "open"),
                ("internet_facing_load_balancer", "public"),
                ("opensearch_public_endpoint", "search"),
                ("rds_public", "db1"),
                ("redshift_public", "rs1"),
            ],
        )
        self.assertEqual(scan.inventory["loadBalancers"], 2)
        self.assertEqual(scan.inventory["rdsDatabases"], 2)


class RecentActivityTests(NoAwsTestCase):
    def test_access_key_ids_in_resource_names_are_masked(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {("cloudtrail", "lookup-events"): {"Events": [{
            "EventName": "CreateAccessKey", "CloudTrailEvent": "{}",
            "Resources": [{"ResourceName": "AKIAABCDEFGHIJKLMNOP"}, {"ResourceName": "alice"}],
        }]}})
        scan.scan_recent_activity()
        self.assertEqual(scan.recent_events[0]["resources"], ["AKIA...MNOP", "alice"])
        self.assertNotIn("AKIAABCDEFGHIJKLMNOP", json.dumps(scan.report()))


class AuditServiceAndReportTests(NoAwsTestCase):
    def test_no_trail_is_informational_and_not_counted_as_attention(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {("cloudtrail", "describe-trails"): {"trailList": []}})
        scan.scan_audit_services()
        report = scan.report()
        self.assertEqual(self.ids(scan), {"cloudtrail_no_trail": "info"})
        self.assertEqual(report["attentionCount"], 0)
        self.assertEqual(report["inventory"]["securityHubEnabled"], 0)

    def test_trail_that_stopped_logging_without_validation(self) -> None:
        scan = self.scan()
        self.fake_reads(scan, {
            ("cloudtrail", "describe-trails"): {"trailList": [
                {"Name": "main", "TrailARN": "arn:aws:cloudtrail:eu-north-1:111122223333:trail/main",
                 "LogFileValidationEnabled": False},
            ]},
            ("cloudtrail", "get-trail-status"): {"IsLogging": False},
        })
        scan.scan_audit_services()
        self.assertEqual(self.ids(scan), {"cloudtrail_not_logging": "high", "cloudtrail_validation_off": "medium"})

    def test_report_orders_by_severity_and_counts_non_info(self) -> None:
        scan = self.scan()
        scan.finding("b", "low", "S", "t", "d")
        scan.finding("a", "info", "S", "t", "d")
        scan.finding("c", "critical", "S", "t", "d")
        scan.finding("d", "high", "S", "t", "d")
        report = scan.report()
        self.assertEqual([item["id"] for item in report["findings"]], ["c", "d", "b", "a"])
        self.assertEqual(report["attentionCount"], 3)

    def test_stored_report_round_trips_through_the_cache(self) -> None:
        report = self.scan().report()
        report["account"] = SETTINGS.account
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"
            with patch.object(audit, "DATA_DIR", data_dir), patch.object(audit, "CACHE_PATH", data_dir / "last-report.json"):
                audit._store_report(report)
                self.assertEqual(sorted(p.name for p in data_dir.iterdir()), ["last-report.json"])
                visible = audit.get_cached_report()
        self.assertEqual(visible["state"], "current")
        self.assertEqual(visible["findings"], report["findings"])


class ServerInputTests(NoAwsTestCase):
    def handler(self, path: str, body: bytes | None, authorized: bool = True) -> server.Handler:
        handler = object.__new__(server.Handler)
        handler.path = path
        handler.command = "POST"
        handler._body = Mock(return_value=body)
        handler._authorized = Mock(return_value=authorized)
        handler._json = Mock()
        return handler

    def test_scan_rejects_unexpected_input_before_scanning(self) -> None:
        handler = self.handler("/api/scan", b'{"profile": "kirocrew-admin"}')
        with patch.object(audit, "run_scan", side_effect=AssertionError("scan")):
            handler.do_POST()
        handler._json.assert_called_once_with(400, {"ok": False, "code": "unexpected_input"})

    def test_oversized_body_and_unknown_path(self) -> None:
        handler = self.handler("/api/scan", None)
        handler.do_POST()
        handler._json.assert_called_once_with(413, {"ok": False, "code": "body_too_large"})
        handler = self.handler("/api/other", b"")
        handler.do_POST()
        handler._json.assert_called_once_with(404, {"ok": False, "code": "not_found"})

    def test_profile_refusal_becomes_a_setup_report(self) -> None:
        handler = self.handler("/api/scan", b"")
        with patch.object(audit, "run_scan", side_effect=audit.AuditProfileRequired("not configured")):
            handler.do_POST()
        status, payload = handler._json.call_args.args
        self.assertEqual((status, payload["state"]), (200, "setup_required"))

    def test_body_reader_enforces_the_size_limit(self) -> None:
        handler = object.__new__(server.Handler)
        handler.headers = {"Content-Length": str(server.MAX_BODY_BYTES + 1)}
        handler.rfile = io.BytesIO(b"")
        self.assertIsNone(handler._body())
        handler.headers = {"Content-Length": "-1"}
        self.assertIsNone(handler._body())


class FreePlanGateTests(unittest.TestCase):
    """The skill's gate script is loaded by path; its AWS CLI calls are stubbed."""

    @classmethod
    def setUpClass(cls) -> None:
        path = ROOT / "skills/aws-cli/scripts/aws_free_plan_gate.py"
        spec = importlib.util.spec_from_file_location("aws_free_plan_gate", path)
        cls.gate = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(cls.gate)

    def test_embedded_self_tests_pass(self) -> None:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(self.gate.GateTests)
        result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
        self.assertTrue(result.wasSuccessful(), result.failures + result.errors)

    def test_a_hung_aws_call_fails_closed(self) -> None:
        with patch.object(self.gate.subprocess, "run", side_effect=subprocess.TimeoutExpired("aws", 1)) as run:
            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                code = self.gate.main(["check", "--profile", "kirocrew-admin", "--expected-account", "123456789012"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(stdout.getvalue())["status"], "FAIL")
        self.assertEqual(run.call_args.kwargs["timeout"], self.gate.AWS_CALL_TIMEOUT_SECONDS)


class SingleSourceTests(unittest.TestCase):
    """The package is the only authoring copy: no mirror tool, no host paths, qualified triggers."""

    def test_retired_mirror_tool_is_absent(self) -> None:
        self.assertFalse((ROOT / "tools/sync_aws_cli_skill.py").exists())
        for text_file in ("README.md", "app.json", "skills/aws-cli/SKILL.md"):
            text = (ROOT / text_file).read_text(encoding="utf-8")
            for retired in ("sync_aws_cli_skill", "AWS_CANONICAL_SKILL", "AWS_CANONICAL_AGENT"):
                self.assertNotIn(retired, text, text_file)
        highlights = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))["highlights"]
        self.assertFalse([line for line in highlights if "mirror" in line.lower()])

    def test_no_host_specific_paths(self) -> None:
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file() or {"node_modules", "dist", "__pycache__"} & set(path.parts):
                continue
            if path.suffix not in {".md", ".py", ".json", ".sh"} or path.name == "package-lock.json":
                continue
            if path == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8")
            if "/Users/" in text or "Desktop/agents" in text:
                offenders.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(offenders, [])

    def test_skill_triggers_are_qualified_with_aws(self) -> None:
        text = (ROOT / "skills/aws-cli/SKILL.md").read_text(encoding="utf-8")
        front = text.split("---", 2)[1]
        for bare in ('"deploy"', '"security"', '"cost"', '"governance"', '"Free Plan"', '"Free Tier"'):
            self.assertNotIn(bare, front)

    def test_agent_carries_the_projected_shared_modes_block(self) -> None:
        agent = json.loads((ROOT / "agents/aws-agent.json").read_text(encoding="utf-8"))
        prompt = agent["prompt"]
        self.assertEqual(prompt.count("<!-- canonical-team-modes:v1 -->"), 1)
        self.assertEqual(prompt.count("<!-- /canonical-team-modes:v1 -->"), 1)


if __name__ == "__main__":
    unittest.main()
