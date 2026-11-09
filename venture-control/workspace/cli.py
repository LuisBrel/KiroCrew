#!/usr/bin/env python3
"""Read-only workspace planning and coverage reports. Never invokes AWS or installs apps."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if __package__:
    from .coverage import CoverageError, assess
    from .layout import LayoutError, plan_layout
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from workspace.coverage import CoverageError, assess
    from workspace.layout import LayoutError, plan_layout

ROOT = Path(__file__).resolve().parent
MAX_INPUT_BYTES = 4 * 1024 * 1024


def read_json(path: Path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError('Input must be an existing regular JSON file, not a symlink')
    with path.open('rb') as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError('Input exceeds the bounded size')
    return json.loads(raw)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    coverage = commands.add_parser('coverage', help='Check submitted evidence; no live scan')
    coverage.add_argument('--inventory', type=Path, required=True)
    coverage.add_argument('--evidence', type=Path, required=True)
    coverage.add_argument('--max-age-hours', type=int, default=24)
    layout = commands.add_parser('layout', help='Preview grouping from a supplied host snapshot')
    layout.add_argument('--snapshot', type=Path, required=True)
    layout.add_argument('--registered', type=Path, required=True)
    layout.add_argument('--anchors', type=Path,
                        help='JSON map of layout key -> existing folder ID, as the setup page sends')
    layout.add_argument('--adoptions', type=Path)
    layout.add_argument('--mounts', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'coverage':
            result = assess(read_json(ROOT/'coverage.v1.json'), read_json(args.inventory),
                            read_json(args.evidence), max_age_hours=args.max_age_hours)
            code = 3 if result['status'] == 'blocked' else 0
        else:
            raw = read_json(args.registered)
            if not isinstance(raw, dict) or any(
                not isinstance(k, str) or not isinstance(v, list)
                or any(not isinstance(a, str) or not a for a in v)
                or len(set(v)) != len(v) for k, v in raw.items()
            ):
                raise ValueError('Registration file must map app names to unique agent-name lists')
            result = plan_layout(read_json(args.snapshot), read_json(ROOT/'layout.v1.json'),
                                 registered={k:set(v) for k,v in raw.items()},
                                 anchors=read_json(args.anchors) if args.anchors else None,
                                 adoptions=read_json(args.adoptions) if args.adoptions else None,
                                 mounts=read_json(args.mounts) if args.mounts else None)
            result = {'status':'preview-only', 'input_authenticity':'not-verified-here',
                      'plan':result, 'write_authorized':False}
            code = 0
        print(json.dumps(result, indent=2, allow_nan=False))
        return code
    except (CoverageError, LayoutError, ValueError, OSError, RecursionError) as exc:
        print(json.dumps({'status':'blocked', 'error':str(exc), 'write_authorized':False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
