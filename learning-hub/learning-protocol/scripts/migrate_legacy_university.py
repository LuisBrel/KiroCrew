#!/usr/bin/env python3
"""Import reusable state from a legacy University study-pack harness without copying caches."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from _common import sha256_file, utc_now

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {"__MACOSX", ".git", ".venv", "venv", "__pycache__"}


def _copy_tree(source: Path, destination: Path, *, include_generated: bool) -> list[str]:
    copied: list[str] = []
    for path in source.rglob("*"):
        rel = path.relative_to(source)
        if any(part in EXCLUDED_DIRS or part.startswith("._") for part in rel.parts):
            continue
        if path.name == ".DS_Store" or path.name.startswith("._"):
            continue
        if not include_generated and rel.parts and rel.parts[0] == "output":
            if path.is_file() and path.name not in {"build_report.json", "validation_report.json", "source_manifest.json", "render_report.json"}:
                continue
        target = destination / rel
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copied.append(str(rel))
    return copied


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy_root", type=Path)
    parser.add_argument("--destination", type=Path, default=ROOT)
    parser.add_argument("--include-generated", action="store_true")
    parser.add_argument("--force", action="store_true", help="Allow overwriting existing imported files")
    args = parser.parse_args()
    source = args.legacy_root.expanduser().resolve()
    destination = args.destination.expanduser().resolve()
    if not (source / "tools" / "course_intake.py").is_file():
        raise SystemExit(f"Not a recognized University harness: {source}")

    mapping = {
        "input": destination / "input",
        "tools": destination / "tools",
        ".claude": destination / ".claude",
        ".codex": destination / ".codex",
    }
    imported: list[str] = []
    for rel, dest in mapping.items():
        src = source / rel
        if not src.exists():
            continue
        if args.force and dest.exists():
            shutil.rmtree(dest)
        imported.extend(f"{rel}/{item}" for item in _copy_tree(src, dest, include_generated=args.include_generated))

    if args.include_generated and (source / "output").exists():
        out = destination / "output"
        if args.force and out.exists():
            shutil.rmtree(out)
        imported.extend(f"output/{item}" for item in _copy_tree(source / "output", out, include_generated=True))

    report = {
        "schema_version": "1.0",
        "migrated_at": utc_now(),
        "source_root": str(source),
        "destination_root": str(destination),
        "include_generated": args.include_generated,
        "imported_file_count": len(imported),
        "files": imported,
        "source_readme_sha256": sha256_file(source / "README.md") if (source / "README.md").is_file() else None,
        "next_actions": [
            "Run `python aion.py validate-package`.",
            "Run `python aion.py registry` and validate each course contract.",
            "Publish validated courses into an initialized learner workspace.",
        ],
    }
    report_path = destination / "migration-report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(report_path)
    print(f"Imported {len(imported)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
