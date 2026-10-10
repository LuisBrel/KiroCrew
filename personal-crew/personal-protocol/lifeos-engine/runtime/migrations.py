"""Crash-safe, checksummed storage migrations for the local LifeOS database."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from .backup import BackupManager
from .paths import default_data_dir, default_root
from .store import utc_now


class MigrationError(RuntimeError):
    pass


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    statements: tuple[str, ...] = ()
    metadata: tuple[tuple[str, object], ...] = ()

    @property
    def checksum(self) -> str:
        material = json.dumps(
            {
                "version": self.version,
                "name": self.name,
                "statements": list(self.statements),
                "metadata": list(self.metadata),
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(material).hexdigest()


MIGRATIONS: tuple[Migration, ...] = (
    Migration(
        1,
        "initial_schema",
        metadata=(("schema_initialized", True),),
    ),
    Migration(
        2,
        "restoration_guard",
        metadata=(("restore_requires_integrity_check", True),),
    ),
    Migration(
        3,
        "checksummed_migration_ledger",
        statements=(
            """CREATE TABLE IF NOT EXISTS migration_ledger(
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                checksum TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )""",
        ),
        metadata=(("migration_ledger_version", 1),),
    ),
)


class MigrationManager:
    """Apply ordered migrations with integrity, backup, and rollback controls.

    Each migration is one SQLite transaction. A fault before commit leaves the
    storage version and canonical migration record unchanged. Existing ledger
    checksums are verified before any new work so an edited historical
    migration cannot silently run against an established database.
    """

    def __init__(
        self,
        store,
        root: str | Path | None = None,
        *,
        migrations: Iterable[Migration] = MIGRATIONS,
        fault_injector: Callable[[Migration, str], None] | None = None,
    ) -> None:
        self.store = store
        self.root = Path(root or default_root())
        self.migrations = tuple(sorted(migrations, key=lambda row: row.version))
        if not self.migrations or [m.version for m in self.migrations] != list(
            range(1, len(self.migrations) + 1)
        ):
            raise MigrationError("migrations must be contiguous and start at version 1")
        self.latest_version = self.migrations[-1].version
        self.fault_injector = fault_injector

    def current_version(self) -> int:
        return int(self.store.get_meta("storage_version", 0))

    def _fault(self, migration: Migration, phase: str) -> None:
        if self.fault_injector:
            self.fault_injector(migration, phase)

    def _verify_existing_ledger(self) -> None:
        known = {m.version: m for m in self.migrations}
        rows = self.store.db.execute(
            "SELECT version,name,checksum FROM migration_ledger ORDER BY version"
        ).fetchall()
        versions: list[int] = []
        for row in rows:
            version = int(row["version"])
            versions.append(version)
            migration = known.get(version)
            if migration is None:
                raise MigrationError(f"database contains unknown migration version {version}")
            if row["name"] != migration.name or row["checksum"] != migration.checksum:
                raise MigrationError(
                    f"migration checksum mismatch at version {version}; "
                    "historical migrations are immutable"
                )
        current = self.current_version()
        if current < 0 or current > self.latest_version:
            raise MigrationError("database storage version is ahead of this runtime")
        expected = list(range(1, current + 1))
        if versions != expected:
            raise MigrationError(
                "migration ledger is missing or non-contiguous for the declared storage version"
            )

    def _record_migration_in_transaction(self, migration: Migration, applied_at: str) -> str:
        payload = {
            "version": migration.version,
            "name": migration.name,
            "status": "applied",
            "applied_at": applied_at,
            "checksum": migration.checksum,
        }
        self.store.registry.validate("migration_record", payload)
        oid = str(uuid.uuid4())
        data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.store.db.execute(
            """INSERT INTO objects(
                id,object_type,sensitivity,privacy_mode,status,version,payload,created_at,updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?)""",
            (
                oid,
                "migration_record",
                "ordinary",
                "normal",
                "active",
                1,
                data,
                applied_at,
                applied_at,
            ),
        )
        self.store.db.execute(
            "INSERT INTO versions(object_id,version,payload,recorded_at) VALUES(?,?,?,?)",
            (oid, 1, data, applied_at),
        )
        self.store._reindex(oid, "migration_record", payload, "normal")
        self.store.audit(
            "migration",
            "apply_migration",
            oid,
            {
                "version": migration.version,
                "name": migration.name,
                "checksum": migration.checksum,
            },
        )
        return oid

    def _apply_one(self, migration: Migration) -> str:
        db = self.store.db
        applied_at = utc_now()
        try:
            if db.in_transaction:
                self.store.commit()
            self.store.begin()
            self._fault(migration, "after_begin")
            for statement in migration.statements:
                db.execute(statement)
            for key, value in migration.metadata:
                db.execute(
                    """INSERT OR REPLACE INTO system_meta(key,value,updated_at)
                    VALUES(?,?,?)""",
                    (key, json.dumps(value, ensure_ascii=False), applied_at),
                )
            self._fault(migration, "before_version_update")
            db.execute(
                """INSERT OR REPLACE INTO system_meta(key,value,updated_at)
                VALUES('storage_version',?,?)""",
                (json.dumps(migration.version), applied_at),
            )
            db.execute(
                """INSERT INTO migration_ledger(version,name,checksum,applied_at)
                VALUES(?,?,?,?)""",
                (migration.version, migration.name, migration.checksum, applied_at),
            )
            record_id = self._record_migration_in_transaction(migration, applied_at)
            self._fault(migration, "before_commit")
            self.store.commit()
            return record_id
        except Exception as exc:
            self.store.rollback()
            if isinstance(exc, MigrationError):
                raise
            raise MigrationError(
                f"migration {migration.version} ({migration.name}) failed and was rolled back"
            ) from exc

    def _default_backup_dir(self) -> Path:
        return default_data_dir(self.root) / "backups" / "migrations"

    def migrate(
        self,
        target: int | None = None,
        *,
        backup_dir: str | Path | None = None,
        create_backup: bool = True,
    ) -> dict:
        target = self.latest_version if target is None else int(target)
        start = self.current_version()
        if target < start:
            raise MigrationError("downgrade is not supported")
        if target > self.latest_version:
            raise MigrationError("unknown target migration")
        if self.store.integrity_check() != "ok":
            raise MigrationError("database integrity check failed before migration")
        self._verify_existing_ledger()
        pending = [m for m in self.migrations if start < m.version <= target]
        if not pending:
            return {
                "from_version": start,
                "to_version": start,
                "applied": [],
                "record_ids": [],
                "backup": None,
                "integrity": "ok",
                "at": utc_now(),
            }

        # New empty databases do not need a pre-migration backup. Existing
        # state receives a verified backup unless the caller explicitly opts
        # out. The backup is outside the migration transaction by design.
        object_count = int(
            self.store.db.execute("SELECT COUNT(*) FROM objects").fetchone()[0]
        )
        backup = None
        if create_backup and (start > 0 or object_count > 0):
            destination = Path(backup_dir or self._default_backup_dir())
            backup = BackupManager(self.store).create_rotating(
                destination, prefix=f"lifeos-pre-migration-v{start}", keep=5
            )

        applied: list[str] = []
        record_ids: list[str] = []
        for migration in pending:
            record_ids.append(self._apply_one(migration))
            applied.append(f"{migration.version:04d}_{migration.name}")

        integrity = self.store.integrity_check()
        if integrity != "ok":
            raise MigrationError("database integrity check failed after migration")
        self._verify_existing_ledger()
        return {
            "from_version": start,
            "to_version": self.current_version(),
            "applied": applied,
            "record_ids": record_ids,
            "backup": backup,
            "integrity": integrity,
            "at": utc_now(),
        }

    def rehearse_restore(self, backup_path: str | Path) -> dict:
        """Verify a pre-migration backup without replacing the live database."""
        source = Path(backup_path).resolve()
        if not source.is_file():
            raise MigrationError("migration backup is missing")
        verifier = getattr(self.store, "verify_snapshot", None)
        if getattr(self.store, "encrypted_at_rest", False):
            if verifier is None:
                raise MigrationError("encrypted migration backup verifier is unavailable")
            try:
                result = verifier(source)
            except Exception as exc:
                raise MigrationError("encrypted migration restore rehearsal failed") from exc
            return {
                "status": "PASS", "path": str(source),
                "sha256": result["sha256"], "integrity": result["integrity"],
                "encrypted_at_rest": True,
                "objects": result.get("objects"), "at": utc_now(),
            }
        with tempfile.TemporaryDirectory(prefix="lifeos-migration-rehearsal-") as directory:
            target = Path(directory) / "restored.db"
            try:
                restored = BackupManager.restore(source, target)
            except Exception as exc:
                raise MigrationError("migration restore rehearsal failed") from exc
            return {
                "status": "PASS", "path": str(source),
                "sha256": restored["sha256"], "integrity": restored["integrity"],
                "encrypted_at_rest": False, "at": utc_now(),
            }

    def status(self) -> dict:
        self._verify_existing_ledger()
        current = self.current_version()
        rows = self.store.db.execute(
            "SELECT version,name,checksum,applied_at FROM migration_ledger ORDER BY version"
        ).fetchall()
        return {
            "current": current,
            "latest": self.latest_version,
            "pending": list(range(current + 1, self.latest_version + 1)),
            "ledger": [dict(row) for row in rows],
        }
