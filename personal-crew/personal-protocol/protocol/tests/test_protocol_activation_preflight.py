from __future__ import annotations

from copy import deepcopy

import yaml

from personal.protocol.runtime.protocol_activation_preflight import (
    MANIFEST,
    pilot_is_admissible,
    provider_inventory_is_admissible,
    remote_provider_is_admissible,
)


def _manifest() -> dict[str, object]:
    value = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def test_current_manifest_is_not_pilot_admissible() -> None:
    assert pilot_is_admissible(_manifest()) is False


def test_duplicate_provider_inventory_is_not_admissible(tmp_path) -> None:
    agents = tmp_path / "agents"
    agents.mkdir()
    (agents / "managed-agents.json").write_text(
        '[{"name":"Northstar · Personal Protocol Lead [PPL-01]",'
        '"persona_id":"one"},{"name":"Northstar · Personal Protocol Lead [PPL-01]",'
        '"persona_id":""}]',
        encoding="utf-8",
    )

    assert provider_inventory_is_admissible(tmp_path) is False


def test_remote_provider_is_not_admissible_without_assignment_or_worker(tmp_path) -> None:
    agents = tmp_path / "agents"
    agents.mkdir()
    (agents / "managed-agents.json").write_text("[]", encoding="utf-8")

    assert remote_provider_is_admissible(tmp_path) is False


def test_every_required_provider_gate_is_checked() -> None:
    manifest = _manifest()
    manifest["readiness"]["status"] = "READY_FOR_ACTIVATION"  # type: ignore[index]
    activation = manifest["activation"]  # type: ignore[index]
    for section in (
        "ingress_adapter",
        "safe_child_environment",
        "verified_relay_gateway",
        "provider_surface_audit",
        "credential_custody_audit",
        "protocol_supervisor",
    ):
        for key in list(activation[section]):  # type: ignore[index]
            if key in {
                "registered", "enabled", "live_buzz_hook", "credentials_available",
                "live_verifier_callback_available", "live_managed_path_proven_safe",
                "live_dispatch_wiring_proven", "agent_identity_relay_membership_proven",
                "provider_isolation_proven", "agent_record_deduplication_proven",
                "safe_codex_policy_persisted",
                "safe_harness_assignment_to_persona_proven",
                "provider_storage_encryption_proven",
                "rotation_recovery_reviewed", "registered_with_buzz",
            }:
                activation[section][key] = True  # type: ignore[index]
    for key in ("tools_enabled", "external_effects_enabled", "schedules_enabled", "side_effects_enabled"):
        activation[key] = False  # type: ignore[index]

    # The structure above is deliberately not enough if a required provider
    # record is missing; removing one gate must deny the pilot.
    missing = deepcopy(manifest)
    del missing["activation"]["provider_surface_audit"]["provider_isolation_proven"]  # type: ignore[index]
    assert pilot_is_admissible(missing) is False
