#!/usr/bin/env python3
"""Inspect configured course inputs, generated artifacts, and optional workspace publication state."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from _common import load_json

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    workspace = Path(args.workspace).expanduser().resolve() if args.workspace else None

    records = []
    input_root = ROOT / "input"
    for course_dir in sorted(p for p in input_root.iterdir() if p.is_dir()) if input_root.exists() else []:
        slug = course_dir.name
        package_path = course_dir / "study_package.json"
        project_path = course_dir / "COURSE_PROJECT.md"
        output = ROOT / "output" / slug
        docx = sorted(p.name for p in output.glob("*.docx")) if output.exists() else []
        package = load_json(package_path) if package_path.is_file() else {}
        published = workspace / "courses" / slug / "course-manifest.json" if workspace else None
        records.append({
            "slug": slug,
            "course_name": package.get("meta", {}).get("course_name", slug.replace("_", " ").title()),
            "course_type": package.get("meta", {}).get("course_type"),
            "course_project": project_path.is_file(),
            "content_contract": package_path.is_file(),
            "units": len(package.get("units", [])),
            "sections": sum(len(unit.get("sections", [])) for unit in package.get("units", [])),
            "built_documents": docx,
            "validated": (output / "assets" / "validation_report.json").is_file(),
            "published": bool(published and published.is_file()),
        })
    if args.json:
        print(json.dumps(records, indent=2, ensure_ascii=False))
        return 0
    if not records:
        print("No courses found under input/.")
        return 1
    columns = ("slug", "course_type", "units", "sections", "content_contract", "validated", "published")
    widths = {col: max(len(col), *(len(str(row[col])) for row in records)) for col in columns}
    print("  ".join(col.ljust(widths[col]) for col in columns))
    print("  ".join("-" * widths[col] for col in columns))
    for row in records:
        print("  ".join(str(row[col]).ljust(widths[col]) for col in columns))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
