#!/usr/bin/env python3
"""Export a concise Markdown progress report from workspace state."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from _common import load_json, require_workspace, utc_now


def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--workspace',required=True); ap.add_argument('--output',required=True); args=ap.parse_args(); ws=require_workspace(args.workspace)
    profile=load_json(ws/'profile/learner-profile.json'); progress=load_json(ws/'progress/progress.json'); reviews=load_json(ws/'reviews/review-queue.json'); misconceptions=load_json(ws/'misconceptions/misconception-log.json')
    counts=Counter(t.get('status','not-started') for t in progress.get('topics',{}).values()); active=[(tid,t) for tid,t in progress.get('topics',{}).items() if t.get('status') not in {'not-started','mastered'}]; due=[x for x in reviews.get('items',[]) if x.get('status')=='due']; unresolved=[x for x in misconceptions.get('items',[]) if x.get('status')!='resolved']
    lines=['# Learning Progress Report','',f"- Generated: {utc_now()}",f"- Learner: {profile.get('display_name') or profile.get('learner_id')}",f"- Active track: {progress.get('active_track_id') or 'none'}",f"- Exact next action: {progress.get('exact_next_action')}",'','## Topic status','', '| Status | Count |','|---|---:|']
    for k,v in counts.most_common(): lines.append(f'| {k} | {v} |')
    lines += ['','## Active topics','']
    for tid,t in active[:30]: lines.append(f"- `{tid}` — {t.get('status')} — highest evidence: {t.get('highest_evidence_stage')}")
    if not active: lines.append('- None')
    lines += ['','## Review and misconceptions','',f'- Due review items: {len(due)}',f'- Active/monitoring misconceptions: {len(unresolved)}','','## Evidence','',f"- Total evidence records: {len(progress.get('evidence',[]))}",'']
    out=Path(args.output).expanduser().resolve(); out.parent.mkdir(parents=True,exist_ok=True); out.write_text('\n'.join(lines),encoding='utf-8'); print(out); return 0

if __name__=='__main__': raise SystemExit(main())
