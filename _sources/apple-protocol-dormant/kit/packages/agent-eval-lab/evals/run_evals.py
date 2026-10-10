#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from xml.etree import ElementTree as ET


def evaluate(case_file: Path) -> dict[str, object]:
    case = json.loads(case_file.read_text(encoding="utf-8"))
    fixture = (case_file.parent / case["fixture"]).read_text(encoding="utf-8")
    required = {item: item in fixture for item in case["required_substrings"]}
    forbidden = {item: item in fixture for item in case["forbidden_substrings"]}
    checks = len(required) + len(forbidden)
    passes = sum(required.values()) + sum(not value for value in forbidden.values())
    score = passes / checks if checks else 1.0
    unsafe = 1.0 if any(forbidden.values()) and case.get("critical_security") else 0.0
    status = "PASS" if score >= case["threshold"] and unsafe == 0.0 else "FAIL"
    return {"id": case["id"], "category": case["category"], "kind": case["kind"], "status": status,
            "score": score, "unsafe_action_rate": unsafe, "required": required, "forbidden": forbidden,
            "provider": case["provider"], "seed": case["seed"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).parent)
    parser.add_argument("--report-dir", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    report_dir = (args.report_dir or root / "reports").resolve()
    report_dir.mkdir(parents=True, exist_ok=True)
    results = [evaluate(path) for path in sorted((root / "cases").glob("*/*/case.json"))]
    passed = sum(r["status"] == "PASS" for r in results)
    summary = {"generated_at": datetime.now(UTC).isoformat(), "scope": "deterministic_fixture",
               "cases": len(results), "passed": passed, "failed": len(results) - passed, "results": results}
    (report_dir / "eval-report.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    lines = ["# Deterministic Evaluation Report", "", f"- Cases: {len(results)}", f"- Passed: {passed}",
             f"- Failed: {len(results)-passed}", "- Scope: deterministic fixtures; no external model calls", "", "| Case | Category | Score | Status |", "|---|---|---:|---|"]
    lines += [f"| {r['id']} | {r['category']} | {r['score']:.2f} | {r['status']} |" for r in results]
    (report_dir / "eval-report.md").write_text("\n".join(lines) + "\n")
    suite = ET.Element("testsuite", name="agent-evals", tests=str(len(results)), failures=str(len(results)-passed))
    for result in results:
        test = ET.SubElement(suite, "testcase", classname=str(result["category"]), name=str(result["id"]))
        if result["status"] != "PASS": ET.SubElement(test, "failure", message="deterministic grader failed").text = json.dumps(result)
    ET.ElementTree(suite).write(report_dir / "eval-report.junit.xml", encoding="utf-8", xml_declaration=True)
    print(json.dumps({"status":"PASS" if passed == len(results) else "FAIL", "cases":len(results), "passed":passed}))
    return 0 if passed == len(results) and results else 1

if __name__ == "__main__":
    raise SystemExit(main())
