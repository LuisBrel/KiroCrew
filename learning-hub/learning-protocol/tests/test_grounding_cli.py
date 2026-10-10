"""grounding_cli writes course contracts and reports with LF line endings on every OS."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_init_apply_writes_lf_json_on_every_os(tmp_path):
    # Text mode turned every newline into CRLF on Windows, so applying a ledger rewrote a whole
    # LF course contract with Windows line endings, and its bytes hashed differently per OS.
    contract = tmp_path / "course.json"
    contract.write_bytes(b'{"units": [{"summary": "Text."}]}\n')
    run = subprocess.run([sys.executable, "-B", str(ROOT / "tools/grounding_cli.py"), "init", str(contract), "--apply"],
                         cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stdout + run.stderr
    raw = contract.read_bytes()
    assert b"\r\n" not in raw and raw.endswith(b"}\n")
    assert json.loads(raw)["grounding"]["coverage_claim"] == "partial"


def test_audit_report_is_written_with_lf(tmp_path):
    contract = tmp_path / "course.json"
    contract.write_bytes(b'{"units": [{"summary": "Text."}]}\n')
    report = tmp_path / "report.json"
    run = subprocess.run([sys.executable, "-B", str(ROOT / "tools/grounding_cli.py"), "audit", str(contract),
                          "--output", str(report)], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stdout + run.stderr
    assert b"\r\n" not in report.read_bytes()
