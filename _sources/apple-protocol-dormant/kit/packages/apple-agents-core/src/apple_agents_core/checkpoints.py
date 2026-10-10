from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .db import Database
from .errors import AgentSystemError


@contextmanager
def exclusive_lock(path: Path, stale_after_seconds: int = 600) -> Iterator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.write(descriptor, json.dumps({"pid": os.getpid(), "created": time.time()}).encode())
            os.close(descriptor)
            break
        except FileExistsError:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                stale = time.time() - float(data.get("created", 0)) > stale_after_seconds
                owner_alive = _pid_alive(int(data.get("pid", -1)))
            except (ValueError, json.JSONDecodeError, OSError):
                stale, owner_alive = True, False
            if stale and not owner_alive:
                path.unlink(missing_ok=True)
                continue
            raise AgentSystemError("CHECKPOINT_LOCKED", "Checkpoint lock is active", {"path": str(path)})
    try:
        yield
    finally:
        path.unlink(missing_ok=True)


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def create_checkpoint(db: Database, state_dir: Path, run_id: str, iteration: int, metadata: dict[str, Any]) -> dict[str, Any]:
    checkpoint_dir = state_dir / "checkpoints" / run_id
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    final_dir = checkpoint_dir / f"{iteration:04d}"
    with exclusive_lock(state_dir / "locks" / f"checkpoint-{run_id}.lock"):
        with tempfile.TemporaryDirectory(dir=checkpoint_dir, prefix=".tmp-") as temp_name:
            temp = Path(temp_name)
            snapshot = temp / "state.sqlite3"
            source = sqlite3.connect(db.path)
            target = sqlite3.connect(snapshot)
            try:
                source.backup(target)
            finally:
                target.close()
                source.close()
            metadata_payload = {**metadata, "run_id": run_id, "iteration": iteration}
            (temp / "metadata.json").write_text(json.dumps(metadata_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            digest = hashlib.sha256(snapshot.read_bytes() + (temp / "metadata.json").read_bytes()).hexdigest()
            (temp / "SHA256").write_text(digest + "\n", encoding="utf-8")
            if final_dir.exists():
                raise AgentSystemError("CHECKPOINT_EXISTS", "Refusing to replace an existing checkpoint")
            os.replace(temp, final_dir)
        checkpoint_id = db.add_checkpoint(run_id, iteration, final_dir, digest)
    return {"id": checkpoint_id, "path": str(final_dir), "sha256": digest, "iteration": iteration}


def validate_checkpoint(path: Path, expected_digest: str | None = None) -> dict[str, Any]:
    if any((path/name).is_symlink() for name in ("metadata.json", "state.sqlite3", "SHA256")):
        raise AgentSystemError("CHECKPOINT_SYMLINK", "Checkpoint members must be regular files")
    metadata = json.loads((path / "metadata.json").read_text(encoding="utf-8"))
    expected = (path / "SHA256").read_text(encoding="utf-8").strip()
    actual = hashlib.sha256((path / "state.sqlite3").read_bytes() + (path / "metadata.json").read_bytes()).hexdigest()
    if actual != expected or (expected_digest is not None and actual != expected_digest):
        raise AgentSystemError("CHECKPOINT_HASH_MISMATCH", "Checkpoint digest does not match", {"path": str(path)})
    return metadata
