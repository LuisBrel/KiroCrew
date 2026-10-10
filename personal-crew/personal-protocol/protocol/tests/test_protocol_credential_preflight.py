from __future__ import annotations

from personal.protocol.runtime.protocol_credential_preflight import custody_is_admissible


def _summary(**overrides: object) -> dict[str, object]:
    result: dict[str, object] = {
        "managed_store": {"exists": True, "owner_only_mode": True},
        "identity_key": {"exists": True, "owner_only_mode": True},
        "application_tree": {
            "nsec_pattern_matches": 0,
            "exposed_nsec_pattern_matches": 0,
            "log_group_or_world_readable_files": 0,
            "retention_group_or_world_readable_files": 0,
        },
        "provider_storage_encryption_proven": True,
        "rotation_recovery_reviewed": True,
    }
    result.update(overrides)
    return result


def test_custody_gate_accepts_only_complete_provider_evidence() -> None:
    assert custody_is_admissible(_summary()) is True


def test_custody_gate_rejects_secret_shaped_log_matches() -> None:
    summary = _summary(
        application_tree={
            "nsec_pattern_matches": 1,
            "exposed_nsec_pattern_matches": 1,
            "log_group_or_world_readable_files": 0,
            "retention_group_or_world_readable_files": 0,
        }
    )

    assert custody_is_admissible(summary) is False


def test_custody_gate_rejects_unreviewed_provider_encryption_or_recovery() -> None:
    assert custody_is_admissible(_summary(provider_storage_encryption_proven=False)) is False
    assert custody_is_admissible(_summary(rotation_recovery_reviewed=False)) is False
