#!/usr/bin/env python3
"""Kept for older notes: the Math Analysis bank is built by the course-agnostic builder."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.build_course_bank import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["--course", "math-analysis", *sys.argv[1:]]))
