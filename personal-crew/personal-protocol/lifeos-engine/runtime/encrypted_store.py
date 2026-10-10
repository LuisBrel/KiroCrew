"""Authenticated encrypted-at-rest canonical store for LifeOS.

The encrypted store keeps the live SQLite database in process memory and writes
only authenticated ciphertext snapshots to disk.  It is intentionally a
single-process backend for a local personal instance.  No plaintext SQLite,
WAL, or shared-memory file is created in the runtime-state directory.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import sqlite3
import struct
from pathlib import Path
from typing import Any, Callable

from .encryption import (
    DEFAULT_SCRYPT_N,
    DEFAULT_SCRYPT_P,
    DEFAULT_SCRYPT_R,
    _crypto,
    _derive_key,
    _secret_bytes,
)
from .paths import default_root
from .schema_registry import SchemaRegistry
from .store import DDL, LifeStore, utc_now

MAGIC = b"LIFEOS-DB-ENC-1\x00"
TAG_SIZE = 16
MAX_HEADER_BYTES = 64 * 1024
MAX_DATABASE_BYTES = 2 * 1024 * 1024 * 1024


class EncryptedStoreError(RuntimeError):
    """The encrypted canonical-store operation failed closed."""


class EncryptedStoreLocked(EncryptedStoreError):
    """Another process owns the encrypted-store lock."""


def _header_bytes(header: dict[str, Any]) -> bytes:
    return json.dumps(
        header, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _sha256_bytes(value: bytes | bytearray | memoryview) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _chmod_private(path: Path) -> None:
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _fsync_directory(directory: Path) -> None:
    if os.name != "posix":
        return
    flags = getattr(os, "O_DIRECTORY", 0) | os.O_RDONLY
    try:
        fd = os.open(str(directory), flags)
    except OSError:
        return
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _zero(buffer: bytearray | None) -> None:
    if buffer is None:
        return
    for index in range(len(buffer)):
        buffer[index] = 0


class _ExclusiveFileLock:
    """Small cross-platform non-blocking lock for one local LifeOS process."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.handle = None

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = self.path.open("a+b")
        _chmod_private(self.path)
        try:
            if os.name == "posix":
                import fcntl

                fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            elif os.name == "nt":  # pragma: no cover - Windows-specific
                import msvcrt

                self.handle.seek(0)
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:  # fail closed on an unknown locking platform
                raise EncryptedStoreLocked("encrypted store locking is unsupported")
        except (BlockingIOError, OSError) as exc:
            self.handle.close()
            self.handle = None
            raise EncryptedStoreLocked("encrypted canonical store is already open") from exc
        self.handle.seek(0)
        self.handle.truncate()
        self.handle.write(str(os.getpid()).encode("ascii", "strict"))
        self.handle.flush()

    def release(self) -> None:
        if self.handle is None:
            return
        try:
            if os.name == "posix":
                import fcntl

                fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            elif os.name == "nt":  # pragma: no cover - Windows-specific
                import msvcrt

                self.handle.seek(0)
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
        finally:
            self.handle.close()
            self.handle = None




class EncryptedReadOnlySnapshot(LifeStore):
    """Non-persistent in-memory reader created from one encrypted snapshot."""

    encrypted_at_rest = True
    at_rest_encryption_verified = True
    storage_backend = "encrypted_memory_reader"

    def __init__(self, source_path: Path, root: Path, registry, plaintext: bytearray):
        self.path = source_path
        self.root = root
        self.registry = registry
        self.db = sqlite3.connect(":memory:", timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.deserialize(plaintext)
        finally:
            _zero(plaintext)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA query_only=ON")
        self.fts_enabled = bool(
            self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='search_index'"
            ).fetchone()
        )

    def _readonly(self, *_args, **_kwargs):
        raise EncryptedStoreError("encrypted snapshot reader is read-only")

    begin = commit = rollback = put = put_graph = link = delete_with_lineage = _readonly
    invalidate_with_lineage = set_meta = import_jsonl = _readonly

    def close(self) -> None:
        self.db.close()

class EncryptedLifeStore(LifeStore):
    """LifeStore-compatible in-memory SQLite database with encrypted snapshots.

    Durability semantics: a public write method does not return until the
    committed in-memory database has been serialized, authenticated, fsynced,
    and atomically installed as the encrypted canonical snapshot.  If snapshot
    persistence fails, the last durable snapshot is reloaded and the operation
    raises instead of reporting success.
    """

    encrypted_at_rest = True
    at_rest_encryption_verified = True
    storage_backend = "encrypted_memory"

    def __init__(
        self,
        path: str | Path,
        passphrase: str | bytes,
        root: str | Path | None = None,
        registry: SchemaRegistry | None = None,
        *,
        fault_injector: Callable[[str], None] | None = None,
        max_database_bytes: int = MAX_DATABASE_BYTES,
    ) -> None:
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.path.parent, 0o700)
        except OSError:
            pass
        self.root = Path(root or default_root()).resolve()
        self.registry = registry or SchemaRegistry.cached(self.root / "schemas")
        self._fault_injector = fault_injector
        self._max_database_bytes = int(max_database_bytes)
        if self._max_database_bytes < 1024 * 1024:
            raise EncryptedStoreError("encrypted database size limit is too small")
        self._closed = False
        self._generation = 0
        self._created_at = utc_now()
        self._salt = b""
        self._key: bytearray | None = None
        self._lock = _ExclusiveFileLock(self.path.with_name(self.path.name + ".lock"))
        self._lock.acquire()
        self.db = sqlite3.connect(
            ":memory:", timeout=30, isolation_level=None, check_same_thread=False
        )
        self.db.row_factory = sqlite3.Row
        try:
            if self.path.exists():
                header, plaintext, key = self._decrypt_snapshot(self.path, passphrase)
                self._salt = base64.b64decode(header["salt_b64"], validate=True)
                self._key = key
                self._generation = int(header["generation"])
                self._created_at = str(header["created_at"])
                try:
                    self.db.deserialize(plaintext)
                finally:
                    _zero(plaintext)
            else:
                self._salt = os.urandom(16)
                self._key = bytearray(
                    _derive_key(
                        passphrase,
                        self._salt,
                        n=DEFAULT_SCRYPT_N,
                        r=DEFAULT_SCRYPT_R,
                        p=DEFAULT_SCRYPT_P,
                    )
                )
            self._configure_connection(new=not self.path.exists())
            if self.integrity_check() != "ok" or self.foreign_key_check():
                raise EncryptedStoreError("encrypted canonical database failed integrity")
            if not self.path.exists():
                self._persist_snapshot()
        except Exception:
            try:
                self.db.close()
            finally:
                _zero(self._key)
                self._key = None
                self._lock.release()
            raise
        finally:
            # Do not retain the caller's passphrase.  The derived key alone is
            # kept in process memory until close and is overwritten best effort.
            if isinstance(passphrase, bytearray):
                _zero(passphrase)

    def _fault(self, phase: str) -> None:
        if self._fault_injector:
            self._fault_injector(phase)

    def _configure_connection(self, *, new: bool) -> None:
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=30000")
        self.db.execute("PRAGMA journal_mode=MEMORY")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA temp_store=MEMORY")
        self.db.execute("PRAGMA secure_delete=ON")
        if new:
            self.db.executescript(DDL)
        else:
            # Additive DDL keeps compatible older snapshots openable before the
            # formal migration layer evaluates storage_version.
            self.db.executescript(DDL)
        self.fts_enabled = True
        try:
            self.db.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING "
                "fts5(object_id UNINDEXED,object_type,text,tokenize='unicode61')"
            )
        except sqlite3.OperationalError:
            self.fts_enabled = False
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS search_index("
                "object_id TEXT PRIMARY KEY,object_type TEXT,text TEXT)"
            )

    @staticmethod
    def _parse_envelope(raw: bytes) -> tuple[dict[str, Any], bytes, bytes]:
        if not raw.startswith(MAGIC):
            raise EncryptedStoreError("not a supported encrypted LifeOS database")
        offset = len(MAGIC)
        if len(raw) < offset + 4 + TAG_SIZE:
            raise EncryptedStoreError("truncated encrypted database")
        header_length = struct.unpack(">I", raw[offset : offset + 4])[0]
        if not 1 <= header_length <= MAX_HEADER_BYTES:
            raise EncryptedStoreError("invalid encrypted database header length")
        offset += 4
        header_raw = raw[offset : offset + header_length]
        if len(header_raw) != header_length:
            raise EncryptedStoreError("truncated encrypted database metadata")
        offset += header_length
        ciphertext = raw[offset:-TAG_SIZE]
        tag = raw[-TAG_SIZE:]
        try:
            header = json.loads(header_raw.decode("utf-8"))
        except Exception as exc:
            raise EncryptedStoreError("invalid encrypted database metadata") from exc
        allowed = {
            "version",
            "artifact_kind",
            "algorithm",
            "kdf",
            "salt_b64",
            "nonce_b64",
            "generation",
            "plaintext_sha256",
            "plaintext_size_bytes",
            "created_at",
            "updated_at",
        }
        if not isinstance(header, dict) or set(header) != allowed:
            raise EncryptedStoreError("encrypted database metadata contract mismatch")
        if (
            header["version"] != 1
            or header["artifact_kind"] != "canonical_database"
            or header["algorithm"] != "AES-256-GCM"
        ):
            raise EncryptedStoreError("unsupported encrypted database format")
        kdf = header["kdf"]
        expected_kdf = {
            "name": "scrypt",
            "n": DEFAULT_SCRYPT_N,
            "r": DEFAULT_SCRYPT_R,
            "p": DEFAULT_SCRYPT_P,
            "length": 32,
        }
        if kdf != expected_kdf:
            raise EncryptedStoreError("unsupported encrypted database KDF parameters")
        try:
            size = int(header["plaintext_size_bytes"])
            generation = int(header["generation"])
        except Exception as exc:
            raise EncryptedStoreError("invalid encrypted database counters") from exc
        if not 0 <= size <= MAX_DATABASE_BYTES or generation < 1:
            raise EncryptedStoreError("encrypted database size or generation is invalid")
        return header, header_raw, ciphertext + tag

    @classmethod
    def _decrypt_snapshot(
        cls, path: Path, passphrase: str | bytes
    ) -> tuple[dict[str, Any], bytearray, bytearray]:
        InvalidTag, _hashes, Cipher, algorithms, modes, _Scrypt = _crypto()
        if path.stat().st_size > MAX_DATABASE_BYTES + MAX_HEADER_BYTES + 1024:
            raise EncryptedStoreError("encrypted database exceeds configured size limit")
        raw = path.read_bytes()
        header, header_raw, payload = cls._parse_envelope(raw)
        try:
            salt = base64.b64decode(header["salt_b64"], validate=True)
            nonce = base64.b64decode(header["nonce_b64"], validate=True)
        except Exception as exc:
            raise EncryptedStoreError("invalid encrypted database encoding") from exc
        if len(salt) != 16 or len(nonce) != 12 or len(payload) < TAG_SIZE:
            raise EncryptedStoreError("invalid encrypted database salt, nonce, or tag")
        key = bytearray(
            _derive_key(
                passphrase,
                salt,
                n=DEFAULT_SCRYPT_N,
                r=DEFAULT_SCRYPT_R,
                p=DEFAULT_SCRYPT_P,
            )
        )
        ciphertext, tag = payload[:-TAG_SIZE], payload[-TAG_SIZE:]
        decryptor = Cipher(
            algorithms.AES(bytes(key)), modes.GCM(nonce, tag)
        ).decryptor()
        decryptor.authenticate_additional_data(header_raw)
        try:
            plaintext = bytearray(decryptor.update(ciphertext) + decryptor.finalize())
        except InvalidTag as exc:
            _zero(key)
            raise EncryptedStoreError(
                "wrong passphrase or tampered encrypted canonical database"
            ) from exc
        if len(plaintext) != int(header["plaintext_size_bytes"]):
            _zero(plaintext)
            _zero(key)
            raise EncryptedStoreError("encrypted database plaintext size mismatch")
        if _sha256_bytes(plaintext) != header["plaintext_sha256"]:
            _zero(plaintext)
            _zero(key)
            raise EncryptedStoreError("encrypted database plaintext checksum mismatch")
        return header, plaintext, key

    def _encrypt_serialized(self, plaintext: bytearray, generation: int) -> bytes:
        _InvalidTag, _hashes, Cipher, algorithms, modes, _Scrypt = _crypto()
        if self._key is None:
            raise EncryptedStoreError("encrypted store key is unavailable")
        if len(plaintext) > self._max_database_bytes:
            raise EncryptedStoreError("canonical database exceeds encrypted-store limit")
        nonce = os.urandom(12)
        now = utc_now()
        header = {
            "version": 1,
            "artifact_kind": "canonical_database",
            "algorithm": "AES-256-GCM",
            "kdf": {
                "name": "scrypt",
                "n": DEFAULT_SCRYPT_N,
                "r": DEFAULT_SCRYPT_R,
                "p": DEFAULT_SCRYPT_P,
                "length": 32,
            },
            "salt_b64": base64.b64encode(self._salt).decode("ascii"),
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
            "generation": generation,
            "plaintext_sha256": _sha256_bytes(plaintext),
            "plaintext_size_bytes": len(plaintext),
            "created_at": self._created_at,
            "updated_at": now,
        }
        metadata = _header_bytes(header)
        encryptor = Cipher(
            algorithms.AES(bytes(self._key)), modes.GCM(nonce)
        ).encryptor()
        encryptor.authenticate_additional_data(metadata)
        ciphertext = encryptor.update(bytes(plaintext)) + encryptor.finalize()
        return MAGIC + struct.pack(">I", len(metadata)) + metadata + ciphertext + encryptor.tag

    def _persist_snapshot(self) -> None:
        if self._closed:
            raise EncryptedStoreError("encrypted store is closed")
        self._fault("before_serialize")
        serialized = bytearray(self.db.serialize())
        try:
            generation = self._generation + 1
            envelope = self._encrypt_serialized(serialized, generation)
            self._fault("before_write")
            temporary = self.path.with_name(self.path.name + ".tmp")
            temporary.unlink(missing_ok=True)
            try:
                with temporary.open("wb") as handle:
                    handle.write(envelope)
                    handle.flush()
                    os.fsync(handle.fileno())
                _chmod_private(temporary)
                self._fault("before_replace")
                os.replace(temporary, self.path)
                _chmod_private(self.path)
                _fsync_directory(self.path.parent)
                # Atomic replacement is the commit point. No fallible hook may
                # run after this point, otherwise a caller could receive an
                # error even though the new durable state is already installed.
                self._generation = generation
            except Exception:
                temporary.unlink(missing_ok=True)
                raise
        finally:
            _zero(serialized)

    def _reload_durable_snapshot(self) -> None:
        if not self.path.is_file() or self._key is None:
            return
        # Reuse the derived key without retaining/reconstructing the passphrase.
        raw = self.path.read_bytes()
        header, header_raw, payload = self._parse_envelope(raw)
        _InvalidTag, _hashes, Cipher, algorithms, modes, _Scrypt = _crypto()
        nonce = base64.b64decode(header["nonce_b64"], validate=True)
        ciphertext, tag = payload[:-TAG_SIZE], payload[-TAG_SIZE:]
        decryptor = Cipher(
            algorithms.AES(bytes(self._key)), modes.GCM(nonce, tag)
        ).decryptor()
        decryptor.authenticate_additional_data(header_raw)
        try:
            plain = bytearray(decryptor.update(ciphertext) + decryptor.finalize())
        except Exception as exc:
            raise EncryptedStoreError("could not reload last durable snapshot") from exc
        try:
            self.db.deserialize(plain)
            self._generation = int(header["generation"])
            self._created_at = str(header["created_at"])
            self._configure_connection(new=False)
        finally:
            _zero(plain)

    def commit(self) -> None:
        self.db.execute("COMMIT")
        try:
            self._persist_snapshot()
        except Exception as exc:
            try:
                self._reload_durable_snapshot()
            except Exception as reload_exc:
                raise EncryptedStoreError(
                    "encrypted snapshot persistence failed and durable state could not be reloaded"
                ) from reload_exc
            raise EncryptedStoreError(
                "encrypted snapshot persistence failed; write was not acknowledged"
            ) from exc

    def rollback(self) -> None:
        if self.db.in_transaction:
            self.db.execute("ROLLBACK")

    def set_meta(self, key: str, value: Any) -> None:
        own_transaction = not self.db.in_transaction
        if own_transaction:
            self.begin()
        try:
            super().set_meta(key, value)
            if own_transaction:
                self.commit()
        except Exception:
            if own_transaction:
                self.rollback()
            raise

    def checkpoint(self) -> dict[str, Any]:
        if self.db.in_transaction:
            raise EncryptedStoreError("cannot checkpoint during an active transaction")
        self._persist_snapshot()
        return self.storage_status()

    def storage_status(self) -> dict[str, Any]:
        return {
            "backend": self.storage_backend,
            "encrypted_at_rest": True,
            "path": str(self.path),
            "generation": self._generation,
            "integrity": self.integrity_check(),
            "plaintext_files": [],
            "single_process": True,
        }

    def create_snapshot_backup(
        self, output: str | Path, *, overwrite: bool = False
    ) -> dict[str, Any]:
        destination = Path(output).expanduser().resolve()
        if destination.exists() and not overwrite:
            raise EncryptedStoreError("encrypted snapshot backup target exists")
        destination.parent.mkdir(parents=True, exist_ok=True)
        self.checkpoint()
        temporary = destination.with_name(destination.name + ".tmp")
        temporary.unlink(missing_ok=True)
        try:
            shutil.copyfile(self.path, temporary)
            with temporary.open("rb") as handle:
                os.fsync(handle.fileno())
            _chmod_private(temporary)
            self.verify_snapshot(temporary)
            os.replace(temporary, destination)
            _chmod_private(destination)
            _fsync_directory(destination.parent)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        return {
            "path": str(destination),
            "sha256": _sha256_file(destination),
            "size_bytes": destination.stat().st_size,
            "integrity": "authenticated",
            "encrypted_at_rest": True,
            "created_at": utc_now(),
        }

    def verify_snapshot(self, path: str | Path) -> dict[str, Any]:
        candidate = Path(path).resolve()
        raw = candidate.read_bytes()
        header, header_raw, payload = self._parse_envelope(raw)
        if base64.b64decode(header["salt_b64"], validate=True) != self._salt:
            raise EncryptedStoreError("encrypted snapshot belongs to another key lineage")
        _InvalidTag, _hashes, Cipher, algorithms, modes, _Scrypt = _crypto()
        nonce = base64.b64decode(header["nonce_b64"], validate=True)
        ciphertext, tag = payload[:-TAG_SIZE], payload[-TAG_SIZE:]
        decryptor = Cipher(
            algorithms.AES(bytes(self._key or b"")), modes.GCM(nonce, tag)
        ).decryptor()
        decryptor.authenticate_additional_data(header_raw)
        plain = bytearray(decryptor.update(ciphertext) + decryptor.finalize())
        probe = sqlite3.connect(":memory:")
        probe.row_factory = sqlite3.Row
        try:
            probe.deserialize(plain)
            integrity = str(probe.execute("PRAGMA integrity_check").fetchone()[0])
            foreign_keys = probe.execute("PRAGMA foreign_key_check").fetchall()
            objects = int(probe.execute("SELECT COUNT(*) FROM objects").fetchone()[0])
        finally:
            probe.close()
            _zero(plain)
        if integrity != "ok" or foreign_keys:
            raise EncryptedStoreError("encrypted snapshot contains an invalid SQLite database")
        return {
            "status": "PASS",
            "path": str(candidate),
            "sha256": _sha256_file(candidate),
            "generation": int(header["generation"]),
            "integrity": integrity,
            "objects": objects,
            "encrypted_at_rest": True,
        }

    def open_reader(self) -> EncryptedReadOnlySnapshot:
        """Open a non-persistent authenticated reader without a second lock."""
        raw = self.path.read_bytes()
        header, header_raw, payload = self._parse_envelope(raw)
        if base64.b64decode(header["salt_b64"], validate=True) != self._salt:
            raise EncryptedStoreError("encrypted reader key lineage mismatch")
        _InvalidTag, _hashes, Cipher, algorithms, modes, _Scrypt = _crypto()
        nonce = base64.b64decode(header["nonce_b64"], validate=True)
        ciphertext, tag = payload[:-TAG_SIZE], payload[-TAG_SIZE:]
        decryptor = Cipher(
            algorithms.AES(bytes(self._key or b"")), modes.GCM(nonce, tag)
        ).decryptor()
        decryptor.authenticate_additional_data(header_raw)
        try:
            plaintext = bytearray(
                decryptor.update(ciphertext) + decryptor.finalize()
            )
        except Exception as exc:
            raise EncryptedStoreError("encrypted reader authentication failed") from exc
        return EncryptedReadOnlySnapshot(
            self.path, self.root, self.registry, plaintext
        )

    def close(self) -> None:
        if self._closed:
            return
        try:
            if self.db.in_transaction:
                self.rollback()
            # All public commits already checkpoint.  This final checkpoint
            # covers additive initialization or direct administrative changes.
            self._persist_snapshot()
        finally:
            self._closed = True
            try:
                self.db.close()
            finally:
                _zero(self._key)
                self._key = None
                self._lock.release()


__all__ = [
    "EncryptedLifeStore",
    "EncryptedStoreError",
    "EncryptedStoreLocked",
    "EncryptedReadOnlySnapshot",
    "MAGIC",
]
