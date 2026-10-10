#!/usr/bin/env python3
"""Merge disjoint per-file qualification receipts into one exact receipt."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--output", default="reports/ALL_TEST_FILES.json")
    parser.add_argument("--transcript", default="reports/ALL_TEST_FILES.txt")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    expected = [p.relative_to(root).as_posix() for p in sorted((root / "tests").glob("test_*.py"))]
    parts = sorted((root / "reports").glob("TEST_PART_*.json"))
    records = []
    part_meta = []
    for part in parts:
        data = json.loads(part.read_text(encoding="utf-8"))
        if not data.get("complete") or not data.get("pass"):
            raise SystemExit(f"incomplete or failed part receipt: {part.name}")
        records.extend(data.get("records", []))
        part_meta.append({"path": part.relative_to(root).as_posix(), "range": data.get("range"), "tests": data.get("counts", {}).get("tests")})
    by_file: dict[str, dict] = {}
    duplicates = []
    for record in records:
        name = record["file"]
        if name in by_file:
            duplicates.append(name)
        by_file[name] = record
    missing = sorted(set(expected) - set(by_file))
    unexpected = sorted(set(by_file) - set(expected))
    ordered = [by_file[name] for name in expected if name in by_file]
    totals = {"tests": 0, "passed": 0, "failures": 0, "errors": 0, "skipped": 0}
    for record in ordered:
        for key in totals:
            totals[key] += int(record["counts"].get(key, 0))
    failed = [r["file"] for r in ordered if r.get("status") != "PASS"]
    passed = not missing and not unexpected and not duplicates and not failed and len(ordered) == len(expected)
    receipt = {
        "generated_at": time.time(),
        "root": str(root),
        "test_files": len(expected),
        "files_completed": len(ordered),
        "files_passed": len(ordered) - len(failed),
        "files_failed": len(failed),
        "missing_files": missing,
        "unexpected_files": unexpected,
        "duplicate_files": sorted(set(duplicates)),
        "failed_files": failed,
        "counts": totals,
        "pass": passed,
        "parts": part_meta,
        "records": ordered,
    }
    out = root / args.output
    out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    transcript = root / args.transcript
    lines = []
    for record in ordered:
        lines.extend([
            f"===== {record['file']} [{record['status']}] {record['seconds']}s =====",
            record.get("stdout_tail", ""),
            record.get("stderr_tail", ""),
            "",
        ])
    transcript.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({k: receipt[k] for k in ("test_files", "files_completed", "files_passed", "files_failed", "counts", "pass")}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
