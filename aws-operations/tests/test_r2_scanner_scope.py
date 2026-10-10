"""Round-2 scanner scope: no baked-in account, production gate, new read checks.

Offline: ``subprocess.run`` is patched to fail loudly in every test, so nothing
here can reach the AWS CLI.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from backend import audit, server
from backend import settings as scan_settings

ACCOUNT = "444455556666"
_ENV_KEYS = [name for name in dir(scan_settings) if name.startswith("ENV_")]
CLEAN_ENV = {key: value for key, value in os.environ.items() if not key.startswith("AWS_OPERATIONS_")}


class NoAws(unittest.TestCase):
    def setUp(self) -> None:
        guard = patch.object(audit.subprocess, "run", side_effect=AssertionError("real AWS CLI call"))
        guard.start()
        self.addCleanup(guard.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = Path(self.tmp.name) / "config.json"

    def write_config(self, data: dict[str, Any]) -> None:
        self.config.write_text(json.dumps(data), encoding="utf-8")

    def full(self, **extra: Any) -> dict[str, Any]:
        return {"auditAccount": ACCOUNT, "auditRegion": "eu-west-1", "auditProfile": "team-audit", **extra}


class SettingsTests(NoAws):
    def test_unconfigured_scanner_fails_closed_naming_every_missing_field(self) -> None:
        with self.assertRaises(scan_settings.ScanNotConfigured) as caught:
            scan_settings.load(self.config, environ={})
        message = str(caught.exception)
        self.assertIn("Configure the scanner", message)
        self.assertIn("Missing: account, Region, profile.", message)
        self.assertIn("There is no default account, Region or profile.", message)

    def test_settings_file_supplies_the_scope(self) -> None:
        self.write_config(self.full(extraRegions=["us-east-1", "eu-west-1"]))
        loaded = scan_settings.load(self.config, environ={})
        self.assertEqual((loaded.account, loaded.region, loaded.profile), (ACCOUNT, "eu-west-1", "team-audit"))
        self.assertEqual(loaded.extra_regions, ("us-east-1",))  # the primary Region is not repeated
        self.assertEqual(loaded.regions, ("eu-west-1", "us-east-1"))

    def test_environment_fills_fields_the_file_leaves_unset_and_the_file_wins(self) -> None:
        self.write_config({"auditAccount": ACCOUNT})
        env = {
            scan_settings.ENV_ACCOUNT: "999988887777",
            scan_settings.ENV_REGION: "eu-central-1",
            scan_settings.ENV_PROFILE: "env-audit",
        }
        loaded = scan_settings.load(self.config, environ=env)
        self.assertEqual((loaded.account, loaded.region, loaded.profile), (ACCOUNT, "eu-central-1", "env-audit"))

    def test_invalid_values_are_refused(self) -> None:
        cases = {
            "auditAccount": ("12345", "12-digit"),
            "auditRegion": ("Europe", "not an AWS Region"),
            "auditProfile": ("bad profile!", "plain AWS CLI profile"),
        }
        for field, (value, phrase) in cases.items():
            with self.subTest(field=field):
                self.write_config(self.full(**{field: value}))
                with self.assertRaisesRegex(scan_settings.ScanNotConfigured, phrase):
                    scan_settings.load(self.config, environ={})

    def test_default_and_admin_profiles_are_never_used(self) -> None:
        for profile in ("default", "kirocrew-admin", "AdminAccess"):
            with self.subTest(profile=profile):
                self.write_config(self.full(auditProfile=profile))
                with self.assertRaisesRegex(scan_settings.ScanNotConfigured, "never used"):
                    scan_settings.load(self.config, environ={})

    def test_broken_settings_file_fails_closed(self) -> None:
        self.config.write_text("{not json", encoding="utf-8")
        with self.assertRaisesRegex(scan_settings.ScanNotConfigured, "not valid JSON"):
            scan_settings.load(self.config, environ={})
        self.config.write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(scan_settings.ScanNotConfigured, "JSON object"):
            scan_settings.load(self.config, environ={})

    def test_unknown_account_is_production(self) -> None:
        self.write_config(self.full())
        self.assertEqual(scan_settings.load(self.config, environ={}).environment, "production")

    def test_only_an_explicit_non_production_listing_downgrades(self) -> None:
        self.write_config(self.full(nonProductionAccounts=[ACCOUNT]))
        self.assertEqual(scan_settings.load(self.config, environ={}).environment, "non-production")
        self.write_config(self.full(nonProductionAccounts=[ACCOUNT], productionAccounts=[ACCOUNT]))
        self.assertEqual(scan_settings.load(self.config, environ={}).environment, "production")

    def test_environment_production_list_is_merged_not_replaced(self) -> None:
        self.write_config(self.full(nonProductionAccounts=[ACCOUNT], productionAccounts=["111122223333"]))
        loaded = scan_settings.load(self.config, environ={scan_settings.ENV_PRODUCTION: ACCOUNT})
        self.assertEqual(loaded.production_accounts, frozenset({ACCOUNT, "111122223333"}))
        self.assertEqual(loaded.environment, "production")

    def test_production_scan_needs_the_explicit_opt_in(self) -> None:
        self.write_config(self.full())
        with self.assertRaisesRegex(scan_settings.ScanNotConfigured, "allowProductionScan"):
            scan_settings.require_scan_allowed(scan_settings.load(self.config, environ={}))
        self.write_config(self.full(allowProductionScan=True))
        scan_settings.require_scan_allowed(scan_settings.load(self.config, environ={}))
        self.write_config(self.full(nonProductionAccounts=[ACCOUNT]))
        scan_settings.require_scan_allowed(scan_settings.load(self.config, environ={}))

    def test_string_true_is_not_a_json_boolean_opt_in_but_env_true_is(self) -> None:
        self.write_config(self.full(allowProductionScan="yes please"))
        self.assertFalse(scan_settings.load(self.config, environ={}).allow_production_scan)
        self.write_config(self.full())
        loaded = scan_settings.load(self.config, environ={scan_settings.ENV_ALLOW_PRODUCTION: "true"})
        self.assertTrue(loaded.allow_production_scan)

    def test_too_many_extra_regions_are_refused(self) -> None:
        regions = [f"eu-west-{n}" for n in range(2, 4)] + [f"us-east-{n}" for n in (1, 2)] + [
            f"ap-southeast-{n}" for n in range(1, 6)
        ]
        self.write_config(self.full(extraRegions=regions))
        with self.assertRaisesRegex(scan_settings.ScanNotConfigured, "allows 8"):
            scan_settings.load(self.config, environ={})


class RunScanGateTests(NoAws):
    def test_unconfigured_scan_never_resolves_a_profile(self) -> None:
        with patch.dict(os.environ, CLEAN_ENV, clear=True), patch.object(audit, "CONFIG_PATH", self.config):
            with patch.object(audit, "_resolve_profile", side_effect=AssertionError("identity probe")):
                with self.assertRaisesRegex(audit.AuditProfileRequired, "Configure the scanner"):
                    audit.run_scan()

    def test_production_account_scan_is_refused_before_any_aws_call(self) -> None:
        self.write_config(self.full())
        with patch.dict(os.environ, CLEAN_ENV, clear=True), patch.object(audit, "CONFIG_PATH", self.config):
            with patch.object(audit, "_resolve_profile", side_effect=AssertionError("identity probe")):
                with self.assertRaisesRegex(audit.AuditProfileRequired, "treated as production"):
                    audit.run_scan()

    def test_approved_scope_is_what_the_scan_uses(self) -> None:
        self.write_config(self.full(nonProductionAccounts=[ACCOUNT], extraRegions=["us-east-1"]))
        with patch.dict(os.environ, CLEAN_ENV, clear=True), patch.object(audit, "CONFIG_PATH", self.config):
            with patch.object(audit, "_resolve_profile", return_value=(ACCOUNT, "team-audit", "eu-west-1")) as resolve:
                with patch.object(audit, "_scan_sync", return_value={"ok": True}) as scan:
                    with patch.object(audit, "_store_report"):
                        self.assertEqual(audit.run_scan(), {"ok": True})
        self.assertEqual(resolve.call_args.args[0].profile, "team-audit")
        scan.assert_called_once_with(ACCOUNT, "team-audit", "eu-west-1", ("us-east-1",), "non-production")

    def test_identity_in_another_account_is_refused_and_names_the_approved_one(self) -> None:
        self.write_config(self.full())
        config = scan_settings.load(self.config, environ={})
        identity = json.dumps({"Account": "111122223333", "Arn": "arn:aws:sts::111122223333:assumed-role/a/b"})
        with patch.object(audit, "_configured_region", return_value="eu-west-1"):
            with patch.object(audit, "_run_aws", return_value=(0, identity, "")):
                with self.assertRaisesRegex(audit.AuditProfileRequired, f"approved scope .*{ACCOUNT}"):
                    audit._resolve_profile(config)

    def test_scan_endpoint_shows_the_configure_message_when_unset(self) -> None:
        handler = object.__new__(server.Handler)
        handler.path = "/api/scan"
        handler.command = "POST"
        handler._body = lambda: b"{}"  # type: ignore[method-assign]
        handler._authorized = lambda _body: True  # type: ignore[method-assign]
        sent: list[tuple[int, dict]] = []
        handler._json = lambda status, payload: sent.append((status, payload))  # type: ignore[method-assign]
        with patch.dict(os.environ, CLEAN_ENV, clear=True), patch.object(audit, "CONFIG_PATH", self.config):
            handler.do_POST()
        status, payload = sent[0]
        self.assertEqual(status, 200)
        self.assertEqual(payload["state"], "setup_required")
        self.assertIn("Configure the scanner", payload["findings"][0]["detail"])
        self.assertIsNone(payload["profile"])
        self.assertIsNone(payload["region"])
        self.assertNotIn("account", payload)

    def test_saved_report_is_hidden_once_the_settings_are_cleared(self) -> None:
        cache = Path(self.tmp.name) / "last-report.json"
        cache.write_text(json.dumps({
            "account": ACCOUNT, "profile": "team-audit", "region": "eu-west-1",
            "generatedAt": audit._iso_now(), "limitations": [],
        }), encoding="utf-8")
        with patch.dict(os.environ, CLEAN_ENV, clear=True), patch.object(audit, "CACHE_PATH", cache):
            with patch.object(audit, "CONFIG_PATH", self.config):
                self.assertIsNone(audit.get_cached_report())
                self.write_config(self.full())
                self.assertEqual(audit.get_cached_report()["state"], "current")


class ReadCheckTests(NoAws):
    def scan(self) -> audit._Scan:
        return audit._Scan(ACCOUNT, "team-audit", "eu-west-1")

    @staticmethod
    def fake(scan: audit._Scan, table: dict[tuple[str, str], Any]) -> list[tuple]:
        calls: list[tuple] = []

        def read(service: str, operation: str, *args: str, **kwargs: Any) -> Any:
            calls.append((service, operation, args, kwargs.get("region")))
            value = table.get((service, operation))
            return value(args) if callable(value) else value

        scan.read = read  # type: ignore[method-assign]
        return calls

    @staticmethod
    def ids(scan: audit._Scan) -> dict[str, str]:
        return {item["id"]: item["severity"] for item in scan.findings}

    def test_lambda_listing_keeps_environment_values_inside_the_cli(self) -> None:
        scan = self.scan()
        commands: list[list[str]] = []

        def fake_run(command: list[str], profile: str, timeout: int) -> tuple[int, str, str]:
            commands.append(command)
            return 0, "{}", ""

        with patch.object(audit, "_run_aws", side_effect=fake_run):
            scan.scan_compute_and_network()
        listing = next(command for command in commands if command[:2] == ["lambda", "list-functions"])
        self.assertIn("--query", listing)
        query = listing[listing.index("--query") + 1]
        self.assertEqual(query, "{Functions: Functions[].{FunctionName: FunctionName}}")
        self.assertNotIn("Environment", query)

    def test_public_bucket_policy_is_critical_and_read_in_the_bucket_region(self) -> None:
        scan = self.scan()
        scan.account_public_block_complete = True
        calls = self.fake(scan, {
            ("s3api", "list-buckets"): {"Buckets": [{"Name": "site", "BucketRegion": "us-west-2"}]},
            ("s3api", "get-bucket-policy-status"): {"PolicyStatus": {"IsPublic": True}},
            ("s3api", "get-public-access-block"): AssertionError,
        })
        scan.scan_s3_buckets()
        self.assertEqual(self.ids(scan), {"s3_bucket_policy_public": "critical"})
        self.assertEqual(calls[1][3], "us-west-2")
        # The account-level block already covers every bucket, so no per-bucket read.
        self.assertNotIn("get-public-access-block", [call[1] for call in calls])

    def test_bucket_block_matters_only_when_the_account_block_is_incomplete(self) -> None:
        scan = self.scan()
        scan.account_public_block_complete = False
        self.fake(scan, {
            ("s3api", "list-buckets"): {"Buckets": [{"Name": "data"}]},
            ("s3api", "get-bucket-policy-status"): {},
            ("s3api", "get-public-access-block"): {"PublicAccessBlockConfiguration": {"BlockPublicAcls": True}},
        })
        scan.scan_s3_buckets()
        self.assertEqual(self.ids(scan), {"s3_bucket_public_block_incomplete": "medium"})
        self.assertEqual(scan.inventory["s3Buckets"], 1)

    def test_bucket_checks_are_bounded(self) -> None:
        scan = self.scan()
        scan.account_public_block_complete = True
        calls = self.fake(scan, {
            ("s3api", "list-buckets"): {"Buckets": [{"Name": f"b{n}"} for n in range(audit.MAX_BUCKETS + 5)]},
            ("s3api", "get-bucket-policy-status"): {},
        })
        scan.scan_s3_buckets()
        self.assertEqual(sum(call[1] == "get-bucket-policy-status" for call in calls), audit.MAX_BUCKETS)
        self.assertIn("stopped after 50 of 55 buckets", scan.truncated[0])

    def test_cloudfront_reads_the_global_endpoint_and_flags_weak_delivery(self) -> None:
        scan = self.scan()
        calls = self.fake(scan, {("cloudfront", "list-distributions"): {"DistributionList": {"Items": [{
            "Id": "E1",
            "DefaultCacheBehavior": {"ViewerProtocolPolicy": "allow-all"},
            "ViewerCertificate": {"MinimumProtocolVersion": "TLSv1"},
            "Origins": {"Items": [{"DomainName": "site.s3.eu-west-1.amazonaws.com", "S3OriginConfig": {"OriginAccessIdentity": ""}}]},
            "WebACLId": "",
        }]}}})
        scan.scan_cloudfront()
        self.assertEqual(calls[0][3], "us-east-1")
        self.assertEqual(self.ids(scan), {
            "cloudfront_http_allowed": "medium",
            "cloudfront_weak_tls": "medium",
            "cloudfront_s3_origin_without_oac": "high",
            "cloudfront_no_waf": "info",
        })

    def test_cloudfront_with_oac_and_https_is_quiet(self) -> None:
        scan = self.scan()
        self.fake(scan, {("cloudfront", "list-distributions"): {"DistributionList": {"Items": [{
            "Id": "E2",
            "DefaultCacheBehavior": {"ViewerProtocolPolicy": "redirect-to-https"},
            "ViewerCertificate": {"MinimumProtocolVersion": "TLSv1.2_2021"},
            "Origins": {"Items": [{"DomainName": "site.s3.eu-west-1.amazonaws.com", "OriginAccessControlId": "OAC1"}]},
            "WebACLId": "arn:aws:wafv2:acl",
        }]}}})
        scan.scan_cloudfront()
        self.assertEqual(scan.findings, [])

    def test_cloudformation_reads_posture_fields_only(self) -> None:
        scan = self.scan()
        calls = self.fake(scan, {("cloudformation", "describe-stacks"): {"Stacks": [
            {"StackName": "app", "StackStatus": "ROLLBACK_COMPLETE", "EnableTerminationProtection": False},
            {"StackName": "nested", "StackStatus": "CREATE_COMPLETE", "ParentId": "arn:parent"},
            {"StackName": "safe", "StackStatus": "UPDATE_COMPLETE", "EnableTerminationProtection": True},
        ]}})
        scan.scan_cloudformation()
        self.assertEqual(calls[0][2], ("--query", audit._STACK_POSTURE_QUERY))
        self.assertNotIn("Outputs", audit._STACK_POSTURE_QUERY)
        self.assertNotIn("Parameters", audit._STACK_POSTURE_QUERY)
        found = sorted((item["id"], item["resource"]) for item in scan.findings)
        self.assertEqual(found, [
            ("cloudformation_stack_failed", "app"),
            ("cloudformation_termination_protection_off", "app"),
        ])

    def test_ecs_public_ip_and_describe_batches_of_ten(self) -> None:
        scan = self.scan()
        services = [f"arn:svc/{n}" for n in range(12)]
        calls = self.fake(scan, {
            ("ecs", "list-clusters"): {"clusterArns": ["arn:cluster/a"]},
            ("ecs", "list-services"): {"serviceArns": services},
            ("ecs", "describe-services"): lambda args: {"services": [{
                "serviceName": "web",
                "networkConfiguration": {"awsvpcConfiguration": {"assignPublicIp": "ENABLED"}},
            }]} if "arn:svc/0" in args else {"services": []},
        })
        scan.scan_ecs()
        batches = [call[2] for call in calls if call[1] == "describe-services"]
        self.assertEqual([len(batch) - 2 for batch in batches], [10, 2])
        self.assertEqual(self.ids(scan), {"ecs_service_public_ip": "medium"})
        self.assertEqual((scan.inventory["ecsClusters"], scan.inventory["ecsServices"]), (1, 12))

    def test_access_analyzer_external_finding_is_high(self) -> None:
        scan = self.scan()
        calls = self.fake(scan, {("accessanalyzer", "list-findings-v2"): {"findings": [
            {"resource": "arn:aws:s3:::shared", "resourceType": "AWS::S3::Bucket", "findingType": "ExternalAccess"},
            {"resource": "arn:aws:iam::r", "resourceType": "AWS::IAM::Role", "findingType": "UnusedIAMRole"},
        ]}})
        scan.scan_access_analyzer_findings([{"arn": "arn:analyzer", "status": "ACTIVE"}])
        self.assertIn('{"status":{"eq":["ACTIVE"]}}', calls[0][2])
        self.assertEqual(self.ids(scan), {
            "access_analyzer_external_access": "high",
            "access_analyzer_unused_access": "low",
        })

    def test_no_active_analyzer_is_an_info_note_not_a_pass(self) -> None:
        scan = self.scan()
        self.fake(scan, {})
        scan.scan_access_analyzer_findings([{"arn": "arn:analyzer", "status": "CREATING"}])
        self.assertEqual(self.ids(scan), {"access_analyzer_missing": "info"})

    def test_new_operations_are_read_allowlisted(self) -> None:
        for service, operation in (
            ("s3api", "get-bucket-policy-status"), ("cloudfront", "list-distributions"),
            ("cloudformation", "describe-stacks"), ("ecs", "describe-services"),
            ("accessanalyzer", "list-findings-v2"),
        ):
            with self.subTest(service=service):
                self.assertIn(operation, audit._READ_OPERATIONS[service])
        self.assertNotIn("s3", audit._READ_OPERATIONS)


class ExtraRegionTests(NoAws):
    def test_extra_regions_are_scanned_and_labelled(self) -> None:
        regions_seen: list[str] = []

        def fake_run(command: list[str], profile: str, timeout: int) -> tuple[int, str, str]:
            regions_seen.append(command[command.index("--region") + 1])
            if command[:2] == ["ec2", "get-ebs-encryption-by-default"]:
                return 0, json.dumps({"EbsEncryptionByDefault": False}), ""
            return 0, "{}", ""

        with patch.object(audit, "_run_aws", side_effect=fake_run):
            report = audit._scan_sync(ACCOUNT, "team-audit", "eu-west-1", ("us-east-1",), "non-production")
        self.assertEqual(report["regions"], ["eu-west-1", "us-east-1"])
        self.assertEqual(report["environment"], "non-production")
        ebs = sorted(item["region"] for item in report["findings"] if item["id"] == "ebs_default_encryption_off")
        self.assertEqual(ebs, ["eu-west-1", "us-east-1"])
        self.assertIn({"service": "ec2@us-east-1", "status": "checked"}, report["coverage"])
        self.assertIn("us-east-1", regions_seen)
        # IAM, billing and CloudFront are global and read once.
        self.assertEqual(sum(1 for item in report["coverage"] if item["service"].startswith("iam")), 1)


if __name__ == "__main__":
    unittest.main()
