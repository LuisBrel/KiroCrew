from __future__ import annotations

import hashlib
import hmac
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

from backend import audit, proxy_auth, server
from scripts import verify_package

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


class AwsOperationsContractTests(unittest.TestCase):
    def test_proxy_signature_binds_method_target_and_body(self) -> None:
        secret = "test-secret"
        timestamp = str(int(time.time()))
        body = b"{}"
        digest = hashlib.sha256(body).hexdigest()
        message = f"{timestamp}:POST:/api/scan:{digest}"
        signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        header = f"{timestamp}:{signature}"
        self.assertTrue(proxy_auth.verify_proxy_request(header, method="POST", target="/api/scan", body=body, secret=secret))
        self.assertFalse(proxy_auth.verify_proxy_request(header, method="GET", target="/api/scan", body=body, secret=secret))
        self.assertFalse(proxy_auth.verify_proxy_request(header, method="POST", target="/api/scan", body=b"tampered", secret=secret))

    def test_manifest_has_no_agent_cron_or_spawn_authority(self) -> None:
        manifest = json.loads((ROOT / "app.json").read_text())
        self.assertNotIn("crons", manifest)
        self.assertFalse(manifest["permissions"]["cron"])
        self.assertFalse(manifest["permissions"]["spawn"])
        self.assertIn("execute_bash", manifest["permissions"]["mcpTools"])

    def test_connection_sop_does_not_claim_a_recurring_app_schedule(self) -> None:
        sop = (ROOT / "sops/aws-account-connect.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Scan now", sop)
        self.assertNotIn("aws-operations/daily-security-scan", sop)
        self.assertNotIn("first scheduled run", sop)
        self.assertNotIn("daily recurrence", readme)

    def test_canonical_runtime_resources_are_declared(self) -> None:
        manifest = json.loads((ROOT / "app.json").read_text())
        self.assertEqual(manifest["agents"], ["agents/aws-agent.json", "agents/aws-operations-conductor.json"])
        self.assertEqual(manifest["skills"], ["skills/aws-cli", "setup/session-folders"])
        self.assertEqual(
            manifest["sops"],
            ["sops/aws-account-connect.md", "sops/daily-security-scan.md"],
        )
        agent = json.loads((ROOT / "agents/aws-agent.json").read_text())
        self.assertEqual(agent["skills"], ["aws-cli"])

    def test_verifier_resolves_manifest_ui_entry_from_ui_directory(self) -> None:
        manifest = json.loads((ROOT / "app.json").read_text())
        entry = Path(manifest["ui"]["entry"])
        self.assertFalse(entry.is_absolute())
        self.assertNotIn("..", entry.parts)
        self.assertEqual(
            verify_package.resolve_ui_entry(manifest),
            (ROOT / "ui" / "dist" / "index.mjs").resolve(),
        )

    def test_read_allowlist_rejects_write_operations(self) -> None:
        scan = audit._Scan("111122223333", SETTINGS.profile, SETTINGS.region)
        with self.assertRaisesRegex(RuntimeError, "not read-allowlisted"):
            scan.read("s3control", "put-public-access-block")

    def test_aws_binary_prefers_backend_path(self) -> None:
        with patch.object(audit.shutil, "which", return_value="/safe/path/aws") as which:
            self.assertEqual(audit._aws_binary(), "/safe/path/aws")
        which.assert_called_once_with("aws")

    def test_aws_binary_finds_homebrew_when_packaged_path_omits_it(self) -> None:
        with patch.object(audit.sys, "platform", "darwin"):
            with patch.object(
                audit.shutil, "which", side_effect=[None, "/opt/homebrew/bin/aws"]
            ) as which:
                self.assertEqual(audit._aws_binary(), "/opt/homebrew/bin/aws")
        self.assertEqual(
            which.call_args_list,
            [
                call("aws"),
                call("aws", path="/opt/homebrew/bin:/usr/local/bin"),
            ],
        )

    def test_aws_binary_non_mac_does_not_probe_homebrew(self) -> None:
        with patch.object(audit.sys, "platform", "linux"):
            with patch.object(audit.shutil, "which", return_value=None) as which:
                with self.assertRaises(audit.AuditProfileRequired):
                    audit._aws_binary()
        which.assert_called_once_with("aws")

    def test_aws_binary_missing_does_not_attempt_a_cloud_call(self) -> None:
        with patch.object(audit.sys, "platform", "darwin"):
            with patch.object(audit.shutil, "which", return_value=None):
                with patch.object(audit.subprocess, "run") as run:
                    with self.assertRaisesRegex(audit.AuditProfileRequired, "AWS CLI"):
                        audit._aws_binary()
        run.assert_not_called()

    def test_free_plan_subscription_errors_are_treated_as_disabled(self) -> None:
        self.assertTrue(
            audit._disabled_error(
                "SubscriptionRequiredException: The AWS Access Key Id needs a subscription for the service"
            )
        )
        self.assertTrue(
            audit._disabled_error(
                "OptInRequired: The AWS Access Key Id needs a subscription for the service"
            )
        )

    def test_opt_in_service_response_is_recorded_as_disabled(self) -> None:
        scan = audit._Scan("111122223333", SETTINGS.profile, SETTINGS.region)
        error = "OptInRequired: The AWS Access Key Id needs a subscription for the service"
        with patch.object(audit, "_run_aws", return_value=(254, "", error)):
            result = scan.read("redshift", "describe-clusters", disabled_is_empty=True)
        self.assertEqual(result, {})
        self.assertEqual(scan.coverage["redshift"], "disabled")

    def test_financial_report_excludes_budget_subscriber_addresses(self) -> None:
        scan = audit._Scan("111122223333", SETTINGS.profile, SETTINGS.region)
        responses = [
            {
                "accountPlanType": "FREE",
                "accountPlanStatus": "ACTIVE",
                "accountPlanRemainingCredits": {"amount": 120, "unit": "USD"},
                "accountPlanExpirationDate": "2027-01-01T00:00:00Z",
            },
            {
                "Budgets": [{
                    "BudgetName": "Monthly",
                    "BudgetType": "COST",
                    "TimeUnit": "MONTHLY",
                    "BudgetLimit": {"Amount": "50", "Unit": "USD"},
                    "CalculatedSpend": {"ActualSpend": {"Amount": "1", "Unit": "USD"}},
                }]
            },
            {"Notifications": [{"NotificationType": "ACTUAL", "ComparisonOperator": "GREATER_THAN", "Threshold": 85}]},
            {"Subscribers": [{"SubscriptionType": "EMAIL", "Address": "private@example.com"}]},
        ]
        with patch.object(scan, "read", side_effect=responses):
            scan.scan_financial_boundary()
        serialized = json.dumps(scan.report())
        self.assertNotIn("private@example.com", serialized)
        self.assertEqual(scan.budgets[0]["subscriberCount"], 1)

    def test_recent_activity_excludes_raw_cloudtrail_payload(self) -> None:
        scan = audit._Scan("111122223333", SETTINGS.profile, SETTINGS.region)
        payload = {
            "Events": [{
                "EventTime": "2026-01-01T00:00:00Z",
                "EventName": "GetCallerIdentity",
                "EventSource": "sts.amazonaws.com",
                "Username": "audit",
                "CloudTrailEvent": json.dumps({
                    "readOnly": True,
                    "secret": "must-not-escape",
                    "userIdentity": {"type": "AssumedRole"},
                }),
                "Resources": [],
            }]
        }
        with patch.object(scan, "read", return_value=payload):
            scan.scan_recent_activity()
        serialized = json.dumps(scan.report())
        self.assertNotIn("must-not-escape", serialized)
        self.assertNotIn("CloudTrailEvent", serialized)

    def test_financial_and_event_reads_never_add_cost_explorer(self) -> None:
        self.assertNotIn("ce", audit._READ_OPERATIONS)
        self.assertEqual(audit._READ_OPERATIONS["freetier"], {"get-account-plan-state"})
        self.assertIn("lookup-events", audit._READ_OPERATIONS["cloudtrail"])

    def test_new_scan_report_is_current(self) -> None:
        report = audit._Scan("111122223333", SETTINGS.profile, SETTINGS.region).report()
        self.assertEqual(report["state"], "current")

    def test_nested_account_imds_defaults_do_not_raise_a_false_alert(self) -> None:
        scan = audit._Scan("111122223333", SETTINGS.profile, SETTINGS.region)
        responses = [
            {"PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True,
                "IgnorePublicAcls": True,
                "BlockPublicPolicy": True,
                "RestrictPublicBuckets": True,
            }},
            {"EbsEncryptionByDefault": True},
            {"State": "block-all-sharing"},
            {"AccountLevel": {"HttpTokens": "required", "HttpPutResponseHopLimit": 2}},
        ]
        with patch.object(scan, "read", side_effect=responses):
            scan.scan_guardrails()
        self.assertNotIn("imdsv2_default_not_required", {item["id"] for item in scan.findings})

    def test_manual_scan_requires_the_dedicated_profile(self) -> None:
        with patch.object(audit, "_resolve_profile", side_effect=audit.AuditProfileRequired("missing")):
            with patch.object(audit, "_scan_sync", side_effect=AssertionError("scan")):
                with self.assertRaises(audit.AuditProfileRequired):
                    audit.run_scan()

    def test_manual_scan_rejects_a_profile_pointed_at_another_account(self) -> None:
        foreign_identity = json.dumps({
            "Account": "111122223333",
            "Arn": "arn:aws:sts::111122223333:assumed-role/audit/session",
        })
        with patch.object(audit, "_configured_region", return_value=SETTINGS.region):
            with patch.object(audit, "_run_aws", return_value=(0, foreign_identity, "")):
                with patch.object(audit, "_scan_sync", side_effect=AssertionError("inventory")):
                    with self.assertRaisesRegex(audit.AuditProfileRequired, "approved scope"):
                        audit.run_scan()

    def test_backend_startup_never_probes_aws(self) -> None:
        fake_server = Mock()
        with patch.object(server, "ThreadingHTTPServer", return_value=fake_server):
            with patch.object(audit, "run_scan", side_effect=AssertionError("automatic scan")):
                with patch.object(audit.subprocess, "run", side_effect=AssertionError("AWS call")):
                    server.main()
        fake_server.serve_forever.assert_called_once_with(poll_interval=0.5)
        fake_server.server_close.assert_called_once_with()

    def test_report_get_reads_cache_without_aws_or_refresh(self) -> None:
        handler = object.__new__(server.Handler)
        handler.path = "/api/report"
        handler.command = "GET"
        handler._authorized = Mock(return_value=True)
        handler._json = Mock()
        cached = {"state": "stale", "generatedAt": "2026-01-01T00:00:00Z"}
        with patch.object(audit, "get_cached_report", return_value=cached) as local_read:
            with patch.object(audit, "run_scan", side_effect=AssertionError("refresh")):
                with patch.object(audit.subprocess, "run", side_effect=AssertionError("AWS call")):
                    handler.do_GET()
        local_read.assert_called_once_with()
        handler._json.assert_called_once_with(200, cached)

    def test_report_get_without_cache_is_honest_and_local(self) -> None:
        handler = object.__new__(server.Handler)
        handler.path = "/api/report"
        handler.command = "GET"
        handler._authorized = Mock(return_value=True)
        handler._json = Mock()
        with patch.object(audit, "get_cached_report", return_value=None):
            with patch.object(audit.subprocess, "run", side_effect=AssertionError("AWS call")):
                handler.do_GET()
        response = handler._json.call_args.args[1]
        self.assertEqual(response["state"], "not_scanned")
        self.assertIsNone(response["generatedAt"])
        self.assertIsNone(response["attentionCount"])
        self.assertEqual(response["findings"], [])

    def test_saved_report_is_marked_stale_without_aws_call(self) -> None:
        report = {
            "account": SETTINGS.account,
            "profile": SETTINGS.profile,
            "region": SETTINGS.region,
            "generatedAt": "2026-01-01T00:00:00Z",
            "findings": [],
            "limitations": ["Original scope limit"],
            "nextAutomaticScanAfterSeconds": 86400,
        }
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "last-report.json"
            cache_path.write_text(json.dumps(report), encoding="utf-8")
            with patch.object(audit, "CACHE_PATH", cache_path):
                with patch.object(audit.subprocess, "run", side_effect=AssertionError("AWS call")):
                    visible = audit.get_cached_report()
        self.assertIsNotNone(visible)
        self.assertEqual(visible["state"], "stale")
        self.assertEqual(visible["findings"], [])
        self.assertNotIn("nextAutomaticScanAfterSeconds", visible)
        self.assertIn("older than 24 hours", visible["limitations"][-1])

    def test_saved_report_from_another_account_is_not_displayed(self) -> None:
        report = {
            "account": "111122223333",
            "profile": SETTINGS.profile,
            "region": SETTINGS.region,
            "generatedAt": audit._iso_now(),
            "limitations": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "last-report.json"
            cache_path.write_text(json.dumps(report), encoding="utf-8")
            with patch.object(audit, "CACHE_PATH", cache_path):
                self.assertIsNone(audit.get_cached_report())

    def test_explicit_scan_keeps_proxy_and_profile_gates(self) -> None:
        handler = object.__new__(server.Handler)
        handler.path = "/api/scan"
        handler.command = "POST"
        handler._body = Mock(return_value=b"{}")
        handler._authorized = Mock(return_value=False)
        handler._json = Mock()
        with patch.object(audit, "run_scan", side_effect=AssertionError("unauthorized scan")):
            handler.do_POST()
        handler._json.assert_called_once_with(403, {"ok": False, "code": "proxy_auth_required"})

        handler._authorized = Mock(return_value=True)
        handler._json = Mock()
        report = {"generatedAt": "2026-01-01T00:00:00Z"}
        with patch.object(audit, "run_scan", return_value=report) as scan:
            handler.do_POST()
        scan.assert_called_once_with()
        handler._json.assert_called_once_with(200, report)

    def test_setup_report_never_claims_a_scan_ran(self) -> None:
        report = server.setup_report("authenticate first")
        self.assertEqual(report["state"], "setup_required")
        self.assertIsNone(report["generatedAt"])
        self.assertEqual(report["attentionCount"], 1)
        self.assertNotIn("account", report)
        self.assertIsNone(report["plan"])
        self.assertEqual(report["budgets"], [])


if __name__ == "__main__":
    unittest.main()
