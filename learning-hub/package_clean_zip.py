#!/usr/bin/env python3
"""
Package Learning Hub for export / Web Gemini analysis.

Creates a clean, self-contained zip archive containing:
  - Full application source code (backend, UI, skills, agents, MCP)
  - Complete documentation and architectural guides
  - Test suites and test fixtures
  - Essential Learning Protocol engine scripts, schemas, and templates

Excludes heavy/disposable bloat:
  - .team-candidates/ (recursive repository snapshots from assessment runs)
  - data/install-candidate-*/ (historical build snapshots)
  - learning-protocol/output/ (heavy compiled HTMLs, intake corpora, learner views)
  - learning-protocol/input/ (raw course intake packages)
  - learning-protocol/examples/ (curriculum PDFs)
  - learning-protocol/docs/history/ and docs/reports/
  - Internal audit journals (morphology-migration-journal.json)
  - __pycache__, *.pyc, .pytest_cache, .DS_Store, macOS AppleDouble files, and zip files.
"""

from __future__ import annotations

import argparse
import os
import sys
import zipfile
from pathlib import Path

# Directories to skip entirely
EXCLUDE_DIR_NAMES = {
    ".team-candidates",
    "__pycache__",
    ".pytest_cache",
    ".playwright-cli",
    "node_modules",
    "coverage",
    ".git",
    ".venv",
    ".build",
    "preview",
}

# App-relative directory prefixes to exclude
EXCLUDE_PREFIXES = (
    "data/install-candidate-",
    "learning-protocol/output",
    "learning-protocol/input",
    "learning-protocol/examples",
    "learning-protocol/docs/history",
    "learning-protocol/docs/reports",
)

# Exact filenames to exclude
EXCLUDE_FILE_NAMES = {
    ".DS_Store",
    "morphology-migration-journal.json",
}


def should_include(rel_path: str, filename: str) -> bool:
    if filename in EXCLUDE_FILE_NAMES:
        return False
    if filename.startswith("._"):
        return False
    if filename.endswith(".pyc") or filename.endswith(".pyo"):
        return False
    if rel_path != "runtime/worksheet/python_stdlib.zip" and (filename.endswith(".zip") or filename.endswith(".tar.gz")):
        return False
    for prefix in EXCLUDE_PREFIXES:
        if rel_path == prefix or rel_path.startswith(prefix + "/"):
            return False
    return True


def package_learning_hub(output_path: Path, hub_dir: Path | None = None) -> tuple[int, int, int]:
    """
    Builds the clean zip archive.
    Returns (file_count, uncompressed_bytes, compressed_bytes).
    """
    if hub_dir is None:
        hub_dir = Path(__file__).resolve().parent

    file_count = 0
    total_uncompressed = 0

    # Ensure parent dir exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for dirpath, dirnames, filenames in os.walk(hub_dir):
            rel_dir = Path(dirpath).relative_to(hub_dir).as_posix()
            if rel_dir == ".":
                rel_dir = ""

            # Prune excluded directories in-place
            dirnames[:] = [
                d for d in dirnames
                if d not in EXCLUDE_DIR_NAMES
                and not any((f"{rel_dir}/{d}".strip("/") if rel_dir else d).startswith(p) for p in EXCLUDE_PREFIXES)
            ]

            for filename in sorted(filenames):
                file_rel = f"{rel_dir}/{filename}".strip("/") if rel_dir else filename
                if not should_include(file_rel, filename):
                    continue

                abs_file = Path(dirpath) / filename
                if abs_file.is_symlink() or not abs_file.is_file():
                    continue

                file_size = abs_file.stat().st_size
                # Normalize archive name under learning-hub/
                arcname = f"learning-hub/{file_rel}"
                zf.write(abs_file, arcname=arcname)

                file_count += 1
                total_uncompressed += file_size

    compressed_size = output_path.stat().st_size
    return file_count, total_uncompressed, compressed_size


def main() -> None:
    parser = argparse.ArgumentParser(description="Package clean Learning Hub repo for Gemini/sharing.")
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "learning-hub-clean.zip",
        help="Target zip path (default: ../learning-hub-clean.zip)",
    )
    args = parser.parse_args()

    hub_dir = Path(__file__).resolve().parent
    out_file = args.output.resolve()

    print(f"📦 Packaging Learning Hub from: {hub_dir}")
    print(f"🎯 Output destination:        {out_file}")

    count, uncompressed, compressed = package_learning_hub(out_file, hub_dir)

    print("\n✅ Clean archive successfully created!")
    print(f"   • Total files included:     {count:,}")
    print(f"   • Uncompressed source size: {uncompressed / (1024 * 1024):.2f} MB")
    print(f"   • Compressed zip size:      {compressed / (1024 * 1024):.2f} MB")
    print(f"   • Location:                 {out_file}")


if __name__ == "__main__":
    main()
