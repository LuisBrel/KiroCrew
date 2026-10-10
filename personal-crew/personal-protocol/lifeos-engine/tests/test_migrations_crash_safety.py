from __future__ import annotations

from pathlib import Path

import pytest

from runtime.backup import check as check_backup
from runtime.migrations import MigrationError, MigrationManager
from runtime.store import LifeStore


ROOT = Path(__file__).resolve().parents[1]


def test_fresh_database_migrates_with_checksums_and_canonical_records(tmp_path: Path) -> None:
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    try:
        result = MigrationManager(store, ROOT).migrate()
        assert result["from_version"] == 0
        assert result["to_version"] == 3
        assert result["backup"] is None
        assert result["integrity"] == "ok"
        assert len(result["applied"]) == 3
        assert len(result["record_ids"]) == 3
        status = MigrationManager(store, ROOT).status()
        assert status["current"] == status["latest"] == 3
        assert status["pending"] == []
        assert [row["version"] for row in status["ledger"]] == [1, 2, 3]
        records = store.query(["migration_record"], max_sensitivity="ordinary", limit=20)
        assert sorted(row["payload"]["version"] for row in records) == [1, 2, 3]
        assert all(len(row["payload"]["checksum"]) == 64 for row in records)
    finally:
        store.close()


def test_existing_database_receives_verified_pre_migration_backup(tmp_path: Path) -> None:
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    try:
        MigrationManager(store, ROOT).migrate(target=1)
        store.put(
            "goal",
            {
                "title": "State that must survive migration",
                "why": None,
                "success_criteria": [],
                "status": "active",
                "created_at": "2026-08-09T12:00:00+00:00",
            },
            sensitivity="private",
            privacy_mode="private",
            actor="user",
        )
        result = MigrationManager(store, ROOT).migrate(
            backup_dir=tmp_path / "migration-backups"
        )
        assert result["from_version"] == 1
        assert result["to_version"] == 3
        assert result["backup"] is not None
        backup = Path(result["backup"]["path"])
        assert backup.is_file()
        assert check_backup(backup) == "ok"
        assert len(result["backup"]["sha256"]) == 64
    finally:
        store.close()


def test_fault_before_commit_rolls_back_version_ledger_and_record(tmp_path: Path) -> None:
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    try:
        MigrationManager(store, ROOT).migrate(target=1)

        def fail(migration, phase):
            if migration.version == 2 and phase == "before_commit":
                raise RuntimeError("simulated power loss")

        manager = MigrationManager(store, ROOT, fault_injector=fail)
        with pytest.raises(MigrationError, match="rolled back"):
            manager.migrate(create_backup=False)

        assert manager.current_version() == 1
        ledger = store.db.execute(
            "SELECT version FROM migration_ledger ORDER BY version"
        ).fetchall()
        assert [row["version"] for row in ledger] == [1]
        records = store.query(["migration_record"], max_sensitivity="ordinary", limit=20)
        assert [row["payload"]["version"] for row in records] == [1]
        assert store.integrity_check() == "ok"

        retry = MigrationManager(store, ROOT).migrate(create_backup=False)
        assert retry["to_version"] == 3
    finally:
        store.close()


def test_edited_historical_migration_checksum_fails_closed(tmp_path: Path) -> None:
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    try:
        MigrationManager(store, ROOT).migrate(target=1)
        store.db.execute(
            "UPDATE migration_ledger SET checksum=? WHERE version=1", ("0" * 64,)
        )
        store.db.commit()
        with pytest.raises(MigrationError, match="checksum mismatch"):
            MigrationManager(store, ROOT).migrate()
        assert MigrationManager(store, ROOT).current_version() == 1
    finally:
        store.close()


def test_noop_migration_is_idempotent_and_does_not_create_backup(tmp_path: Path) -> None:
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    try:
        MigrationManager(store, ROOT).migrate()
        before = store.db.execute("SELECT COUNT(*) FROM objects").fetchone()[0]
        result = MigrationManager(store, ROOT).migrate(
            backup_dir=tmp_path / "should-not-exist"
        )
        after = store.db.execute("SELECT COUNT(*) FROM objects").fetchone()[0]
        assert result["applied"] == []
        assert result["backup"] is None
        assert before == after
        assert not (tmp_path / "should-not-exist").exists()
    finally:
        store.close()
