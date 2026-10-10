#!/usr/bin/env python3
"""Seal the packaged Apple Protocol library: checksums, provenance capture, source mirror.

``library/`` is a byte-for-byte copy of ``../_sources/apple-protocol-dormant/kit`` (the only
editable source). This module, used by the importer and the package test, keeps
three things in step without git or network:

* ``library/SHA256SUMS.txt`` -- the manifest ``library/scripts/check_checksums.py``
  verifies (it never existed before, so that documented check could never pass);
* the ``capture`` block of ``migration/source-provenance.v1.json``;
* the mirror: every library file must equal its dormant source file, and every dormant
  source file must have its library copy (``mirror_missing``).

    python3 tools/library_seal.py                        # check, exit 1 on any drift
    python3 tools/library_seal.py --reseal --reason "..."  # after mirrored edits, no git

A reseal records the edit in ``postImportEdits`` with ``sourceCommitted: false``; the
next real import (``tools/import_apple_protocol.py``, which needs git) clears it.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EXCLUDED_NAMES = {".git", ".venv", "__pycache__", "dist", "node_modules"}
AGENT_SYSTEM_DIRS = ("personas", "skills", "registries", "policies", "prompts")
PROVENANCE = "migration/source-provenance.v1.json"
CHECKSUMS = "SHA256SUMS.txt"
DORMANT = "apple-protocol-dormant"  # the source tree's name (provenance logicalRoot)
# Where it lives: kirocrew_apps/_sources/, outside the app root, so `kirocrew app install`
# never copies it into the data home.
DORMANT_DIR = "../_sources/apple-protocol-dormant"
# Files the import generates inside library/ that have no dormant source file.
GENERATED = {f"library/{CHECKSUMS}"}


# The one ``.env*`` name that is shipped: a template with no secret (the kit's .gitignore
# keeps it with ``!.env.example``). Every other ``.env``/``.env.<x>`` stays out (AP-6).
ENV_TEMPLATE = ".env.example"


def excluded_name(name: str) -> bool:
    if name == ENV_TEMPLATE:
        return False
    return name in EXCLUDED_NAMES or name == ".DS_Store" or name.startswith(".env")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def packaged_files(app_root: Path) -> list[str]:
    """Package-relative POSIX paths of every library file the capture must cover."""
    library = app_root / "library"
    return sorted(
        path.relative_to(app_root).as_posix()
        for path in library.rglob("*")
        if path.is_file() and not any(excluded_name(part) for part in path.relative_to(library).parts)
    )


def _kitlib(library: Path):
    spec = importlib.util.spec_from_file_location("apple_kitlib", library / "scripts" / "kitlib.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def checksum_text(library: Path) -> str:
    """The manifest exactly as check_checksums.verify() reads it (kit's own file walk)."""
    kitlib = _kitlib(library)
    rows = []
    for path in sorted(kitlib.files(library)):
        rel = path.relative_to(library).as_posix()
        if rel == CHECKSUMS:
            continue
        rows.append(f"{kitlib.sha(path)}  {rel}")
    return "\n".join(rows) + "\n"


def write_checksums(library: Path) -> None:
    (library / CHECKSUMS).write_bytes(checksum_text(library).encode("utf-8"))


def capture(app_root: Path) -> tuple[list[dict[str, Any]], str]:
    files = []
    for rel in packaged_files(app_root):
        path = app_root / rel
        files.append({"path": rel, "bytes": path.stat().st_size, "sha256": sha256_file(path)})
    digest = hashlib.sha256("\n".join(f"{f['path']}:{f['sha256']}" for f in files).encode("utf-8")).hexdigest()
    return files, digest


def source_path(app_root: Path, rel: str) -> Path | None:
    """The dormant source file a packaged library file was copied from."""
    dormant = app_root / DORMANT_DIR
    inner = rel.removeprefix("library/")
    parts = inner.split("/")
    if rel in GENERATED:
        return None
    if inner == "APPLE_PROTOCOL_LICENSE":
        return dormant / "LICENSE"
    if inner == "agent-system/CORE_CONTRACT.md" or (parts[0] == "agent-system" and parts[1] in AGENT_SYSTEM_DIRS):
        return dormant / "kit" / inner
    return dormant / "kit" / "app-kit" / inner


def mirror_drift(app_root: Path) -> list[str] | None:
    """Library files whose bytes differ from (or lack) their dormant source; None if no source."""
    if not (app_root / DORMANT_DIR).is_dir():
        return None
    bad = []
    for rel in packaged_files(app_root):
        src = source_path(app_root, rel)
        if src is None:
            continue
        if not src.is_file() or src.read_bytes() != (app_root / rel).read_bytes():
            bad.append(rel)
    return bad


def _dormant_sources(dormant: Path):
    """(source file, library path) for every dormant file the import copies (import_apple_protocol)."""
    kit = dormant / "kit"
    roots = [(kit / "app-kit", "library")] + [
        (kit / "agent-system" / d, f"library/agent-system/{d}") for d in AGENT_SYSTEM_DIRS]
    for base, prefix in roots:
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            rel = path.relative_to(base)
            if not path.is_file() or any(excluded_name(part) for part in rel.parts):
                continue
            # The import replaces library/agent-system/<dir>/ and CORE_CONTRACT.md from kit/agent-system.
            if prefix == "library" and rel.parts[0] == "agent-system" and (
                    rel.parts[1:2] == ("CORE_CONTRACT.md",) or (len(rel.parts) > 2 and rel.parts[1] in AGENT_SYSTEM_DIRS)):
                continue
            yield path, f"{prefix}/{rel.as_posix()}"
    yield kit / "agent-system" / "CORE_CONTRACT.md", "library/agent-system/CORE_CONTRACT.md"
    yield dormant / "LICENSE", "library/APPLE_PROTOCOL_LICENSE"


def mirror_missing(app_root: Path) -> list[str] | None:
    """Library paths a dormant source file should have reached but did not (the reverse of
    ``mirror_drift``); None if no source."""
    dormant = app_root / DORMANT_DIR
    if not dormant.is_dir():
        return None
    return sorted(rel for src, rel in _dormant_sources(dormant) if src.is_file() and not (app_root / rel).is_file())


def check(app_root: Path) -> dict[str, Any]:
    library = app_root / "library"
    provenance = json.loads((app_root / PROVENANCE).read_text(encoding="utf-8"))
    files, digest = capture(app_root)
    manifest = library / CHECKSUMS
    return {
        "checksums_current": manifest.is_file() and manifest.read_text(encoding="utf-8") == checksum_text(library),
        "capture_current": provenance["capture"]["files"] == files
        and provenance["capture"]["selectionDigestSha256"] == digest,
        "mirror_drift": mirror_drift(app_root),
        "mirror_missing": mirror_missing(app_root),
    }


def reseal(app_root: Path, reason: str) -> dict[str, Any]:
    library = app_root / "library"
    drift = mirror_drift(app_root)
    if drift:
        raise SystemExit(f"refusing to reseal: {len(drift)} library files differ from {DORMANT_DIR}: {drift[:5]}")
    missing = mirror_missing(app_root)
    if missing:
        raise SystemExit(f"refusing to reseal: {len(missing)} {DORMANT_DIR} files have no library copy: {missing[:5]}")
    write_checksums(library)
    path = app_root / PROVENANCE
    provenance = json.loads(path.read_text(encoding="utf-8"))
    old = {f["path"]: f["sha256"] for f in provenance["capture"]["files"]}
    files, digest = capture(app_root)
    new = {f["path"]: f["sha256"] for f in files}
    entry = {
        "recordedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reason": reason,
        "added": sorted(set(new) - set(old)),
        "removed": sorted(set(old) - set(new)),
        "modified": sorted(p for p in set(old) & set(new) if old[p] != new[p]),
        "sourceMirrored": drift is not None,
        "sourceCommitted": False,
        "next": f"commit {DORMANT_DIR} and re-run tools/import_apple_protocol.py, which needs git",
    }
    provenance["capture"]["files"] = files
    provenance["capture"]["selectionDigestSha256"] = digest
    provenance.setdefault("postImportEdits", []).append(entry)
    write_json(path, provenance)
    return entry


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    parser.add_argument("--reseal", action="store_true")
    parser.add_argument("--reason", default="")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.reseal:
        if not args.reason.strip():
            parser.error("--reseal needs --reason")
        entry = reseal(root, args.reason.strip())
        print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in entry.items()}, indent=2))
        return 0
    result = check(root)
    print(json.dumps(result, indent=2))
    ok = result["checksums_current"] and result["capture_current"] and not result["mirror_drift"] \
        and not result["mirror_missing"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
