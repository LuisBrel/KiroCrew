"""Final fail-closed gate before any Protocol ACP pilot.

The preflight is intentionally silent and returns exit 78 on every unmet gate.
It does not inspect or print credentials. The manifest is only admissible after
the corresponding provider-level evidence has been independently recorded;
local unit tests and declarative intent do not satisfy these gates.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

import yaml

try:
    from .protocol_provider_inventory import audit_managed_agent_inventory
    from .protocol_remote_provider_guard import audit_remote_provider_surface
except ImportError:  # standalone harness invocation
    from protocol_provider_inventory import audit_managed_agent_inventory
    from protocol_remote_provider_guard import audit_remote_provider_surface


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifest.yaml"
PREFLIGHT_LATCH = "PROTOCOL_ACTIVATION_PREFLIGHT_LATCH"
APP_SUPPORT = Path.home() / "Library" / "Application Support" / "xyz.block.buzz.app"


def _value(document: Mapping[str, Any], *path: str) -> Any:
    current: Any = document
    for key in path:
        if not isinstance(current, Mapping):
            return None
        current = current.get(key)
    return current


def pilot_is_admissible(manifest: Mapping[str, Any]) -> bool:
    """Require every provider and custody latch before a text-only pilot."""

    required_true = (
        ("activation", "ingress_adapter", "registered"),
        ("activation", "ingress_adapter", "enabled"),
        ("activation", "ingress_adapter", "live_buzz_hook"),
        ("activation", "ingress_adapter", "credentials_available"),
        ("activation", "ingress_adapter", "live_verifier_callback_available"),
        ("activation", "safe_child_environment", "live_managed_path_proven_safe"),
        ("activation", "verified_relay_gateway", "live_dispatch_wiring_proven"),
        ("activation", "verified_relay_gateway", "agent_identity_relay_membership_proven"),
        ("activation", "provider_surface_audit", "provider_isolation_proven"),
        ("activation", "provider_surface_audit", "agent_record_deduplication_proven"),
        ("activation", "provider_surface_audit", "safe_codex_policy_persisted"),
        ("activation", "provider_surface_audit", "safe_harness_assignment_to_persona_proven"),
        ("activation", "credential_custody_audit", "provider_storage_encryption_proven"),
        ("activation", "credential_custody_audit", "rotation_recovery_reviewed"),
        ("activation", "protocol_supervisor", "registered_with_buzz"),
    )
    if _value(manifest, "readiness", "status") != "READY_FOR_ACTIVATION":
        return False
    if any(_value(manifest, *path) is not True for path in required_true):
        return False
    if _value(manifest, "activation", "tools_enabled") is not False:
        return False
    if _value(manifest, "activation", "external_effects_enabled") is not False:
        return False
    if _value(manifest, "activation", "schedules_enabled") is not False:
        return False
    if _value(manifest, "activation", "side_effects_enabled") is not False:
        return False
    return True


def provider_inventory_is_admissible(base: Path | None = None) -> bool:
    """Require a readable, unambiguous managed-agent provider inventory."""

    root = base or Path(os.environ.get("BUZZ_APP_SUPPORT", str(APP_SUPPORT)))
    try:
        result = audit_managed_agent_inventory(root / "agents" / "managed-agents.json")
    except (OSError, UnicodeError, ValueError, yaml.YAMLError):
        return False
    return result.get("admissible_for_activation") is True


def remote_provider_is_admissible(base: Path | None = None) -> bool:
    """Require an assigned, integrated, credential-safe Buzz remote worker."""

    root = base or Path(os.environ.get("BUZZ_APP_SUPPORT", str(APP_SUPPORT)))
    try:
        result = audit_remote_provider_surface(root)
    except (OSError, UnicodeError, ValueError):
        return False
    return result.get("native_remote_provider_admissible") is True


def main() -> int:
    if os.environ.get(PREFLIGHT_LATCH) != "1":
        return 78
    try:
        document = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return 78
    if not isinstance(document, Mapping) or not pilot_is_admissible(document):
        return 78
    if not provider_inventory_is_admissible():
        return 78
    if not remote_provider_is_admissible():
        return 78
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
