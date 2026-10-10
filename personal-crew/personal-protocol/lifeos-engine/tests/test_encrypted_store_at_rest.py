from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path

import pytest

from runtime.app import build_runtime
from runtime.encrypted_store import (
    MAGIC,
    EncryptedLifeStore,
    EncryptedStoreError,
    EncryptedStoreLocked,
)
from runtime.migrations import MIGRATIONS, Migration, MigrationManager
from runtime.secure_store import SecureStoreGateway, StorageSecurityError
from runtime.services import LifeOSServices
from runtime.store import LifeStore

ROOT = Path(__file__).resolve().parents[1]
PASSPHRASE = "correct horse battery staple"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_encrypted_store_round_trip_contains_no_sqlite_or_personal_plaintext(tmp_path):
    path = tmp_path / "lifeos.db.enc"
    with build_runtime(
        ROOT,
        path,
        storage_backend="encrypted_memory",
        passphrase=PASSPHRASE,
    ) as runtime:
        result = runtime.services.submit_personal_evidence(
            "My unusual private phrase is glacier-orchid-4711",
            sensitivity="sensitive",
            privacy_mode="restricted",
        )
        evidence_id = result["id"]
        assert runtime.store.get(evidence_id, include_sealed=True) is not None
        assert runtime.store.storage_status()["encrypted_at_rest"] is True
    raw = path.read_bytes()
    assert raw.startswith(MAGIC)
    assert b"SQLite format 3" not in raw
    assert b"glacier-orchid-4711" not in raw
    assert not path.with_name(path.name + "-wal").exists()
    assert not path.with_name(path.name + "-shm").exists()
    with build_runtime(
        ROOT,
        path,
        storage_backend="encrypted_memory",
        passphrase=PASSPHRASE,
    ) as reopened:
        row = reopened.store.get(evidence_id, include_sealed=True)
        assert row["payload"]["statement"].endswith("glacier-orchid-4711")
        assert reopened.store.integrity_check() == "ok"


def test_wrong_passphrase_and_ciphertext_tampering_fail_closed(tmp_path):
    path = tmp_path / "lifeos.db.enc"
    with build_runtime(
        ROOT, path, storage_backend="encrypted_memory", passphrase=PASSPHRASE
    ):
        pass
    with pytest.raises(EncryptedStoreError, match="wrong passphrase|tampered"):
        EncryptedLifeStore(path, "this is the wrong passphrase", ROOT)
    raw = bytearray(path.read_bytes())
    raw[-32] ^= 0x01
    path.write_bytes(raw)
    with pytest.raises(EncryptedStoreError, match="wrong passphrase|tampered"):
        EncryptedLifeStore(path, PASSPHRASE, ROOT)


def test_single_process_lock_prevents_concurrent_writer(tmp_path):
    path = tmp_path / "lifeos.db.enc"
    first = EncryptedLifeStore(path, PASSPHRASE, ROOT)
    try:
        with pytest.raises(EncryptedStoreLocked):
            EncryptedLifeStore(path, PASSPHRASE, ROOT)
    finally:
        first.close()
    reopened = EncryptedLifeStore(path, PASSPHRASE, ROOT)
    reopened.close()


def test_failed_atomic_snapshot_reloads_last_durable_state(tmp_path):
    path = tmp_path / "lifeos.db.enc"
    state = {"armed": False}

    def fault(phase: str) -> None:
        if state["armed"] and phase == "before_replace":
            raise OSError("injected snapshot failure")

    store = EncryptedLifeStore(path, PASSPHRASE, ROOT, fault_injector=fault)
    services = LifeOSServices(store, ROOT)
    baseline = services.submit_personal_evidence("durable baseline")["id"]
    before = digest(path)
    state["armed"] = True
    with pytest.raises(EncryptedStoreError, match="not acknowledged"):
        services.submit_personal_evidence("must not survive failed durability")
    state["armed"] = False
    assert digest(path) == before
    assert store.get(baseline) is not None
    assert not store.search("must not survive")
    store.close()
    reopened = EncryptedLifeStore(path, PASSPHRASE, ROOT)
    try:
        assert reopened.get(baseline) is not None
        assert not reopened.search("must not survive")
    finally:
        reopened.close()


def test_verified_backend_allows_restricted_gateway_but_plaintext_does_not(tmp_path):
    plain = LifeStore(tmp_path / "plain.db", ROOT)
    try:
        gateway = SecureStoreGateway(plain)
        payload = {
            "statement": "restricted fact",
            "epistemic_type": "explicit",
            "source_role": "user",
            "learned_at": "2026-08-09T00:00:00+00:00",
            "event_time": None,
            "tags": [],
            "status": "evidence",
        }
        with pytest.raises(StorageSecurityError):
            gateway.put(
                "personal_evidence",
                payload,
                sensitivity="restricted",
                privacy_mode="restricted",
            )
    finally:
        plain.close()
    encrypted = EncryptedLifeStore(tmp_path / "encrypted.db.enc", PASSPHRASE, ROOT)
    try:
        gateway = SecureStoreGateway(encrypted, security_profile="encrypted_memory")
        object_id = gateway.put(
            "personal_evidence",
            payload,
            sensitivity="restricted",
            privacy_mode="restricted",
        )
        assert encrypted.get(object_id, include_sealed=True) is not None
    finally:
        encrypted.close()


def test_encrypted_migration_backup_and_restore_rehearsal(tmp_path):
    path = tmp_path / "lifeos.db.enc"
    store = EncryptedLifeStore(path, PASSPHRASE, ROOT)
    try:
        MigrationManager(store, ROOT).migrate(create_backup=False)
        extended = MIGRATIONS + (
            Migration(
                4,
                "encrypted_backup_probe",
                metadata=(("encrypted_backup_probe", True),),
            ),
        )
        backup_dir = tmp_path / "backups"
        result = MigrationManager(store, ROOT, migrations=extended).migrate(
            target=4, backup_dir=backup_dir
        )
        backup = Path(result["backup"]["path"])
        assert backup.suffix == ".enc"
        assert backup.read_bytes().startswith(MAGIC)
        assert b"SQLite format 3" not in backup.read_bytes()
        rehearsal = MigrationManager(store, ROOT, migrations=extended).rehearse_restore(
            backup
        )
        assert rehearsal["status"] == "PASS"
        assert rehearsal["integrity"] == "ok"
    finally:
        store.close()


def test_encrypted_reader_is_read_only(tmp_path):
    store = EncryptedLifeStore(tmp_path / "lifeos.db.enc", PASSPHRASE, ROOT)
    try:
        reader = store.open_reader()
        try:
            with pytest.raises(EncryptedStoreError, match="read-only"):
                reader.set_meta("x", 1)
        finally:
            reader.close()
    finally:
        store.close()


def test_no_fault_boundary_exists_after_irreversible_replace(tmp_path):
    observed = []

    def injector(phase):
        observed.append(phase)
        if phase == "after_replace":
            raise AssertionError("post-commit failure hooks are forbidden")

    path = tmp_path / "commit-boundary.db.enc"
    with EncryptedLifeStore(path, PASSPHRASE, ROOT, fault_injector=injector) as store:
        object_id = store.put(
            "goal",
            {
                "title": "Durable commit boundary",
                "why": None,
                "success_criteria": [],
                "status": "active",
                "created_at": "2026-08-09T00:00:00+00:00",
            },
            sensitivity="private",
            privacy_mode="private",
            actor="user",
        )
        assert store.get(object_id) is not None
    assert "after_replace" not in observed
    with EncryptedLifeStore(path, PASSPHRASE, ROOT) as reopened:
        assert reopened.get(object_id) is not None
