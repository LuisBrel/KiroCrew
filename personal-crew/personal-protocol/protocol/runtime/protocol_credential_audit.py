"""Metadata-only audit for Buzz-managed Protocol credential custody.

The audit intentionally reports counts, file modes, and field names only. It
never prints, persists, hashes, or returns credential values. File permissions
are useful evidence, but they do not prove encryption, keychain protection,
rotation, or recovery semantics; those remain provider-level review items.
"""

from __future__ import annotations

import json
import re
import stat
import subprocess
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence


SENSITIVE_FIELDS = frozenset(
    {"private_key", "private_key_nsec", "auth_tag", "secret", "token", "password"}
)
NSEC_PATTERN = re.compile(rb"nsec1[0-9a-z]{8,}")
KEYRING_SERVICE = "buzz-desktop"
BUZZ_CLI = str(Path.home() / ".local" / "bin" / "buzz")


@dataclass(frozen=True)
class FileCredentialAudit:
    path: str
    exists: bool
    mode: str | None
    owner_only_mode: bool
    readable_json: bool
    record_count: int
    records_with_sensitive_fields: int
    sensitive_field_occurrences: int
    nonempty_sensitive_values: int
    sensitive_values_exposed: bool = False


@dataclass(frozen=True)
class TreeExposureAudit:
    regular_files: int
    owner_only_files: int
    group_or_world_readable_files: int
    log_files: int
    log_group_or_world_readable_files: int
    retention_files: int
    retention_group_or_world_readable_files: int
    nsec_pattern_matches: int
    exposed_nsec_pattern_matches: int
    raw_values_exposed: bool = False


def audit_json_file(path: Path) -> FileCredentialAudit:
    """Inspect one JSON file without returning any secret value."""

    path = Path(path)
    try:
        info = path.stat()
    except OSError:
        return FileCredentialAudit(
            path=str(path),
            exists=False,
            mode=None,
            owner_only_mode=False,
            readable_json=False,
            record_count=0,
            records_with_sensitive_fields=0,
            sensitive_field_occurrences=0,
            nonempty_sensitive_values=0,
        )

    mode_value = stat.S_IMODE(info.st_mode)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return FileCredentialAudit(
            path=str(path),
            exists=True,
            mode=f"{mode_value:04o}",
            owner_only_mode=(mode_value & 0o077) == 0,
            readable_json=False,
            record_count=0,
            records_with_sensitive_fields=0,
            sensitive_field_occurrences=0,
            nonempty_sensitive_values=0,
        )

    records = value if isinstance(value, list) else [value]
    mappings = [row for row in records if isinstance(row, Mapping)]
    field_occurrences = 0
    records_with_fields = 0
    nonempty_values = 0
    for row in mappings:
        fields = [key for key in row if key in SENSITIVE_FIELDS]
        if fields:
            records_with_fields += 1
            field_occurrences += len(fields)
            nonempty_values += sum(_has_value(row[key]) for key in fields)

    return FileCredentialAudit(
        path=str(path),
        exists=True,
        mode=f"{mode_value:04o}",
        owner_only_mode=(mode_value & 0o077) == 0,
        readable_json=True,
        record_count=len(records),
        records_with_sensitive_fields=records_with_fields,
        sensitive_field_occurrences=field_occurrences,
        nonempty_sensitive_values=nonempty_values,
    )


def audit_protocol_credential_store(base: Path) -> dict[str, Any]:
    """Return a redaction-safe summary for one Buzz application data root."""

    base = Path(base)
    managed = audit_json_file(base / "agents" / "managed-agents.json")
    global_config = audit_json_file(base / "agents" / "global-agent-config.json")
    harness = audit_json_file(base / "custom_harnesses" / "protocol-safe-acp.json")
    harness_v2 = audit_json_file(base / "custom_harnesses" / "protocol-safe-acp-v2.json")
    identity = audit_file_metadata(base / "identity.key")
    identity_migrated = audit_file_metadata(base / "identity.migrated")
    tree = audit_tree_metadata(base)
    keyring = audit_keyring_metadata()
    provider_surface = audit_provider_credential_surface()
    return {
        "managed_store": asdict(managed),
        "global_config": asdict(global_config),
        "protocol_harness": asdict(harness),
        "protocol_harness_v2": asdict(harness_v2),
        "identity_key": identity,
        "identity_migrated_marker": identity_migrated,
        "plaintext_identity_key_present": bool(identity.get("exists")),
        "provider_keyring_migration_marker_present": bool(identity_migrated.get("exists")),
        "provider_keyring_metadata": keyring,
        "provider_keyring_item_observed": bool(keyring.get("item_present")),
        "provider_credential_surface": provider_surface,
        "application_tree": asdict(tree),
        "credential_values_exposed": False,
        "provider_storage_encryption_proven": False,
        "rotation_recovery_reviewed": False,
    }


def audit_keyring_metadata(service: str = KEYRING_SERVICE) -> dict[str, Any]:
    """Check for Buzz's keychain item without requesting its secret value.

    The command intentionally omits both ``-g`` and ``-w``. Only the service
    and account metadata are inspected; the returned report contains no raw
    command output, account value, keychain path, or credential material.
    """

    try:
        completed = subprocess.run(
            ["security", "find-generic-password", "-s", service],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {
            "service_expected": service == KEYRING_SERVICE,
            "item_present": False,
            "metadata_query_attempted": True,
            "secret_value_requested": False,
            "raw_values_exposed": False,
        }
    metadata = f"{completed.stdout}\n{completed.stderr}"
    return {
        "service_expected": service == KEYRING_SERVICE,
        "item_present": completed.returncode == 0 and '"svce"<blob>="buzz-desktop"' in metadata,
        "account_metadata_present": completed.returncode == 0 and '"acct"<blob>' in metadata,
        "metadata_query_attempted": True,
        "secret_value_requested": False,
        "raw_values_exposed": False,
    }


def audit_provider_credential_surface() -> dict[str, Any]:
    """Inspect Buzz's help surface without connecting to a relay or keyring."""

    executable = BUZZ_CLI if Path(BUZZ_CLI).is_file() else shutil.which("buzz")
    if not executable:
        return {
            "cli_present": False,
            "help_surface_observed": False,
            "rotation_recovery_surface_checked": False,
            "rotation_command_present": False,
            "recovery_command_present": False,
            "credential_rotation_recovery_receipt_proven": False,
            "secret_values_requested": False,
            "raw_values_exposed": False,
        }
    try:
        completed = subprocess.run(
            [executable, "agents", "--help"],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {
            "cli_present": True,
            "help_surface_observed": False,
            "rotation_recovery_surface_checked": False,
            "rotation_command_present": False,
            "recovery_command_present": False,
            "credential_rotation_recovery_receipt_proven": False,
            "secret_values_requested": False,
            "raw_values_exposed": False,
        }
    help_text = f"{completed.stdout}\n{completed.stderr}".lower()
    return {
        "cli_present": True,
        "help_surface_observed": completed.returncode == 0,
        "rotation_recovery_surface_checked": completed.returncode == 0,
        "rotation_command_present": bool(re.search(r"\brotate(?:[-_ ]key)?\b", help_text)),
        "recovery_command_present": bool(re.search(r"\brecover(?:y)?\b", help_text)),
        "credential_rotation_recovery_receipt_proven": False,
        "secret_values_requested": False,
        "raw_values_exposed": False,
    }


def audit_file_metadata(path: Path) -> dict[str, Any]:
    """Return mode/size metadata for a non-JSON credential file."""

    path = Path(path)
    try:
        info = path.stat()
    except OSError:
        return {"path": str(path), "exists": False, "mode": None, "size": 0, "owner_only_mode": False}
    mode_value = stat.S_IMODE(info.st_mode)
    return {
        "path": str(path),
        "exists": True,
        "mode": f"{mode_value:04o}",
        "size": info.st_size,
        "owner_only_mode": (mode_value & 0o077) == 0,
    }


def audit_tree_metadata(base: Path) -> TreeExposureAudit:
    """Scan file metadata and count secret-shaped matches without returning them."""

    counts = {
        "regular_files": 0,
        "owner_only_files": 0,
        "group_or_world_readable_files": 0,
        "log_files": 0,
        "log_group_or_world_readable_files": 0,
        "retention_files": 0,
        "retention_group_or_world_readable_files": 0,
        "nsec_pattern_matches": 0,
        "exposed_nsec_pattern_matches": 0,
    }
    base = Path(base)
    for path in base.rglob("*"):
        try:
            info = path.stat()
        except OSError:
            continue
        if not stat.S_ISREG(info.st_mode):
            continue
        counts["regular_files"] += 1
        mode_value = stat.S_IMODE(info.st_mode)
        if mode_value & 0o077:
            counts["group_or_world_readable_files"] += 1
        else:
            counts["owner_only_files"] += 1
        relative = str(path.relative_to(base)).lower()
        is_log = "/logs/" in f"/{relative}" or relative.endswith(".log")
        is_retention = relative.startswith("agents/retention/")
        if is_log:
            counts["log_files"] += 1
            if mode_value & 0o044:
                counts["log_group_or_world_readable_files"] += 1
        if is_retention:
            counts["retention_files"] += 1
            if mode_value & 0o044:
                counts["retention_group_or_world_readable_files"] += 1
        if info.st_size <= 8_000_000:
            try:
                matches = len(NSEC_PATTERN.findall(path.read_bytes()))
                counts["nsec_pattern_matches"] += matches
                # Owner-only identity/managed-store material is expected and
                # is already reported separately by its exact file audit. The
                # custody gate must reject secret-shaped data only when it is
                # in an exposed file (or in a log/retention artifact).
                if matches and (mode_value & 0o077 or is_log or is_retention):
                    counts["exposed_nsec_pattern_matches"] += matches
            except OSError:
                pass
    return TreeExposureAudit(**counts)


def _has_value(value: object) -> int:
    if value is None or value is False:
        return 0
    if isinstance(value, (str, bytes, Sequence, Mapping)) and len(value) == 0:
        return 0
    return 1


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Redaction-safe Buzz credential metadata audit")
    parser.add_argument("base", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_protocol_credential_store(args.base), sort_keys=True))
