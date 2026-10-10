"""Authenticated encryption for explicit LifeOS backup and export artifacts.

The canonical database remains ordinary SQLite so it is inspectable, portable,
and recoverable.  This module protects *portable copies* using an authenticated
AES-256-GCM envelope with a key derived from a user-supplied passphrase via
scrypt.  Passphrases and derived keys are never written to canonical state.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import struct
import tempfile
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Callable

from .backup import BackupManager, check as sqlite_check
from .store import utc_now


MAGIC = b"LIFEOS-ENC-1\x00"
TAG_SIZE = 16
CHUNK_SIZE = 1024 * 1024
DEFAULT_SCRYPT_N = 2**14
DEFAULT_SCRYPT_R = 8
DEFAULT_SCRYPT_P = 1


class EncryptionError(RuntimeError):
    """The encrypted-artifact operation failed closed."""


def _crypto() -> tuple[Any, Any, Any, Any, Any, Any]:
    try:
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    except ImportError as exc:  # pragma: no cover - exercised only without optional dependency
        raise EncryptionError(
            "encrypted artifacts require the optional 'cryptography' dependency"
        ) from exc
    return InvalidTag, hashes, Cipher, algorithms, modes, Scrypt


def _secret_bytes(passphrase: str | bytes) -> bytes:
    if isinstance(passphrase, str):
        secret = passphrase.encode("utf-8")
    elif isinstance(passphrase, bytes):
        secret = passphrase
    else:
        raise EncryptionError("passphrase must be text or bytes")
    if len(secret) < 12:
        raise EncryptionError("passphrase must contain at least 12 UTF-8 bytes")
    return secret


def _derive_key(passphrase: str | bytes, salt: bytes, *, n: int, r: int, p: int) -> bytes:
    _InvalidTag, _hashes, _Cipher, _algorithms, _modes, Scrypt = _crypto()
    try:
        return Scrypt(salt=salt, length=32, n=n, r=r, p=p).derive(_secret_bytes(passphrase))
    except Exception as exc:
        raise EncryptionError("could not derive artifact key") from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def _chmod_private(path: Path) -> None:
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _header_bytes(header: dict[str, Any]) -> bytes:
    return json.dumps(
        header, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _read_envelope_header(handle: BinaryIO) -> tuple[dict[str, Any], bytes, int]:
    magic = handle.read(len(MAGIC))
    if magic != MAGIC:
        raise EncryptionError("not a supported LifeOS encrypted artifact")
    raw_length = handle.read(4)
    if len(raw_length) != 4:
        raise EncryptionError("truncated encrypted-artifact header")
    length = struct.unpack(">I", raw_length)[0]
    if not 1 <= length <= 65536:
        raise EncryptionError("invalid encrypted-artifact header length")
    raw = handle.read(length)
    if len(raw) != length:
        raise EncryptionError("truncated encrypted-artifact metadata")
    try:
        header = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise EncryptionError("invalid encrypted-artifact metadata") from exc
    required = {
        "version",
        "artifact_kind",
        "algorithm",
        "kdf",
        "salt_b64",
        "nonce_b64",
        "original_sha256",
        "original_size_bytes",
        "created_at",
    }
    if not isinstance(header, dict) or not required <= set(header):
        raise EncryptionError("encrypted-artifact metadata is incomplete")
    if header["version"] != 1 or header["algorithm"] != "AES-256-GCM":
        raise EncryptionError("unsupported encrypted-artifact version or algorithm")
    kdf = header["kdf"]
    if not isinstance(kdf, dict) or kdf.get("name") != "scrypt":
        raise EncryptionError("unsupported encrypted-artifact key derivation")
    return header, raw, len(MAGIC) + 4 + length


@dataclass(frozen=True)
class EncryptionReport:
    path: str
    artifact_kind: str
    sha256: str
    encrypted_size_bytes: int
    original_sha256: str
    original_size_bytes: int
    algorithm: str
    kdf: str
    encrypted_at: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "artifact_kind": self.artifact_kind,
            "sha256": self.sha256,
            "encrypted_size_bytes": self.encrypted_size_bytes,
            "original_sha256": self.original_sha256,
            "original_size_bytes": self.original_size_bytes,
            "algorithm": self.algorithm,
            "kdf": self.kdf,
            "encrypted_at": self.encrypted_at,
        }


class EncryptedArtifactManager:
    """Create, inspect and restore user-authorized encrypted artifacts."""

    def __init__(self, store: Any) -> None:
        self.store = store

    @staticmethod
    def encrypt_file(
        source: str | Path,
        output: str | Path,
        passphrase: str | bytes,
        *,
        artifact_kind: str,
        overwrite: bool = False,
    ) -> EncryptionReport:
        _InvalidTag, _hashes, Cipher, algorithms, modes, _Scrypt = _crypto()
        source_path = Path(source).resolve()
        output_path = Path(output).resolve()
        if not source_path.is_file():
            raise EncryptionError("source artifact not found")
        if source_path == output_path:
            raise EncryptionError("encrypted output must differ from source")
        if artifact_kind not in {"database_backup", "portable_export"}:
            raise EncryptionError("unsupported encrypted artifact kind")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if output_path.exists() and not overwrite:
            raise EncryptionError("encrypted output exists")
        salt = os.urandom(16)
        nonce = os.urandom(12)
        header = {
            "version": 1,
            "artifact_kind": artifact_kind,
            "algorithm": "AES-256-GCM",
            "kdf": {
                "name": "scrypt",
                "n": DEFAULT_SCRYPT_N,
                "r": DEFAULT_SCRYPT_R,
                "p": DEFAULT_SCRYPT_P,
                "length": 32,
            },
            "salt_b64": base64.b64encode(salt).decode("ascii"),
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
            "original_sha256": _sha256(source_path),
            "original_size_bytes": source_path.stat().st_size,
            "created_at": utc_now(),
        }
        metadata = _header_bytes(header)
        key = _derive_key(
            passphrase,
            salt,
            n=DEFAULT_SCRYPT_N,
            r=DEFAULT_SCRYPT_R,
            p=DEFAULT_SCRYPT_P,
        )
        encryptor = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
        encryptor.authenticate_additional_data(metadata)
        temp = output_path.with_name(output_path.name + ".tmp")
        temp.unlink(missing_ok=True)
        try:
            with source_path.open("rb") as source_handle, temp.open("wb") as target:
                target.write(MAGIC)
                target.write(struct.pack(">I", len(metadata)))
                target.write(metadata)
                for block in iter(lambda: source_handle.read(CHUNK_SIZE), b""):
                    target.write(encryptor.update(block))
                target.write(encryptor.finalize())
                target.write(encryptor.tag)
                target.flush()
                os.fsync(target.fileno())
            _chmod_private(temp)
            os.replace(temp, output_path)
            _chmod_private(output_path)
        except Exception:
            temp.unlink(missing_ok=True)
            raise
        return EncryptionReport(
            path=str(output_path),
            artifact_kind=artifact_kind,
            sha256=_sha256(output_path),
            encrypted_size_bytes=output_path.stat().st_size,
            original_sha256=header["original_sha256"],
            original_size_bytes=header["original_size_bytes"],
            algorithm=header["algorithm"],
            kdf=header["kdf"]["name"],
            encrypted_at=header["created_at"],
        )

    @staticmethod
    def decrypt_file(
        source: str | Path,
        output: str | Path,
        passphrase: str | bytes,
        *,
        expected_kind: str | None = None,
        overwrite: bool = False,
        verifier: Callable[[Path], None] | None = None,
    ) -> dict[str, Any]:
        InvalidTag, _hashes, Cipher, algorithms, modes, _Scrypt = _crypto()
        source_path = Path(source).resolve()
        output_path = Path(output).resolve()
        if not source_path.is_file():
            raise EncryptionError("encrypted artifact not found")
        if source_path == output_path:
            raise EncryptionError("decrypted output must differ from source")
        if output_path.exists() and not overwrite:
            raise EncryptionError("decrypted target exists")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp = output_path.with_name(output_path.name + ".decrypt-tmp")
        temp.unlink(missing_ok=True)
        try:
            total_size = source_path.stat().st_size
            with source_path.open("rb") as source_handle:
                header, metadata, payload_offset = _read_envelope_header(source_handle)
                if expected_kind and header["artifact_kind"] != expected_kind:
                    raise EncryptionError("encrypted artifact has the wrong kind")
                try:
                    salt = base64.b64decode(header["salt_b64"], validate=True)
                    nonce = base64.b64decode(header["nonce_b64"], validate=True)
                except Exception as exc:
                    raise EncryptionError("invalid encrypted-artifact encoding") from exc
                if len(salt) != 16 or len(nonce) != 12:
                    raise EncryptionError("invalid encrypted-artifact salt or nonce")
                kdf = header["kdf"]
                if (
                    kdf.get("n") != DEFAULT_SCRYPT_N
                    or kdf.get("r") != DEFAULT_SCRYPT_R
                    or kdf.get("p") != DEFAULT_SCRYPT_P
                    or kdf.get("length") != 32
                ):
                    raise EncryptionError("unsupported encrypted-artifact KDF parameters")
                key = _derive_key(
                    passphrase,
                    salt,
                    n=int(kdf["n"]),
                    r=int(kdf["r"]),
                    p=int(kdf["p"]),
                )
                ciphertext_size = total_size - payload_offset - TAG_SIZE
                if ciphertext_size < 0:
                    raise EncryptionError("truncated encrypted artifact")
                source_handle.seek(total_size - TAG_SIZE)
                tag = source_handle.read(TAG_SIZE)
                source_handle.seek(payload_offset)
                decryptor = Cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
                decryptor.authenticate_additional_data(metadata)
                remaining = ciphertext_size
                with temp.open("wb") as target:
                    while remaining:
                        block = source_handle.read(min(CHUNK_SIZE, remaining))
                        if not block:
                            raise EncryptionError("truncated encrypted artifact")
                        remaining -= len(block)
                        target.write(decryptor.update(block))
                    try:
                        target.write(decryptor.finalize())
                    except InvalidTag as exc:
                        raise EncryptionError("wrong passphrase or tampered encrypted artifact") from exc
                    target.flush()
                    os.fsync(target.fileno())
            if temp.stat().st_size != int(header["original_size_bytes"]):
                raise EncryptionError("decrypted artifact size mismatch")
            if _sha256(temp) != header["original_sha256"]:
                raise EncryptionError("decrypted artifact checksum mismatch")
            if verifier:
                verifier(temp)
            _chmod_private(temp)
            os.replace(temp, output_path)
            _chmod_private(output_path)
            return {
                "path": str(output_path),
                "artifact_kind": header["artifact_kind"],
                "sha256": header["original_sha256"],
                "size_bytes": header["original_size_bytes"],
                "integrity": "authenticated",
            }
        except Exception:
            temp.unlink(missing_ok=True)
            raise

    def _record(self, report: EncryptionReport, *, actor: str) -> str:
        payload = {
            **report.as_dict(),
            "status": "created",
            "storage_version": int(self.store.get_meta("storage_version", 0)),
        }
        return self.store.put(
            "encrypted_artifact",
            payload,
            sensitivity="sensitive",
            privacy_mode="restricted",
            actor=actor,
        )

    def create_backup(
        self,
        output: str | Path,
        passphrase: str | bytes,
        *,
        actor: str = "user",
    ) -> dict[str, Any]:
        output_path = Path(output).resolve()
        with tempfile.TemporaryDirectory(prefix="lifeos-plain-backup-") as td:
            plain = Path(td) / "lifeos.db"
            target = sqlite3.connect(str(plain))
            try:
                self.store.db.backup(target)
            finally:
                target.close()
            if sqlite_check(plain) != "ok":
                raise EncryptionError("temporary backup failed SQLite integrity")
            _chmod_private(plain)
            report = self.encrypt_file(
                plain, output_path, passphrase, artifact_kind="database_backup"
            )
        record_id = self._record(report, actor=actor)
        return {**report.as_dict(), "record_id": record_id}

    def create_export(
        self,
        output: str | Path,
        passphrase: str | bytes,
        *,
        actor: str = "user",
    ) -> dict[str, Any]:
        output_path = Path(output).resolve()
        with tempfile.TemporaryDirectory(prefix="lifeos-plain-export-") as td:
            plain = Path(td) / "lifeos.jsonl"
            self.store.export_jsonl(plain)
            report = self.encrypt_file(
                plain, output_path, passphrase, artifact_kind="portable_export"
            )
        record_id = self._record(report, actor=actor)
        return {**report.as_dict(), "record_id": record_id}

    @staticmethod
    def restore_backup(
        encrypted_path: str | Path,
        target_path: str | Path,
        passphrase: str | bytes,
        *,
        overwrite: bool = False,
    ) -> dict[str, Any]:
        target = Path(target_path).resolve()
        with tempfile.TemporaryDirectory(prefix="lifeos-decrypted-backup-") as td:
            plain = Path(td) / "lifeos.db"

            def verify_sqlite(path: Path) -> None:
                if sqlite_check(path) != "ok":
                    raise EncryptionError("decrypted database failed SQLite integrity")

            EncryptedArtifactManager.decrypt_file(
                encrypted_path,
                plain,
                passphrase,
                expected_kind="database_backup",
                verifier=verify_sqlite,
            )
            return BackupManager.restore(plain, target, overwrite=overwrite)

    @staticmethod
    def decrypt_export(
        encrypted_path: str | Path,
        target_path: str | Path,
        passphrase: str | bytes,
        *,
        overwrite: bool = False,
    ) -> dict[str, Any]:
        return EncryptedArtifactManager.decrypt_file(
            encrypted_path,
            target_path,
            passphrase,
            expected_kind="portable_export",
            overwrite=overwrite,
        )
