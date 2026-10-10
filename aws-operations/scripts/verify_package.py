#!/usr/bin/env python3
"""Deterministic safety and package checks for AWS Operations.

This package is the only source of the aws-agent and the aws-cli skill, so there
is no mirror to compare against another repository.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend import audit


FORBIDDEN_SERVICES = {"ce", "logs", "s3"}
# Allowlist, not a denylist: a write verb this list forgot cannot slip through.
READ_PREFIXES = ("get-", "list-", "describe-", "batch-get-", "lookup-")
READ_EXCEPTIONS = {("apigatewayv2", "export-api")}


def resolve_ui_entry(manifest: dict[str, object]) -> Path:
    """Resolve the manifest UI bundle from App Kit's ui-directory base."""
    ui = manifest["ui"]
    assert isinstance(ui, dict)
    entry = ui["entry"]
    assert isinstance(entry, str)
    ui_root = (ROOT / "ui").resolve()
    bundle = (ui_root / entry).resolve()
    assert bundle.is_relative_to(ui_root) and bundle.is_file(), entry
    return bundle


def main() -> None:
    manifest = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "aws-operations"
    assert manifest["version"] == "0.4.0"
    assert manifest["minKiroCrewVersion"] == "0.7.0"
    assert manifest["agents"] == ["agents/aws-agent.json", "agents/aws-operations-conductor.json"]
    # setup/session-folders is the shared folder-setup skill vendored into every app.
    assert manifest["skills"] == ["skills/aws-cli", "setup/session-folders"]
    assert manifest["sops"] == ["sops/aws-account-connect.md", "sops/daily-security-scan.md"]
    assert "crons" not in manifest
    assert manifest["permissions"]["cron"] is False
    assert manifest["permissions"]["spawn"] is False
    assert manifest["permissions"]["api"] == ["/apps/aws-operations/api"]
    assert "execute_bash" in manifest["permissions"]["mcpTools"]

    resolve_ui_entry(manifest)

    for relative in (
        manifest["backend"]["entryPoint"],
        *manifest["agents"],
        "skills/aws-cli/SKILL.md",
        *manifest["sops"],
    ):
        path = (ROOT / relative).resolve()
        assert path.is_relative_to(ROOT.resolve()) and path.is_file(), relative

    agent = json.loads((ROOT / manifest["agents"][0]).read_text(encoding="utf-8"))
    assert agent["name"] == "aws-agent"
    assert agent["skills"] == ["aws-cli"]
    assert "execute_bash" in agent["tools"]
    assert "kirocrew-audit" in agent["prompt"]
    assert "account-plan" in agent["prompt"]

    conductor = json.loads((ROOT / manifest["agents"][1]).read_text(encoding="utf-8"))
    assert conductor["name"] == "aws-operations-conductor"
    assert conductor["skills"] == ["aws-cli", "session-folders"]
    # Folder tools: the tree is read freely, every create asks; never the whole dashboard server.
    # Session tools route work to aws-agent; create and send always ask.
    dashboard = {tool for tool in conductor["tools"] if tool.startswith("@")}
    assert dashboard == {
        "@kirocrew-dashboard/chat_folder_tree",
        "@kirocrew-dashboard/chat_folder_create",
        "@kirocrew-dashboard/session_create",
        "@kirocrew-dashboard/session_send",
        "@kirocrew-dashboard/session_read_message",
    }
    assert dashboard <= set(manifest["permissions"]["mcpTools"])
    for gated in ("@kirocrew-dashboard/chat_folder_create", "@kirocrew-dashboard/session_create",
                  "@kirocrew-dashboard/session_send"):
        assert gated not in conductor["allowedTools"], gated
    # Read tools run freely; execute_bash always waits for approval; no network tools.
    assert "execute_bash" not in conductor["allowedTools"]
    assert not ({"web_fetch", "web_search"} & set(conductor["tools"]))
    assert conductor["prompt"].count("<!-- canonical-team-modes:v1 -->") == 1
    for rule in ("--profile", "Read-only by default", "explicit yes", "what is lost or exposed",
                 "dataTraceEnabled", "never run an AWS write yourself", "aws_command_guard.py"):
        assert rule in conductor["prompt"], rule
    # Both agents route AWS through the guard: direct aws calls are denied, only
    # the AWS-free `check` is auto-approved, and the conductor can never approve a write.
    guard = ROOT / "skills/aws-cli/scripts/aws_command_guard.py"
    assert guard.is_file()
    for spec in (agent, conductor):
        shell = spec["toolsSettings"]["execute_bash"]
        assert shell["autoAllowReadonly"] is False
        denied = [re.compile(pattern) for pattern in shell["deniedCommands"]]
        allowed = [re.compile(pattern) for pattern in shell["allowedCommands"]]
        assert any(p.search("aws s3 rm s3://bucket --recursive --profile p") for p in denied), spec["name"]
        assert not any(p.search("python aws_command_guard.py run -- s3api list-buckets --profile p") for p in denied)
        assert all("check" in p.pattern for p in allowed)
        assert not any(p.search("python aws_command_guard.py check -- iam list-users; rm -rf x") for p in allowed)
    assert any(re.compile(p).search("python g/aws_command_guard.py run --approve-write -- ec2 run-instances")
               for p in conductor["toolsSettings"]["execute_bash"]["deniedCommands"])

    source = (ROOT / "backend/audit.py").read_text(encoding="utf-8")
    operations = audit._READ_OPERATIONS
    assert not (set(operations) & FORBIDDEN_SERVICES)
    for service, names in operations.items():
        assert service and names
        assert all(
            name.startswith(READ_PREFIXES) or (service, name) in READ_EXCEPTIONS for name in names
        ), (service, names)
    audit_env = audit._audit_env()
    assert audit_env["AWS_SHARED_CREDENTIALS_FILE"] == os.devnull
    assert audit_env["AWS_EC2_METADATA_DISABLED"] == "true"
    assert not (set(audit_env) & audit._STRIPPED_ENV)
    # No baked-in scope: no 12-digit account literal in the backend, and an
    # empty configuration fails closed with the configure message.
    for name in ("backend/audit.py", "backend/settings.py", "backend/server.py"):
        assert not re.search(r"\b\d{12}\b", (ROOT / name).read_text(encoding="utf-8")), name
    for name in ("AUDIT_ACCOUNT", "AUDIT_REGION", "AUDIT_PROFILE"):
        assert not hasattr(audit, name), name
    try:
        audit.scan_settings.load(None, environ={})
    except audit.scan_settings.ScanNotConfigured as exc:
        assert "Configure the scanner" in str(exc)
    else:
        raise AssertionError("an unconfigured scanner must fail closed")
    # The identity gate: an assumed role in exactly the configured account.
    assert '":assumed-role/" not in arn' in source
    assert "account != config.account" in source
    server_source = (ROOT / "backend/server.py").read_text(encoding="utf-8")
    assert "audit.run_scan()" in server_source
    assert "audit.get_cached_report()" in server_source
    connection_sop = (ROOT / "sops/aws-account-connect.md").read_text(encoding="utf-8")
    assert "aws-operations/daily-security-scan" not in connection_sop
    assert not (ROOT / "tools/sync_aws_cli_skill.py").exists(), "retired mirror tool is back"
    print(f"PASS aws-operations package: {len(operations)} read-only AWS service groups")


if __name__ == "__main__":
    main()
