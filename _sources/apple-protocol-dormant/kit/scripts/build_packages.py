#!/usr/bin/env python3
"""Build one canonical apple-protocol-dormant source ZIP without overwriting prior output.

The legacy eight-component format is retired; historical receipts remain intact.
This command verifies archive integrity, not runtime or production readiness.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from safe_archive import build

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    try:
        report = build(ROOT, args.output)
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error': str(error)}))
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
