from __future__ import annotations

import json
import os
from pathlib import Path

from personal.protocol.runtime.protocol_credential_audit import (
    audit_json_file,
    audit_keyring_metadata,
    audit_protocol_credential_store,
    audit_provider_credential_surface,
)


def test_metadata_audit_counts_secrets_without_returning_values(tmp_path: Path) -> None:
    path = tmp_path / "managed.json"
    path.write_text(
        json.dumps(
            [
                {"private_key_nsec": "nsec1not-for-output", "auth_tag": ["auth"]},
                {"name": "no-secret"},
            ]
        ),
        encoding="utf-8",
    )
    os.chmod(path, 0o600)

    result = audit_json_file(path)

    assert result.mode == "0600"
    assert result.owner_only_mode
    assert result.record_count == 2
    assert result.records_with_sensitive_fields == 1
    assert result.sensitive_field_occurrences == 2
    assert result.nonempty_sensitive_values == 2
    assert result.sensitive_values_exposed is False
    assert not hasattr(result, "private_key_nsec")


def test_store_audit_marks_provider_questions_unproven(tmp_path: Path) -> None:
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "retention").mkdir()
    (tmp_path / "custom_harnesses").mkdir()
    (tmp_path / "logs").mkdir()
    (tmp_path / "agents" / "managed-agents.json").write_text("[]", encoding="utf-8")
    (tmp_path / "agents" / "global-agent-config.json").write_text("{}", encoding="utf-8")
    (tmp_path / "identity.key").write_text("nsec1fixture1", encoding="utf-8")
    os.chmod(tmp_path / "identity.key", 0o600)
    (tmp_path / "identity.migrated").write_text("1\n", encoding="utf-8")
    (tmp_path / "logs" / "agent.log").write_text("field only", encoding="utf-8")
    (tmp_path / "agents" / "retention" / "one.db").write_bytes(b"field only")
    (tmp_path / "custom_harnesses" / "protocol-safe-acp.json").write_text(
        '{"command":"/bin/sh","env":{}}', encoding="utf-8"
    )

    result = audit_protocol_credential_store(tmp_path)

    assert result["credential_values_exposed"] is False
    assert result["provider_storage_encryption_proven"] is False
    assert result["rotation_recovery_reviewed"] is False
    assert result["managed_store"]["readable_json"] is True
    assert result["identity_key"]["owner_only_mode"] is True
    assert result["plaintext_identity_key_present"] is True
    assert result["provider_keyring_migration_marker_present"] is True
    assert result["application_tree"]["log_files"] == 1
    assert result["application_tree"]["retention_files"] == 1
    assert result["application_tree"]["nsec_pattern_matches"] == 1
    assert result["application_tree"]["exposed_nsec_pattern_matches"] == 0


def test_keyring_metadata_check_never_requests_secret(monkeypatch) -> None:
    class Result:
        returncode = 0
        stdout = 'attributes: "svce"<blob>="buzz-desktop" "acct"<blob>="secrets"'
        stderr = ""

    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return Result()

    monkeypatch.setattr(
        "personal.protocol.runtime.protocol_credential_audit.subprocess.run",
        fake_run,
    )

    result = audit_keyring_metadata()

    assert result["item_present"] is True
    assert result["account_metadata_present"] is True
    assert result["secret_value_requested"] is False
    assert all(flag not in calls[0] for flag in ("-g", "-w"))


def test_provider_surface_check_records_missing_rotation_without_connecting(monkeypatch) -> None:
    class Result:
        returncode = 0
        stdout = "Commands: draft-create draft-update archive unarchive"
        stderr = ""

    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return Result()

    monkeypatch.setattr(
        "personal.protocol.runtime.protocol_credential_audit.subprocess.run",
        fake_run,
    )
    monkeypatch.setattr(
        "personal.protocol.runtime.protocol_credential_audit.Path.is_file",
        lambda self: True,
    )

    result = audit_provider_credential_surface()

    assert result["help_surface_observed"] is True
    assert result["rotation_recovery_surface_checked"] is True
    assert result["rotation_command_present"] is False
    assert result["credential_rotation_recovery_receipt_proven"] is False
    assert calls[0][1:] == ["agents", "--help"]
