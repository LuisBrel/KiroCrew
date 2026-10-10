#!/usr/bin/env python3
"""Run each pytest file in a fresh process and write an exact JSON receipt."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path


def _junit_counts(path: Path) -> dict[str, int]:
    root = ET.parse(path).getroot()
    # pytest may emit <testsuites><testsuite .../></testsuites> or a single suite.
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    keys = ("tests", "failures", "errors", "skipped")
    out = {key: 0 for key in keys}
    for suite in suites:
        for key in keys:
            out[key] += int(suite.attrib.get(key, 0))
    out["passed"] = out["tests"] - out["failures"] - out["errors"] - out["skipped"]
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--output", default="reports/ALL_TEST_FILES.json")
    parser.add_argument("--transcript", default="reports/ALL_TEST_FILES.txt")
    parser.add_argument("--timeout-seconds", type=int, default=180)
    parser.add_argument("--start-index", type=int, default=1, help="1-based inclusive file index")
    parser.add_argument("--end-index", type=int, help="1-based inclusive file index")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    output = (root / args.output).resolve() if not Path(args.output).is_absolute() else Path(args.output)
    transcript = (root / args.transcript).resolve() if not Path(args.transcript).is_absolute() else Path(args.transcript)
    output.parent.mkdir(parents=True, exist_ok=True)
    transcript.parent.mkdir(parents=True, exist_ok=True)
    tmp = root / ".qualification-junit"
    tmp.mkdir(exist_ok=True)
    all_test_files = sorted((root / "tests").glob("test_*.py"))
    start = max(1, args.start_index)
    end = args.end_index or len(all_test_files)
    if start > end or end > len(all_test_files):
        raise SystemExit(f"invalid range {start}..{end}; repository has {len(all_test_files)} test files")
    test_files = all_test_files[start - 1:end]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root) + os.pathsep + env.get("PYTHONPATH", "")
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    records = []
    started = time.time()
    total = {"tests": 0, "passed": 0, "failures": 0, "errors": 0, "skipped": 0}
    lines = []

    def write_partial(*, complete: bool) -> None:
        failed_files = [r["file"] for r in records if r["status"] != "PASS"]
        receipt = {
            "generated_at": time.time(),
            "python": sys.executable,
            "root": str(root),
            "repository_test_files": len(all_test_files),
            "range": {"start_index": start, "end_index": end},
            "test_files": len(test_files),
            "files_completed": len(records),
            "files_passed": len(records) - len(failed_files),
            "files_failed": len(failed_files),
            "failed_files": failed_files,
            "counts": dict(total),
            "seconds": round(time.time() - started, 3),
            "complete": complete,
            "pass": complete and not failed_files and len(records) == len(test_files),
            "records": records,
        }
        output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        transcript.write_text("\n".join(lines), encoding="utf-8")

    write_partial(complete=False)

    for index, test_file in enumerate(test_files, 1):
        rel = test_file.relative_to(root).as_posix()
        junit = tmp / (test_file.stem + ".xml")
        cmd = [sys.executable, "-m", "pytest", "-q", rel, f"--junitxml={junit}"]
        absolute_index = start + index - 1
        print(f"[{absolute_index:02d}/{len(all_test_files):02d}] {rel}", flush=True)
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=root, env=env, text=True, capture_output=True, timeout=args.timeout_seconds)
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            proc = None
            timed_out = True
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
        seconds = round(time.time() - t0, 3)
        if proc is not None:
            stdout, stderr, returncode = proc.stdout, proc.stderr, proc.returncode
        else:
            returncode = 124
        counts = {"tests": 0, "passed": 0, "failures": 0, "errors": 1, "skipped": 0}
        if junit.exists():
            try:
                counts = _junit_counts(junit)
            except Exception as exc:  # keep failure visible in receipt
                stderr += f"\nUnable to parse JUnit receipt: {type(exc).__name__}: {exc}\n"
        status = "PASS" if returncode == 0 and counts["failures"] == 0 and counts["errors"] == 0 else "FAIL"
        record = {
            "file": rel,
            "status": status,
            "returncode": returncode,
            "timed_out": timed_out,
            "seconds": seconds,
            "counts": counts,
            "stdout_tail": stdout[-8000:],
            "stderr_tail": stderr[-8000:],
        }
        records.append(record)
        for key in total:
            total[key] += counts[key]
        lines.extend([f"===== {rel} [{status}] {seconds}s =====", stdout, stderr, ""])
        print(f"    {status}: {counts}", flush=True)
        write_partial(complete=False)

    try:
        for p in tmp.glob("*.xml"):
            p.unlink()
        tmp.rmdir()
    except OSError:
        pass

    write_partial(complete=True)
    receipt = json.loads(output.read_text(encoding="utf-8"))
    print(json.dumps({k: receipt[k] for k in ("test_files", "files_passed", "files_failed", "counts", "seconds", "pass")}, indent=2))
    return 0 if receipt["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
