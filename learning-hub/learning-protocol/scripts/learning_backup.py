#!/usr/bin/env python3
"""Owner-only Learning snapshot; no restore, upload, or tutor API exposure."""
from __future__ import annotations
import argparse
from contextlib import ExitStack, closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
import tempfile
import time
from urllib.parse import quote
import uuid
import zipfile

_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:  # loaded by file path (tests, tools): find the sibling helper
    sys.path.insert(0, _SCRIPTS)
import portable_fs  # noqa: E402  (portable O_NOFOLLOW / flock)

MAX_BYTES = 100 * 1024 * 1024
CONFIG = Path.home() / ".kiro/crew/apps/learning-hub/data/config.json"
OUTPUT = Path(__file__).resolve().parents[1] / "output"
FIELDS = ("protocol_root", "state_root", "learner_id")
GAPS = ["Course source books and generated guides", "Models, media and interactive artifacts",
        "Native chat transcripts and private V2 member memory", "Global Knowledge graph and shared databases",
        "Credentials, global configuration, runtime tutor-workspaces", "Off-device redundancy and restore rehearsal"]


def safe_path(path):
    path = Path(path).absolute()
    for part in (path, *path.parents):
        # path_is_link, not is_symlink(): a Windows junction is not a symlink to Python, and
        # rglob below walks into one, so files outside the StateStore were archived.
        if portable_fs.path_is_link(part):
            raise ValueError(f"Symlink rejected: {part}")
    return path


def course_ids(protocol_root):
    """Every course the app can write, from the same merged catalog the adapter loads.

    A hard-coded six-course tuple silently omitted the two authored families: the
    snapshot succeeded, its coverage list named six courses, and a learner using
    Broad Interdisciplinary Knowledge or Communication & Business Practice had no
    backup of their state and no warning. The set is derived here instead, and a
    catalog that cannot be read or merged refuses rather than snapshotting a subset.
    """
    scripts = str(Path(__file__).resolve().parent)
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from family_courses import merged_course_ids
    catalog = json.loads(read_regular(Path(protocol_root) / "knowledge/learning-hub/catalog.json", 1024 * 1024))
    return merged_course_ids(catalog)


def read_regular(path, limit=MAX_BYTES):
    path = safe_path(path)
    fd = portable_fs.open_nofollow(path, os.O_RDONLY)
    with os.fdopen(fd, "rb") as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
            raise ValueError("Not a regular file or size limit exceeded")
        data = handle.read(limit + 1)
        after = os.fstat(handle.fileno())
        if len(data) > limit or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("Source changed or size limit exceeded")
        return data


@contextmanager
def state_lock(path, timeout=10):
    fd = portable_fs.open_nofollow(safe_path(path), os.O_RDONLY)
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError("Invalid StateStore lock")
        deadline = time.monotonic() + timeout
        while True:
            try:
                portable_fs.flock(handle, portable_fs.LOCK_SH | portable_fs.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("StateStore is busy; no snapshot created")
                time.sleep(0.05)
        try:
            yield
        finally:
            portable_fs.flock(handle, portable_fs.LOCK_UN)


def verify(path):
    path = safe_path(path)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("Archive exceeds limit")
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        if len(names) != len(set(names)) or sum(i.file_size for i in infos) > MAX_BYTES:
            raise ValueError("Duplicate entries or expanded size exceeds limit")
        for info in infos:
            parts = Path(info.filename).parts
            if info.filename.startswith("/") or ".." in parts or stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError("Unsafe archive entry")
        manifest = json.loads(archive.read("manifest.json"))
        if manifest.get("schema_version") != 1 or set(names) != set(manifest["files"]) | {"manifest.json"}:
            raise ValueError("Manifest coverage mismatch")
        for name, expected in manifest["files"].items():
            data = archive.read(name)
            if len(data) != expected["bytes"] or hashlib.sha256(data).hexdigest() != expected["sha256"]:
                raise ValueError(f"Hash mismatch: {name}")
    return manifest


def snapshot(config_path=CONFIG, output_root=OUTPUT, name=None):
    """Local owner entry point. Parameters support isolated fixture tests."""
    config_path = safe_path(config_path)
    config = json.loads(read_regular(config_path, 1024 * 1024))
    clean = {key: config[key] for key in FIELDS}
    protocol = safe_path(clean["protocol_root"])
    state = safe_path(clean["state_root"])
    if state != protocol / "output/learner-workspaces/learning-hub" or not (protocol / "scripts/state_store.py").is_file():
        raise ValueError("Configured state root is not the Learning Protocol workspace")
    if not isinstance(clean["learner_id"], str) or not clean["learner_id"]:
        raise ValueError("Missing learner identity")
    destination = safe_path(output_root) / "backups"
    safe_path(destination)
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    name = name or f"learning-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{uuid.uuid4().hex[:8]}.zip"
    if Path(name).name != name or not name.endswith(".zip"):
        raise ValueError("Expected a simple .zip filename")
    final = destination / name
    if final.exists() or final.is_symlink():
        raise FileExistsError(final)
    courses = course_ids(protocol)
    manifest = {"schema_version": 1, "created_utc": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                "files": {}, "coverage": [], "gaps": GAPS,
                "consistency": f"All {len(courses)} StateStore shared locks held together. Publication SQLite is a separate consistent database snapshot; no cross-store transaction guarantee."}
    total = 0
    with tempfile.TemporaryDirectory(prefix=".learning-backup-", dir=destination) as temporary:
        staging = Path(temporary) / "snapshot.zip"
        with zipfile.ZipFile(staging, "w", compression=zipfile.ZIP_STORED) as archive:
            def add(name, data):
                nonlocal total
                total += len(data)
                if total > MAX_BYTES - 1024 * 1024:
                    raise ValueError("Backup exceeds 100 MiB limit (including manifest reserve)")
                archive.writestr(name, data)
                manifest["files"][name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            add("app/config.json", (json.dumps(clean, indent=2) + "\n").encode())
            with ExitStack() as locks:
                for course in sorted(courses):
                    root = safe_path(state / course / ".learning-state")
                    if not (root / "CURRENT.json").is_file():
                        raise ValueError(f"Missing StateStore: {course}")
                    locks.enter_context(state_lock(root / "workspace.lock"))
                for course in sorted(courses):
                    root = state / course / ".learning-state"
                    for path in sorted(root.rglob("*")):
                        safe_path(path)
                        if path.is_dir():
                            continue
                        add(f"state/{course}/.learning-state/{path.relative_to(root).as_posix()}", read_regular(path, MAX_BYTES - total))
                    manifest["coverage"].append(f"Complete StateStore regular files: {course}; empty directories are reconstructible")
            database = config_path.parent / "publications.sqlite3"
            if database.exists() or database.is_symlink():
                safe_path(database)
                if database.stat().st_size > MAX_BYTES - total:
                    raise ValueError("Publication database exceeds remaining limit")
                for suffix in ("-wal", "-shm"):
                    safe_path(Path(str(database) + suffix))
                copied = Path(temporary) / "publications.sqlite3"
                # closing(): a Connection's own ``with`` only commits, and an open handle keeps
                # Windows from deleting the temporary copy (WinError 32 at cleanup).
                with closing(sqlite3.connect(f"file:{quote(str(database))}?mode=ro", uri=True)) as source, \
                        closing(sqlite3.connect(copied)) as target:
                    deadline = time.monotonic() + 10
                    page_size = source.execute("PRAGMA page_size").fetchone()[0]
                    def progress(status, remaining, pages):
                        if time.monotonic() > deadline or pages * page_size > MAX_BYTES - total:
                            raise ValueError("Publication snapshot exceeded bounded time/size")
                    source.backup(target, pages=128, progress=progress)
                    if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                        raise ValueError("Publication database integrity check failed")
                add("app/publications.sqlite3", read_regular(copied, MAX_BYTES - total))
                manifest["coverage"].append("Owner-reviewed publication proposals and receipts SQLite backup")
            else:
                manifest["coverage"].append("Publication database absent; no database included")
            manifest["coverage"].append("App config whitelist: protocol_root, state_root, learner_id")
            archive.writestr("manifest.json", json.dumps(manifest, indent=2) + "\n")
        os.chmod(staging, 0o600)
        verify(staging)
        portable_fs.fsync_file(staging)
        # Hard link is atomic and fails if another writer has claimed the name.
        os.link(staging, final, follow_symlinks=False)
        portable_fs.fsync_directory(destination)
    verify(final)
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, help="Verify an existing snapshot without restoring it")
    parser.add_argument("--name", help="Unique output filename; existing backups cannot be replaced")
    args = parser.parse_args()
    if args.verify:
        result = verify(args.verify)
        print(json.dumps({"verified": str(args.verify), "file_count": len(result["files"]), "gaps": result["gaps"]}, indent=2))
    else:
        print(snapshot(name=args.name))


if __name__ == "__main__":
    main()
