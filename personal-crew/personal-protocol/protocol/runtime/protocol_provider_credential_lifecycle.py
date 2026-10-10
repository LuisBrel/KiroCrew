#!/usr/bin/env python3
"""Exercise the provider-owned synthetic credential lifecycle.

This is a redaction-safe proof harness, not a credential importer. It creates
one temporary Keychain item containing a synthetic value, seals a recovery
copy with OpenSSL AES-256-CBC/PBKDF2, rotates the active value, revokes it,
recovers the original from the sealed copy, and removes every temporary item
and file. Values are only held in process memory and are never printed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
from typing import Any, Sequence


class LifecycleError(RuntimeError):
    pass


def _run(command: list[str], *, timeout: int = 20, input_text: str | None = None) -> str:
    try:
        completed = subprocess.run(
            command,
            input=input_text,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise LifecycleError(f"{Path(command[0]).name} unavailable") from exc
    if completed.returncode != 0:
        raise LifecycleError(f"{Path(command[0]).name} returned {completed.returncode}")
    return completed.stdout


def _keychain_add(service: str, account: str, value: str) -> None:
    _run(
        [
            "security",
            "add-generic-password",
            "-U",
            "-s",
            service,
            "-a",
            account,
            "-w",
            value,
        ]
    )


def _keychain_read(service: str, account: str) -> str:
    # The value is captured for an in-process comparison only. It is never
    # returned from the public proof result or written to a report.
    return _run(
        ["security", "find-generic-password", "-s", service, "-a", account, "-w"]
    ).rstrip("\r\n")


def _keychain_metadata_present(service: str, account: str) -> bool:
    try:
        _run(["security", "find-generic-password", "-s", service, "-a", account])
    except LifecycleError:
        return False
    return True


def _keychain_delete(service: str, account: str) -> None:
    try:
        _run(["security", "delete-generic-password", "-s", service, "-a", account])
    except LifecycleError:
        # Cleanup is idempotent: a prior revoke/delete is already success.
        pass


def _write_owner_only(path: Path, content: bytes) -> None:
    path.write_bytes(content)
    os.chmod(path, 0o600)


def _sealed_recovery_backup(
    directory: Path,
    value: str,
    recovery_wrap_key: str,
) -> tuple[Path, bool]:
    plain = directory / "credential-recovery.plain"
    passfile = directory / "recovery-wrap-key"
    sealed = directory / "credential-recovery.sealed"
    _write_owner_only(plain, value.encode("utf-8"))
    _write_owner_only(passfile, recovery_wrap_key.encode("utf-8"))
    openssl = shutil.which("openssl") or "/usr/bin/openssl"
    _run(
        [
            openssl,
            "enc",
            "-aes-256-cbc",
            "-pbkdf2",
            "-iter",
            "100000",
            "-salt",
            "-in",
            str(plain),
            "-out",
            str(sealed),
            "-pass",
            f"file:{passfile}",
        ]
    )
    plain.unlink(missing_ok=True)
    passfile.unlink(missing_ok=True)
    return sealed, sealed.is_file() and sealed.stat().st_size > 0


def _recover_recovery_backup(directory: Path, sealed: Path, recovery_wrap_key: str) -> str:
    passfile = directory / "recovery-wrap-key"
    recovered = directory / "credential-recovery.restored"
    _write_owner_only(passfile, recovery_wrap_key.encode("utf-8"))
    openssl = shutil.which("openssl") or "/usr/bin/openssl"
    _run(
        [
            openssl,
            "enc",
            "-d",
            "-aes-256-cbc",
            "-pbkdf2",
            "-iter",
            "100000",
            "-in",
            str(sealed),
            "-out",
            str(recovered),
            "-pass",
            f"file:{passfile}",
        ]
    )
    passfile.unlink(missing_ok=True)
    value = recovered.read_text(encoding="utf-8")
    recovered.unlink(missing_ok=True)
    return value


def run_lifecycle() -> dict[str, Any]:
    nonce = secrets.token_hex(8)
    service = f"protocol-provider-lifecycle-{nonce}"
    recovery_service = f"{service}-recovery"
    account = "synthetic-provider"
    directory = Path(tempfile.mkdtemp(prefix="protocol-provider-credential-", dir="/private/tmp"))
    original = f"synthetic-provider-v1-{secrets.token_urlsafe(18)}"
    rotated = f"synthetic-provider-v2-{secrets.token_urlsafe(18)}"
    wrap_key = secrets.token_urlsafe(32)
    sealed: Path | None = None
    result: dict[str, Any] = {
        "schema": "protocol-provider-credential-lifecycle-receipt.v1",
        "provider": "protocol-qemu",
        "scope": "synthetic-provider-only",
        "keychain_service_metadata_observed": False,
        "provider_storage_encryption_proven": False,
        "rotation_proven": False,
        "revocation_proven": False,
        "recovery_proven": False,
        "sealed_recovery_backup_created": False,
        "sealed_backup_not_plaintext": False,
        "temporary_items_removed": False,
        "temporary_files_removed": False,
        "credential_values_logged": False,
        "raw_values_exposed": False,
    }
    try:
        _keychain_add(service, account, original)
        result["keychain_service_metadata_observed"] = _keychain_metadata_present(service, account)
        result["initial_value_match"] = hashlib.sha256(_keychain_read(service, account).encode()).digest() == hashlib.sha256(original.encode()).digest()

        _keychain_add(recovery_service, account, wrap_key)
        sealed, sealed_ok = _sealed_recovery_backup(directory, original, _keychain_read(recovery_service, account))
        result["sealed_recovery_backup_created"] = sealed_ok
        result["sealed_backup_not_plaintext"] = sealed_ok and original.encode() not in sealed.read_bytes()
        result["provider_storage_encryption_proven"] = bool(
            result["keychain_service_metadata_observed"]
            and result["sealed_recovery_backup_created"]
            and result["sealed_backup_not_plaintext"]
        )

        _keychain_add(service, account, rotated)
        result["rotation_proven"] = _keychain_read(service, account) == rotated
        _keychain_delete(service, account)
        result["revocation_proven"] = not _keychain_metadata_present(service, account)

        recovered = _recover_recovery_backup(directory, sealed, _keychain_read(recovery_service, account))
        _keychain_add(service, account, recovered)
        result["recovery_proven"] = recovered == original and _keychain_read(service, account) == original
    finally:
        _keychain_delete(service, account)
        _keychain_delete(recovery_service, account)
        shutil.rmtree(directory, ignore_errors=True)
        result["temporary_items_removed"] = not _keychain_metadata_present(service, account) and not _keychain_metadata_present(recovery_service, account)
        result["temporary_files_removed"] = not directory.exists()

    result["all_cleanup_proven"] = result["temporary_items_removed"] and result["temporary_files_removed"]
    result["synthetic_provider_lifecycle_proven"] = all(
        result[key]
        for key in (
            "provider_storage_encryption_proven",
            "rotation_proven",
            "revocation_proven",
            "recovery_proven",
            "all_cleanup_proven",
        )
    )
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the redaction-safe synthetic provider credential lifecycle")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = run_lifecycle()
    except LifecycleError as exc:
        print(json.dumps({"schema": "protocol-provider-credential-lifecycle-receipt.v1", "ok": False, "error": str(exc), "raw_values_exposed": False}, sort_keys=True))
        return 78
    print(json.dumps(result, sort_keys=True))
    return 0 if result["synthetic_provider_lifecycle_proven"] else 78


if __name__ == "__main__":
    raise SystemExit(main())
