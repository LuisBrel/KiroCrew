"""The validator CLI on a host without matplotlib: a full run, never a traceback (finding G5).

matplotlib is imported only to draw. A missing third-party library the validator does need is
reported as one NOT CHECKED line with exit 4 (learning-hub/skills/course-factory/SKILL.md).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOT_CHECKED_NUMPY = "NOT CHECKED: numpy is not installed (pip install -r learning-hub/requirements.txt)"


def _package(tmp_path: Path) -> Path:
    from tools.enrich_unified_courses import universalize
    from tests.test_comprehensive_unified_standard import sample
    package = universalize(sample(), "sample")
    assert package.get("content_profile") == "unified-visual-v1"   # reaches tools.visual_assets
    path = tmp_path / "study_package.json"
    path.write_text(json.dumps(package), encoding="utf-8")
    return path


def _validator(package: Path, *blocked: str) -> subprocess.CompletedProcess:
    """Run tools/validate_study_package.py as __main__ with the named modules made unimportable."""
    code = ("import runpy, sys\n"
            f"for name in {list(blocked)!r}: sys.modules[name] = None\n"
            f"sys.argv = ['validate_study_package.py', {str(package)!r}]\n"
            "runpy.run_path('tools/validate_study_package.py', run_name='__main__')\n")
    return subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", timeout=120)


def test_validator_runs_in_full_when_matplotlib_is_missing(tmp_path):
    from tools.validate_study_package import validate
    package = _package(tmp_path)
    expected = json.loads(json.dumps(validate(json.loads(package.read_text(encoding="utf-8"))), ensure_ascii=False))
    run = _validator(package, "matplotlib")
    assert "Traceback" not in run.stderr, run.stderr
    # Every check ran: the report is the one an unblocked in-process run gives, and so is the verdict.
    assert json.loads(run.stdout) == expected
    assert run.returncode == (0 if expected["valid"] else 1), run.stderr


def test_validator_says_not_checked_and_exits_4_when_a_library_it_needs_is_missing(tmp_path):
    run = _validator(_package(tmp_path), "numpy")
    assert run.returncode == 4, run.stdout[-2000:] + run.stderr
    assert run.stderr.strip() == NOT_CHECKED_NUMPY
    assert run.stdout == ""
