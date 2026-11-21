#!/usr/bin/env python3
"""CLI entrypoint for Syntea Courses Analysis pipeline."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.analyzer import generate_analytics
from pipeline.config import ensure_course_dirs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Syntea Courses Analysis pipeline.")
    parser.add_argument("--course", required=True, help="Course display name, e.g. 'Statistics - Probability and Descriptive Statistics'")
    parser.add_argument("--slug", required=True, help="Learning Hub course slug, e.g. 'statistics'")
    parser.add_argument("--code", default="", help="Course code, e.g. 'DLBDSSPDS01-01'")
    parser.add_argument("--phases", default="analyze", help="Comma-separated phases (analyze)")
    parser.add_argument("--dry-run", action="store_true", help="Print resolved paths without writing")
    args = parser.parse_args(argv)

    phases = [p.strip() for p in args.phases.split(",") if p.strip()]
    dirs = ensure_course_dirs(args.course)

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "course": args.course,
            "slug": args.slug,
            "code": args.code,
            "phases": phases,
            "course_dir": str(dirs["root"]),
            "raw_runs_count": len(list(dirs["raw_runs"].glob("*.json"))),
            "probes_count": len(list(dirs["rubric_probes"].glob("oe_probe_*.json"))),
        }, indent=2))
        return 0

    if "analyze" in phases:
        qb, ui, md = generate_analytics(args.course, args.slug, args.code)
        print(json.dumps({
            "status": "ok",
            "question_bank": str(qb),
            "unit_importance": str(ui),
            "report": str(md),
        }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
