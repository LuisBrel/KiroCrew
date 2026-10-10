#!/usr/bin/env python3
"""Run package validation, portability checks, unit tests, and static benchmark validation."""
from __future__ import annotations
import subprocess,sys
import shutil
from pathlib import Path


def run(cmd, cwd):
    print('+',' '.join(map(str,cmd))); return subprocess.run(cmd,cwd=cwd).returncode


def clean_generated_residue(root: Path) -> None:
    """Remove only rebuildable macOS/Python residue; never touch course output."""
    for path in sorted(root.rglob('*'), key=lambda item: len(item.parts), reverse=True):
        if path.is_file() and (path.name == '.DS_Store' or path.suffix == '.pyc'):
            path.unlink()
        elif path.is_dir() and path.name in {'__pycache__', '.pytest_cache'}:
            shutil.rmtree(path)

def main():
    root=Path(__file__).resolve().parents[1]
    clean_generated_residue(root)
    commands=[
        [sys.executable,'scripts/validate_package.py'],
        [sys.executable,'scripts/run_portability_checks.py'],
        [sys.executable,'scripts/audit_courses.py'],
        [sys.executable,'-m','unittest','discover','-s','tests','-v'],
        [sys.executable,'scripts/run_static_benchmarks.py'],
    ]
    for cmd in commands:
        rc=run(cmd,root)
        if rc:
            clean_generated_residue(root)
            return rc
    clean_generated_residue(root)
    print('All smoke tests passed.'); return 0
if __name__=='__main__': raise SystemExit(main())
