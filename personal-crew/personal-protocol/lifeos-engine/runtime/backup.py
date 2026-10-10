"""Verified SQLite backup, rotation, restore, and rehearsal primitives."""
from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Any

from .store import utc_now


class BackupError(RuntimeError):
    pass


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check(path: str | Path) -> str:
    candidate = Path(path)
    if not candidate.is_file():
        return "missing"
    try:
        db = sqlite3.connect(f"file:{candidate}?mode=ro", uri=True)
        try:
            return str(db.execute("PRAGMA integrity_check").fetchone()[0])
        finally:
            db.close()
    except sqlite3.DatabaseError:
        return "corrupt"


class BackupManager:
    def __init__(self, store: Any):
        self.store = store

    def create(self, output: str | Path, *, overwrite: bool = False) -> dict[str, Any]:
        destination = Path(output).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and not overwrite:
            raise BackupError("backup target exists")
        if getattr(self.store, "encrypted_at_rest", False):
            creator = getattr(self.store, "create_snapshot_backup", None)
            if creator is None:
                raise BackupError("encrypted store does not provide authenticated snapshot backup")
            try:
                return creator(destination, overwrite=overwrite)
            except Exception as exc:
                if isinstance(exc, BackupError):
                    raise
                raise BackupError("encrypted backup creation failed") from exc
        temporary = destination.with_name(destination.name + ".tmp")
        temporary.unlink(missing_ok=True)
        target = sqlite3.connect(str(temporary))
        try:
            self.store.db.backup(target)
        finally:
            target.close()
        if check(temporary) != "ok":
            temporary.unlink(missing_ok=True)
            raise BackupError("backup integrity failed")
        os.replace(temporary, destination)
        try:
            os.chmod(destination, 0o600)
        except OSError:
            pass
        return {
            "path": str(destination),
            "sha256": sha256_file(destination),
            "size_bytes": destination.stat().st_size,
            "integrity": "ok",
            "created_at": utc_now(),
        }

    def create_rotating(
        self,
        directory: str | Path,
        *,
        prefix: str = "lifeos",
        keep: int = 5,
    ) -> dict[str, Any]:
        if keep < 1:
            raise BackupError("backup retention must be at least one")
        folder = Path(directory).resolve()
        folder.mkdir(parents=True, exist_ok=True)
        extension = ".enc" if getattr(self.store, "encrypted_at_rest", False) else ".db"
        name = f"{prefix}-{utc_now().replace(':', '').replace('+00:00', 'Z')}{extension}"
        report = self.create(folder / name)
        candidates = sorted(
            folder.glob(f"{prefix}-*{extension}"), key=lambda item: item.stat().st_mtime, reverse=True
        )
        removed = []
        for stale in candidates[keep:]:
            stale.unlink(missing_ok=True)
            removed.append(str(stale))
        report["removed"] = removed
        report["retained"] = min(len(candidates), keep)
        return report

    @staticmethod
    def restore(
        source: str | Path,
        target: str | Path,
        *,
        overwrite: bool = False,
        expected_sha256: str | None = None,
    ) -> dict[str, Any]:
        source_path = Path(source).resolve()
        target_path = Path(target).resolve()
        if check(source_path) != "ok":
            raise BackupError("source backup failed integrity")
        actual_source_sha = sha256_file(source_path)
        if expected_sha256 and actual_source_sha != expected_sha256:
            raise BackupError("source backup checksum mismatch")
        if target_path.exists() and not overwrite:
            raise BackupError("restore target exists")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = target_path.with_name(target_path.name + ".restore-tmp")
        temporary.unlink(missing_ok=True)
        shutil.copy2(source_path, temporary)
        if sha256_file(temporary) != actual_source_sha or check(temporary) != "ok":
            temporary.unlink(missing_ok=True)
            raise BackupError("restore verification failed")
        os.replace(temporary, target_path)
        try:
            os.chmod(target_path, 0o600)
        except OSError:
            pass
        return {
            "path": str(target_path),
            "sha256": sha256_file(target_path),
            "size_bytes": target_path.stat().st_size,
            "integrity": "ok",
            "restored_at": utc_now(),
        }

    def rehearse(self, directory: str | Path) -> dict[str, Any]:
        """Create, restore, open, and compare a backup without touching live state."""
        folder = Path(directory).resolve()
        folder.mkdir(parents=True, exist_ok=True)
        source_count = int(self.store.db.execute("SELECT COUNT(*) FROM objects").fetchone()[0])
        if getattr(self.store, "encrypted_at_rest", False):
            backup = self.create(folder / "rehearsal-source.enc", overwrite=True)
            restored_path = folder / "rehearsal-restored.enc"
            restored_path.unlink(missing_ok=True)
            shutil.copy2(backup["path"], restored_path)
            verifier = getattr(self.store, "verify_snapshot", None)
            if verifier is None:
                raise BackupError("encrypted restore rehearsal verifier is unavailable")
            try:
                verified = verifier(restored_path)
            except Exception as exc:
                restored_path.unlink(missing_ok=True)
                raise BackupError("encrypted restore rehearsal failed") from exc
            restored_count = int(verified.get("objects", -1))
            if verified.get("integrity") != "ok" or restored_count != source_count:
                raise BackupError("encrypted restore rehearsal state comparison failed")
            restore = {
                "path": str(restored_path),
                "sha256": sha256_file(restored_path),
                "size_bytes": restored_path.stat().st_size,
                "integrity": "authenticated",
                "encrypted_at_rest": True,
                "restored_at": utc_now(),
            }
            integrity = "ok"
        else:
            backup = self.create(folder / "rehearsal-source.db", overwrite=True)
            restored_path = folder / "rehearsal-restored.db"
            restore = self.restore(
                backup["path"], restored_path, overwrite=True,
                expected_sha256=backup["sha256"],
            )
            restored = sqlite3.connect(f"file:{restored_path}?mode=ro", uri=True)
            try:
                integrity = str(restored.execute("PRAGMA integrity_check").fetchone()[0])
                restored_count = int(restored.execute("SELECT COUNT(*) FROM objects").fetchone()[0])
            finally:
                restored.close()
            if integrity != "ok" or restored_count != source_count:
                raise BackupError("restore rehearsal state comparison failed")
        payload = {
            "status": "PASS", "backup": backup, "restore": restore,
            "source_objects": source_count, "restored_objects": restored_count,
            "at": utc_now(),
        }
        try:
            record = {
                "status": "passed", "backup_sha256": backup["sha256"],
                "restored_sha256": restore["sha256"], "integrity": integrity,
                "at": payload["at"],
            }
            payload["record_id"] = self.store.put(
                "restore_rehearsal", record, sensitivity="ordinary", actor="backup"
            )
        except Exception:
            payload["record_id"] = None
        return payload
