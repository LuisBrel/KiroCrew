import hashlib
import sqlite3
from pathlib import Path

import pytest

from runtime.backup import BackupError, BackupManager, check, sha256_file
from runtime.migrations import MIGRATIONS, Migration, MigrationError, MigrationManager
from runtime.store import LifeStore


def test_migration_status_matches_immutable_catalog(runtime):
    status = MigrationManager(runtime.store, runtime.root).status()
    assert status["current"] == status["latest"] == len(MIGRATIONS)
    assert status["pending"] == []
    assert [row["version"] for row in status["ledger"]] == list(range(1, len(MIGRATIONS) + 1))


def test_migration_checksums_are_unique_and_stable():
    checksums = [migration.checksum for migration in MIGRATIONS]
    assert len(checksums) == len(set(checksums))
    assert all(len(checksum) == 64 for checksum in checksums)


def test_migration_catalog_must_be_contiguous(runtime):
    bad = (Migration(1, "one"), Migration(3, "three"))
    with pytest.raises(MigrationError, match="contiguous"):
        MigrationManager(runtime.store, runtime.root, migrations=bad)


def test_migration_detects_unknown_ledger_entry(runtime):
    runtime.store.db.execute(
        "INSERT INTO migration_ledger(version,name,checksum,applied_at) VALUES(99,'unknown',?,?)",
        ("1" * 64, "2026-08-09T00:00:00+00:00"),
    )
    runtime.store.db.commit()
    with pytest.raises(MigrationError, match="unknown migration"):
        MigrationManager(runtime.store, runtime.root).migrate()


def test_migration_detects_modified_historical_checksum(runtime):
    runtime.store.db.execute(
        "UPDATE migration_ledger SET checksum=? WHERE version=1", ("0" * 64,)
    )
    runtime.store.db.commit()
    with pytest.raises(MigrationError, match="checksum mismatch"):
        MigrationManager(runtime.store, runtime.root).migrate()


def test_migration_fault_rolls_back_version_ledger_and_objects(tmp_path, root):
    store = LifeStore(tmp_path / "fault.db", root)
    try:
        MigrationManager(store, root).migrate(target=1, create_backup=False)
        before_objects = store.db.execute("SELECT COUNT(*) FROM objects").fetchone()[0]

        def fault(migration, phase):
            if migration.version == 2 and phase == "before_commit":
                raise RuntimeError("power loss")

        with pytest.raises(MigrationError, match="rolled back"):
            MigrationManager(store, root, fault_injector=fault).migrate(
                target=2, create_backup=False
            )
        assert MigrationManager(store, root).current_version() == 1
        assert store.db.execute("SELECT COUNT(*) FROM migration_ledger").fetchone()[0] == 1
        assert store.db.execute("SELECT COUNT(*) FROM objects").fetchone()[0] == before_objects
        assert store.integrity_check() == "ok"
    finally:
        store.close()


def test_pre_migration_backup_is_verified(tmp_path, root):
    store = LifeStore(tmp_path / "migrate.db", root)
    try:
        MigrationManager(store, root).migrate(target=1, create_backup=False)
        report = MigrationManager(store, root).migrate(target=3, backup_dir=tmp_path / "backups")
        assert report["backup"]["integrity"] == "ok"
        assert Path(report["backup"]["path"]).is_file()
    finally:
        store.close()


def test_restore_rehearsal_matches_object_count(runtime, tmp_path):
    runtime.services.create_goal("survive restore")
    report = BackupManager(runtime.store).rehearse(tmp_path / "rehearsal")
    assert report["status"] == "PASS"
    assert report["source_objects"] == report["restored_objects"]
    assert report["restore"]["integrity"] == "ok"


def test_backup_checksum_mismatch_is_rejected(runtime, tmp_path):
    backup = BackupManager(runtime.store).create(tmp_path / "state.db")
    with pytest.raises(BackupError, match="checksum mismatch"):
        BackupManager.restore(
            backup["path"], tmp_path / "restore.db", expected_sha256="0" * 64
        )


def test_corrupt_database_and_backup_are_detected(tmp_path):
    corrupt = tmp_path / "corrupt.db"
    corrupt.write_bytes(b"not a sqlite database")
    assert check(corrupt) == "corrupt"
    with pytest.raises(BackupError, match="integrity"):
        BackupManager.restore(corrupt, tmp_path / "out.db")


def test_backup_restore_is_byte_identical(runtime, tmp_path):
    runtime.services.create_goal("portable")
    backup = BackupManager(runtime.store).create(tmp_path / "source.db")
    restored = BackupManager.restore(
        backup["path"], tmp_path / "restored.db", expected_sha256=backup["sha256"]
    )
    assert restored["sha256"] == backup["sha256"]
    assert sha256_file(restored["path"]) == backup["sha256"]
    assert check(restored["path"]) == "ok"
