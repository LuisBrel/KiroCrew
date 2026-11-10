#!/usr/bin/env python3
"""Pipeline Studio package checksums: SHA256SUMS.txt at the app root.

    python scripts/checksums.py --write   # refresh after a deliberate change
    python scripts/checksums.py --check   # exit 0 when every file matches, 1 otherwise

One line per shipped file, ``<sha256>  <path relative to the app>``, sorted by path
(sha256sum's format). Host state and caches are not part of the package and are
skipped: data/, __pycache__/, .pytest_cache/, *.pyc, and SHA256SUMS.txt itself.
Links are refused rather than followed.

2.2.0: the top-level engine/ folder (the bundled video-pipeline repository, its own git
repository) is skipped too. It is covered by engine.bundle, which IS listed: the bundle's
HEAD tree names every engine file by its git hash, and tests/test_bundled_engine.py checks
engine/ against it file by file. engine/ holds 53 git links that are text files on Windows
and real links on a Mac, and KiroCrew's install drops engine/.git, so a per-file sha256 of
engine/ could not be the same on both hosts.
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SUMS = "SHA256SUMS.txt"
SKIP_FILES = {SUMS, ".DS_Store", "Thumbs.db", "desktop.ini"}
SKIP_DIRS = {"data", "__pycache__", ".pytest_cache"}
SKIP_TOP = {"engine"}


def inventory(root: Path = APP) -> dict[str, str]:
    rows: dict[str, str] = {}
    for current, dirs, files in os.walk(root):
        rel_dir = Path(current).relative_to(root)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (rel_dir == Path(".") and (d.startswith(".") or d in SKIP_TOP)))
        for name in sorted(files):
            path = Path(current) / name
            rel = path.relative_to(root).as_posix()
            if rel == SUMS or name in SKIP_FILES or name.startswith("._") or name.endswith(".pyc"):
                continue
            if path.is_symlink():
                raise SystemExit(f"refusing a link in the package: {rel}")
            rows[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rows


def render(rows: dict[str, str]) -> str:
    return "".join(f"{digest}  {rel}\n" for rel, digest in sorted(rows.items()))


def parse(text: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in text.splitlines():
        digest, sep, rel = line.partition("  ")
        if not sep or len(digest) != 64 or rel in rows:
            raise SystemExit(f"malformed or duplicate {SUMS} row: {line!r}")
        rows[rel] = digest
    return rows


def main(argv: list[str]) -> int:
    if argv[1:] not in (["--write"], ["--check"]):
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    rows = inventory()
    target = APP / SUMS
    if argv[1] == "--write":
        with open(target, "w", encoding="utf-8", newline="\n") as f:
            f.write(render(rows))
        print(f"wrote {SUMS}: {len(rows)} files")
        return 0
    recorded = parse(target.read_text(encoding="utf-8")) if target.is_file() else {}
    changed = sorted(rel for rel in rows.keys() & recorded.keys() if rows[rel] != recorded[rel])
    added = sorted(rows.keys() - recorded.keys())
    removed = sorted(recorded.keys() - rows.keys())
    for label, items in (("changed", changed), ("not listed", added), ("missing", removed)):
        for rel in items:
            print(f"{label}: {rel}")
    if changed or added or removed:
        print(f"FAIL {SUMS}: {len(changed)} changed, {len(added)} not listed, {len(removed)} missing")
        return 1
    print(f"PASS {SUMS}: {len(rows)} files match")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
