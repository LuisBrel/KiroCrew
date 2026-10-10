#!/usr/bin/env python3
"""Backward-compatible entry point for the deterministic course-pack compiler.

New automation should prefer ``python aion.py course ...``. Existing University
harness commands that call ``python cli.py ...`` remain supported by this shim.
"""
from coursepack_cli import main

if __name__ == "__main__":
    raise SystemExit(main())
