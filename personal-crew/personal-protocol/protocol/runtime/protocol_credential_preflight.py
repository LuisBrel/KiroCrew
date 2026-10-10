"""Fail-closed custody gate before the Protocol ACP can start.

This gate never prints credential values. It requires an explicit provider
custody review latch and rejects application state that contains secret-shaped
material in readable logs/retention files. File modes alone are not treated as
proof of encryption, rotation, or recovery.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

try:
    from .protocol_credential_audit import audit_protocol_credential_store
except ImportError:  # standalone harness invocation
    from protocol_credential_audit import audit_protocol_credential_store


APP_SUPPORT = Path.home() / "Library" / "Application Support" / "xyz.block.buzz.app"
CUSTODY_LATCH = "PROTOCOL_CREDENTIAL_CUSTODY_LATCH"


def custody_is_admissible(summary: Mapping[str, Any]) -> bool:
    """Return whether provider custody evidence is sufficient for launch."""

    managed = summary.get("managed_store")
    identity = summary.get("identity_key")
    tree = summary.get("application_tree")
    if not isinstance(managed, Mapping) or not isinstance(identity, Mapping) or not isinstance(tree, Mapping):
        return False
    if not managed.get("exists") or not managed.get("owner_only_mode"):
        return False
    keyring = summary.get("provider_keyring_metadata")
    identity_stored_safely = (
        identity.get("exists") and identity.get("owner_only_mode")
    ) or (
        isinstance(keyring, Mapping)
        and keyring.get("item_present") is True
        and summary.get("provider_keyring_migration_marker_present") is True
        and summary.get("plaintext_identity_key_present") is False
    )
    if not identity_stored_safely:
        return False
    if int(tree.get("exposed_nsec_pattern_matches", tree.get("nsec_pattern_matches", 1))) != 0:
        return False
    if int(tree.get("log_group_or_world_readable_files", 1)) != 0:
        return False
    if int(tree.get("retention_group_or_world_readable_files", 1)) != 0:
        return False
    if summary.get("provider_storage_encryption_proven") is not True:
        return False
    if summary.get("rotation_recovery_reviewed") is not True:
        return False
    return True


def main() -> int:
    if os.environ.get(CUSTODY_LATCH) != "1":
        return 78
    try:
        summary = audit_protocol_credential_store(
            Path(os.environ.get("BUZZ_APP_SUPPORT", str(APP_SUPPORT)))
        )
    except Exception:
        return 78
    return 0 if custody_is_admissible(summary) else 78


if __name__ == "__main__":
    raise SystemExit(main())
