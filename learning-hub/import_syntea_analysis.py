#!/usr/bin/env python3
"""Import a Syntea Courses Analysis directory into Learning Hub (idempotent, offline)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

import syntea_import


DEFAULT_COURSE_NAMES = {
    "statistics": "Statistics - Probability and Descriptive Statistics",
    "python": "Introduction to Programming with Python",
    "oop-functional-python": "Object Oriented and Functional Programming with Python",
    "cloud-computing": "Cloud Computing",
    "math-analysis": "Mathematics - Analysis",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="", help="Path to Courses Analysis/<Course Name> directory (defaults to syntea-research/Courses Analysis/<Course Name>)")
    parser.add_argument("--course", required=True, help="Learning Hub course slug (e.g. statistics or python)")
    parser.add_argument("--skip-materials", action="store_true", help="Do not sync PDFs into learning-protocol/input")
    parser.add_argument("--run-factory", action="store_true", help="Run aion course intake after syncing materials")
    parser.add_argument("--dry-run", action="store_true", help="Validate without writing")
    parser.add_argument("--json", action="store_true", help="Print JSON summary")
    args = parser.parse_args(argv)

    source_arg = args.source.strip()
    if source_arg:
        source_path = Path(source_arg).expanduser().resolve()
    else:
        cname = DEFAULT_COURSE_NAMES.get(args.course, args.course)
        source_path = (ROOT / "syntea-research" / "Courses Analysis" / cname).resolve()

    try:
        result = syntea_import.import_course_analysis(
            source_path,
            args.course,
            ROOT,
            sync_materials=not args.skip_materials,
            trigger_factory=args.run_factory,
            dry_run=args.dry_run,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}) if args.json else f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Imported {args.course}: {result['store']} | materials={result['materials']}")
    if result.get("factory") and result["factory"]["returncode"] != 0:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
