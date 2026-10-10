#!/usr/bin/env python3
"""Prepare a source-traceable task packet for an explicitly selected application repo."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'packages/apple-agents-core/src'))
from apple_agents_core.task_packet import prepare, write_packet
from apple_agents_core.errors import AgentSystemError


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--role',required=True)
    p.add_argument('--profile',required=True)
    p.add_argument('--task',required=True)
    p.add_argument('--owned-path',action='append',required=True)
    p.add_argument('--criterion',action='append',required=True)
    p.add_argument('--output',type=Path,help='Optional new file; never overwritten. Omit to preview full packet on stdout.')
    a=p.parse_args()
    try:
        packet=prepare(ROOT,a.repo,a.role,a.profile,a.task,a.owned_path,a.criterion)
        if a.output:
            write_packet(a.output,packet)
            print(json.dumps({'status':'PREPARED_NOT_EXECUTED','output':str(a.output),'packet_sha256':packet['packet_sha256'],'skills':packet['context']['skill_ids'],'repo':packet['repo_root'],'permissions_granted':[]},indent=2))
        else:
            print(json.dumps(packet,indent=2,ensure_ascii=False))
        return 0
    except (OSError,ValueError,RuntimeError,AgentSystemError) as error:
        print(str(error),file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
