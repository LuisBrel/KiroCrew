from __future__ import annotations

from pathlib import Path

import pytest

from runtime.backup import BackupManager
from runtime.migrations import MigrationError, MigrationManager


def test_unknown_migration_ledger_row_is_rejected(runtime) -> None:
    runtime.store.db.execute(
        "INSERT INTO migration_ledger(version,name,checksum,applied_at) VALUES(?,?,?,?)",
        (99, "unknown", "1" * 64, "2026-08-09T00:00:00+00:00"),
    )
    runtime.store.db.commit()
    with pytest.raises(MigrationError, match="unknown migration"):
        MigrationManager(runtime.store, runtime.root).migrate()


def test_corrupted_historical_migration_checksum_is_rejected(runtime) -> None:
    runtime.store.db.execute(
        "UPDATE migration_ledger SET checksum=? WHERE version=1", ("0" * 64,)
    )
    runtime.store.db.commit()
    with pytest.raises(MigrationError, match="checksum mismatch"):
        MigrationManager(runtime.store, runtime.root).migrate()


def test_restore_rehearsal_compares_canonical_object_count(runtime, tmp_path: Path) -> None:
    runtime.services.create_goal("Survive rehearsal")
    report = BackupManager(runtime.store).rehearse(tmp_path / "rehearsal")
    assert report["status"] == "PASS"
    assert report["restore"]["integrity"] == "ok"
    assert report["source_objects"] == report["restored_objects"]
