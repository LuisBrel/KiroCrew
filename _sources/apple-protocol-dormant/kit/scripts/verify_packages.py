#!/usr/bin/env python3
"""Verify the canonical source archive without executing or extracting its files."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from safe_archive import verify


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', nargs='+', type=Path)
    args = parser.parse_args()
    results = []
    try:
        for archive in args.archives:
            results.append({'archive': str(archive), **verify(archive)})
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error': str(error), 'results': results}))
        return 1
    print(json.dumps({'status': 'PASS', 'scope': 'source_archive_integrity_only', 'results': results}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
