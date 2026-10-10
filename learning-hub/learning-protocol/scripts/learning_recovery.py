#!/usr/bin/env python3
"""Owner-only recovery bundles from an explicit file plan; restore into a NEW sandbox.

Never restores over a live course, KiroCrew home, or installed application.
Native memory ZIPs remain host-owned restore inputs, not direct database copies.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
import zipfile
from learning_backup import safe_path
import portable_fs

MAX_BYTES = 3 * 1024**3
MAX_FILES = 30000
CHUNK = 1024**2
RESERVE = 1024**3


def name_ok(name):
    if not isinstance(name, str) or not name or "\\" in name:
        raise ValueError("Invalid archive path")
    parts = name.split("/")
    if any(x in ("", ".", "..") for x in parts) or PurePosixPath(name).is_absolute():
        raise ValueError("Unsafe archive path")
    if name in ("recovery-manifest.json", "restore-receipt.json"):
        raise ValueError("Reserved manifest name")
    return name


def file_hash(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(CHUNK), b""):
            result.update(block)
    return result.hexdigest()


def verify(bundle):
    bundle = safe_path(bundle)
    if bundle.stat().st_size > MAX_BYTES + 32 * CHUNK:
        raise ValueError("Bundle exceeds size limit")
    with zipfile.ZipFile(bundle) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        if len(names) != len(set(names)) or len(names) > MAX_FILES + 1:
            raise ValueError("Duplicate files or file limit exceeded")
        if sum(i.file_size for i in infos) > MAX_BYTES:
            raise ValueError("Expanded size exceeds limit")
        for info in infos:
            if info.filename != "recovery-manifest.json":
                name_ok(info.filename)
            if stat.S_ISLNK(info.external_attr >> 16) or info.is_dir():
                raise ValueError("Only regular file entries are supported")
        manifest_info = archive.getinfo("recovery-manifest.json")
        if manifest_info.file_size > 16 * CHUNK:
            raise ValueError("Manifest exceeds limit")
        manifest = json.loads(archive.read(manifest_info))
        if manifest.get("version") != 1 or set(names) != set(manifest["files"]) | {"recovery-manifest.json"}:
            raise ValueError("Manifest coverage mismatch")
        for name, record in manifest["files"].items():
            digest = hashlib.sha256(); count = 0
            with archive.open(name) as source:
                for block in iter(lambda: source.read(CHUNK), b""):
                    digest.update(block); count += len(block)
            if digest.hexdigest() != record["sha256"] or count != record["bytes"]:
                raise ValueError("Payload hash mismatch: " + name)
    return manifest


def create(plan, destination):
    destination = safe_path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    if not destination.parent.is_dir():
        raise ValueError("Destination parent must already exist")
    entries = plan["entries"]
    if not entries or len(entries) > MAX_FILES:
        raise ValueError("Invalid file count")
    names = [name_ok(e["archive"]) for e in entries]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate archive names")
    sources = [safe_path(e["source"]) for e in entries]
    estimated = 0
    for source in sources:
        info = source.stat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Expected regular source")
        estimated += info.st_size
    if estimated > MAX_BYTES - 16 * CHUNK:
        raise ValueError("Payload exceeds size limit")
    if shutil.disk_usage(destination.parent).free < estimated * 2 + RESERVE:
        raise ValueError("Insufficient storage for snapshot and verification")
    manifest = {"version": 1, "files": {}, "coverage": plan.get("coverage", []),
                "gaps": plan.get("gaps", []), "consistency": plan.get("consistency", "Per-file stable read; not a cross-store transaction"),
                "restore_scope": "New sandbox only; native member snapshots require the supported host restore workflow"}
    with tempfile.TemporaryDirectory(prefix=".recovery-", dir=destination.parent) as raw:
        staging = Path(raw) / "bundle.zip"
        total = 0
        with zipfile.ZipFile(staging, "w", compression=zipfile.ZIP_STORED) as archive:
            for entry, source in zip(entries, sources):
                fd = portable_fs.open_nofollow(source, os.O_RDONLY)
                digest = hashlib.sha256(); count = 0
                with os.fdopen(fd, "rb") as handle, archive.open(entry["archive"], "w", force_zip64=True) as target:
                    before = os.fstat(handle.fileno())
                    if not stat.S_ISREG(before.st_mode):
                        raise ValueError("Source type changed")
                    for block in iter(lambda: handle.read(CHUNK), b""):
                        count += len(block); total += len(block)
                        if total > MAX_BYTES - 16 * CHUNK:
                            raise ValueError("Source growth exceeds budget")
                        digest.update(block); target.write(block)
                    after = os.fstat(handle.fileno())
                identity = lambda st: (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
                if identity(before) != identity(after) or count != before.st_size:
                    raise ValueError("Source changed during snapshot")
                manifest["files"][entry["archive"]] = {"bytes": count, "sha256": digest.hexdigest()}
            archive.writestr("recovery-manifest.json", json.dumps(manifest, indent=2))
        os.chmod(staging, 0o600)
        verify(staging)
        portable_fs.fsync_file(staging)
        os.link(staging, destination, follow_symlinks=False)
    return {"path": str(destination), "sha256": file_hash(destination), "files": len(entries), "bytes": destination.stat().st_size}


def restore_sandbox(bundle, destination):
    """Extract safely to a previously absent directory, never over live state."""
    destination = safe_path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    if not destination.parent.is_dir():
        raise ValueError("Sandbox parent must already exist")
    manifest = verify(bundle)
    size = sum(x["bytes"] for x in manifest["files"].values())
    if shutil.disk_usage(destination.parent).free < size + RESERVE:
        raise ValueError("Insufficient sandbox storage")
    destination.mkdir(mode=0o700)
    # Keep a partial owned sandbox on failure for inspection; never delete user data.
    with zipfile.ZipFile(safe_path(bundle)) as archive:
        for name in manifest["files"]:
            target = safe_path(destination / name)
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with archive.open(name) as source, target.open("xb") as output:
                os.chmod(target, 0o600)
                count = 0
                expected = manifest["files"][name]["bytes"]
                for block in iter(lambda: source.read(CHUNK), b""):
                    count += len(block)
                    if count > expected:
                        raise ValueError("Restored file exceeds verified size")
                    output.write(block)
                if count != expected:
                    raise ValueError("Restored file is shorter than verified size")
            if file_hash(target) != manifest["files"][name]["sha256"]:
                raise ValueError("Restored payload mismatch")
    receipt = {"bundle_sha256": file_hash(safe_path(bundle)), "files": len(manifest["files"]),
               "hashes_verified": True, "live_paths_overwritten": False, "gaps": manifest["gaps"]}
    (destination / "restore-receipt.json").write_text(json.dumps(receipt, indent=2))
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    c = commands.add_parser("create"); c.add_argument("plan", type=Path); c.add_argument("destination", type=Path)
    v = commands.add_parser("verify"); v.add_argument("bundle", type=Path)
    r = commands.add_parser("restore-sandbox"); r.add_argument("bundle", type=Path); r.add_argument("destination", type=Path)
    a = p.parse_args()
    if a.command == "create": result = create(json.loads(a.plan.read_text()), a.destination)
    elif a.command == "verify":
        m = verify(a.bundle); result = {"verified": True, "files": len(m["files"]), "gaps": m["gaps"]}
    else: result = restore_sandbox(a.bundle, a.destination)
    print(json.dumps(result, indent=2))

if __name__ == "__main__": main()
