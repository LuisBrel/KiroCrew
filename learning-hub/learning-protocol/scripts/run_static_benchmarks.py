#!/usr/bin/env python3
"""Validate benchmark case structure and skill trigger coverage (not an LLM quality score)."""
from __future__ import annotations
import argparse,json
from collections import Counter
from pathlib import Path


def main() -> int:
    root=Path(__file__).resolve().parents[1]; ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--cases',default=str(root/'benchmarks/cases.jsonl')); args=ap.parse_args(); path=Path(args.cases); cases=[]; errors=[]
    for n,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
        if not line.strip(): continue
        try: c=json.loads(line)
        except Exception as exc: errors.append(f'line {n}: invalid JSON: {exc}'); continue
        for k in ['id','category','prompt','expected_skills','rubric']:
            if k not in c: errors.append(f'line {n}: missing {k}')
        cases.append(c)
    ids=[c.get('id') for c in cases]
    if len(ids)!=len(set(ids)): errors.append('duplicate case IDs')
    skills={p.parent.name for p in (root/'skills').glob('*/SKILL.md')}
    for c in cases:
        for s in c.get('expected_skills',[]):
            if s not in skills: errors.append(f'{c.get("id")}: unknown expected skill {s}')
    print(json.dumps({'cases':len(cases),'categories':Counter(c.get('category') for c in cases),'errors':errors},indent=2,default=dict)); return 1 if errors else 0

if __name__=='__main__': raise SystemExit(main())
