"""Revisioned, content-addressed learner state with one atomic visibility pointer."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping

try:  # the protocol's portable O_NOFOLLOW / flock (POSIX and Windows)
    from . import portable_fs
except ImportError:
    import portable_fs  # type: ignore


DOMAINS = ("roadmap", "progress", "reviews", "misconceptions", "projects", "curriculum")
MAX_JSON_BYTES = 2 * 1024 * 1024
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")


class StateStoreError(RuntimeError):
    """Raised when a state boundary or transaction invariant is violated."""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest_json(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def require_safe_id(value: str, label: str = "identifier") -> str:
    if not SAFE_ID.fullmatch(str(value)):
        raise StateStoreError(f"Unsafe {label}: {value!r}")
    return str(value)


def bounded_path(root: Path, value: str | Path, *, must_exist: bool = False) -> Path:
    base = root.expanduser().resolve()
    candidate = Path(value).expanduser()
    candidate = candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise StateStoreError(f"Path escapes workspace: {value}") from exc
    if must_exist and not candidate.is_file():
        raise StateStoreError(f"Required file is missing: {candidate}")
    return candidate


def read_json(path: Path, *, max_bytes: int = MAX_JSON_BYTES) -> Any:
    try:
        size = path.stat().st_size
    except FileNotFoundError as exc:
        raise StateStoreError(f"Missing JSON file: {path}") from exc
    if size > max_bytes:
        raise StateStoreError(f"JSON file exceeds {max_bytes} bytes: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StateStoreError(f"Invalid JSON in {path}: {exc}") from exc


def _sync_directory(path: Path) -> None:
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        # fdopen first, so every failure below closes the descriptor: Windows cannot
        # unlink an open file, and the cleanup then masked the real error as WinError 32.
        with os.fdopen(fd, "wb") as handle:
            # mkstemp already creates 0o600 on POSIX; fchmod keeps that explicit there.
            # Windows Pythons before 3.13 have no os.fchmod (3.13+ only sets read-only).
            if hasattr(os, "fchmod"):
                os.fchmod(handle.fileno(), 0o600)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        _sync_directory(path.parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def write_json_once(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise StateStoreError(f"Immutable record already exists: {path}") from exc
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        _sync_directory(path.parent)
    except Exception:
        path.unlink(missing_ok=True)
        raise


class StateStore:
    """Owns immutable objects and the mutable, atomic CURRENT.json pointer."""

    def __init__(self, workspace: str | Path) -> None:
        self.workspace = Path(workspace).expanduser().resolve()
        if not self.workspace.is_dir():
            raise StateStoreError(f"Workspace is not a directory: {self.workspace}")
        self.root = bounded_path(self.workspace, ".learning-state")
        self.current_path = self.root / "CURRENT.json"
        self.objects_dir = self.root / "objects"
        self.lock_path = self.root / "workspace.lock"
        for relative in (
            "objects",
            "handoffs/open",
            "handoffs/closed",
            "imports/provisional",
            "imports/accepted",
            "conflicts",
            "decisions",
            "transactions",
        ):
            (self.root / relative).mkdir(parents=True, exist_ok=True)

    @contextmanager
    def lock(self, timeout_seconds: float = 10.0) -> Iterator[None]:
        self.lock_path.touch(mode=0o600, exist_ok=True)
        with self.lock_path.open("r+") as handle:
            deadline = time.monotonic() + timeout_seconds
            while True:
                try:
                    portable_fs.flock(handle.fileno(), portable_fs.LOCK_EX | portable_fs.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise StateStoreError("Timed out waiting for the workspace state lock")
                    time.sleep(0.05)
            try:
                yield
            finally:
                portable_fs.flock(handle.fileno(), portable_fs.LOCK_UN)

    def _default_domain(self, domain: str) -> Any:
        defaults: dict[str, Any] = {
            "roadmap": {"schema_version": "1.0", "milestones": [], "sequence": []},
            "progress": {
                "schema_version": "1.0",
                "active_track_id": None,
                "topics": {},
                "evidence": [],
                "exact_next_action": "No next action recorded.",
            },
            "reviews": {"schema_version": "1.0", "items": []},
            "misconceptions": {"schema_version": "1.0", "items": []},
            "projects": {"schema_version": "1.0", "items": []},
            "curriculum": {"schema_version": "1.0", "files": {}},
        }
        return defaults[domain]

    def _source_domain(self, domain: str) -> Any:
        direct = {
            "progress": self.workspace / "progress" / "progress.json",
            "reviews": self.workspace / "reviews" / "review-queue.json",
            "misconceptions": self.workspace / "misconceptions" / "misconception-log.json",
        }.get(domain)
        if direct and direct.is_file():
            return read_json(direct)
        directory_name = {"roadmap": "roadmaps", "projects": "projects", "curriculum": "curricula"}.get(domain)
        if directory_name:
            directory = self.workspace / directory_name
            files = sorted(path for path in directory.glob("*.json") if path.is_file()) if directory.is_dir() else []
            if len(files) == 1:
                return read_json(files[0])
            if files:
                return {"schema_version": "1.0", "files": {path.name: read_json(path) for path in files}}
        return self._default_domain(domain)

    def put_object(self, value: Any) -> str:
        digest = digest_json(value)
        path = self.objects_dir / f"{digest}.json"
        if path.exists():
            existing = read_json(path)
            if digest_json(existing) != digest:
                raise StateStoreError(f"Content-addressed object is corrupt: {path}")
            return digest
        write_json_once(path, value)
        return digest

    def get_object(self, digest: str) -> Any:
        if not re.fullmatch(r"[a-f0-9]{64}", str(digest)):
            raise StateStoreError(f"Invalid object hash: {digest!r}")
        path = self.objects_dir / f"{digest}.json"
        value = read_json(path)
        if digest_json(value) != digest:
            raise StateStoreError(f"Object digest mismatch: {digest}")
        return value

    def ensure_current_locked(self) -> dict[str, Any]:
        if self.current_path.exists():
            return self.read_current_locked()
        hashes = {domain: self.put_object(self._source_domain(domain)) for domain in DOMAINS}
        current = {
            "schema_version": "1.0",
            "revision": 0,
            "objects": hashes,
            "updated_at": utc_now(),
            "last_transaction_id": None,
        }
        atomic_write_json(self.current_path, current)
        return current

    def ensure_current(self) -> dict[str, Any]:
        with self.lock():
            return self.ensure_current_locked()

    def read_current_locked(self) -> dict[str, Any]:
        current = read_json(self.current_path)
        if set(current.get("objects", {})) != set(DOMAINS):
            raise StateStoreError("CURRENT.json does not name every canonical state domain")
        if not isinstance(current.get("revision"), int) or current["revision"] < 0:
            raise StateStoreError("CURRENT.json has an invalid revision")
        return current

    def read_current(self) -> dict[str, Any]:
        if not self.current_path.exists():
            return self.ensure_current()
        return self.read_current_locked()

    def read_snapshot(self) -> tuple[dict[str, Any], dict[str, Any]]:
        current = self.read_current()
        domains = {domain: self.get_object(current["objects"][domain]) for domain in DOMAINS}
        return current, domains

    def commit_locked(
        self,
        updates: Mapping[str, Any],
        *,
        expected_revision: int,
        metadata: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        unknown = set(updates) - set(DOMAINS)
        if unknown:
            raise StateStoreError(f"Unknown state domains: {sorted(unknown)}")
        current = self.ensure_current_locked()
        if current["revision"] != expected_revision:
            raise StateStoreError(
                f"Stale state revision: expected {expected_revision}, current {current['revision']}"
            )
        hashes = dict(current["objects"])
        for domain, value in updates.items():
            hashes[domain] = self.put_object(value)
        transaction_id = f"txn_{uuid.uuid4().hex[:24]}"
        next_current = {
            "schema_version": "1.0",
            "revision": expected_revision + 1,
            "objects": hashes,
            "updated_at": utc_now(),
            "last_transaction_id": transaction_id,
        }
        transaction = {
            "schema_version": "1.0",
            "transaction_id": transaction_id,
            "created_at": next_current["updated_at"],
            "base_revision": expected_revision,
            "result_revision": next_current["revision"],
            "before": current["objects"],
            "after": hashes,
            # Domains whose CONTENT differs, not the ones re-committed. A whole-snapshot
            # commit (learning_hub._change passes every domain) named all six even when
            # nothing changed: a live transaction was observed with identical before/after
            # hashes for all six domains yet changed_domains listing all six.
            "changed_domains": sorted(d for d, digest in hashes.items() if current["objects"].get(d) != digest),
            "metadata": dict(metadata or {}),
        }
        write_json_once(self.record_path("transactions", transaction_id), transaction)
        atomic_write_json(self.current_path, next_current)
        return next_current

    def commit(
        self,
        updates: Mapping[str, Any],
        *,
        expected_revision: int,
        metadata: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        with self.lock():
            return self.commit_locked(updates, expected_revision=expected_revision, metadata=metadata)

    def record_path(self, kind: str, record_id: str) -> Path:
        directories = {
            "handoffs-open": "handoffs/open",
            "handoffs-closed": "handoffs/closed",
            "provisional": "imports/provisional",
            "accepted": "imports/accepted",
            "conflicts": "conflicts",
            "decisions": "decisions",
            "transactions": "transactions",
        }
        if kind not in directories:
            raise StateStoreError(f"Unknown record kind: {kind}")
        return self.root / directories[kind] / f"{require_safe_id(record_id)}.json"

    def write_record_once(self, kind: str, record_id: str, value: Any) -> Path:
        path = self.record_path(kind, record_id)
        write_json_once(path, value)
        return path

    def read_record(self, kind: str, record_id: str) -> Any:
        return read_json(self.record_path(kind, record_id))

    def list_records(self, kind: str) -> list[Path]:
        sample = self.record_path(kind, "placeholder")
        return sorted(sample.parent.glob("*.json"))

    def verify(self) -> dict[str, Any]:
        problems: list[str] = []
        try:
            current = self.read_current()
        except StateStoreError as exc:
            return {"ok": False, "revision": None, "objects_checked": 0, "problems": [str(exc)]}
        checked = 0
        for domain, digest in current["objects"].items():
            try:
                self.get_object(digest)
                checked += 1
            except StateStoreError as exc:
                problems.append(f"{domain}: {exc}")
        transaction_id = current.get("last_transaction_id")
        if transaction_id:
            try:
                transaction = self.read_record("transactions", transaction_id)
                if transaction.get("result_revision") != current["revision"]:
                    problems.append("Last transaction revision does not match CURRENT.json")
                if transaction.get("after") != current["objects"]:
                    problems.append("Last transaction object map does not match CURRENT.json")
            except StateStoreError as exc:
                problems.append(str(exc))
        return {
            "ok": not problems,
            "revision": current["revision"],
            "objects_checked": checked,
            "problems": problems,
        }
