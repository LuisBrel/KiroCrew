#!/usr/bin/env python3
"""Read-only consistency check for an explicitly selected app/task packet."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'packages/apple-agents-core/src'))
from apple_agents_core.file_safety import bounded_bytes
from apple_agents_core.task_packet import verify_packet
from apple_agents_core.errors import AgentSystemError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--packet', type=Path, required=True)
    args = parser.parse_args()
    try:
        path = args.packet.expanduser().absolute()
        packet = json.loads(bounded_bytes(path.parent, path.name, 2_000_000))
        result = verify_packet(ROOT, args.repo, packet)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AgentSystemError) as error:
        print(json.dumps({'status': 'BLOCKED', 'error': str(error)}))
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
