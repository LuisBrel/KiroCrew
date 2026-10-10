#!/usr/bin/env python3
"""Create and inspect compact session receipts without fabricating learning evidence."""
from __future__ import annotations
import argparse,json,re,uuid
from pathlib import Path
from _common import atomic_write_json,load_json,require_workspace,utc_now


def slug(text):
    v=re.sub(r'[^a-z0-9]+','-',text.lower()).strip('-'); return v[:48] or 'session'


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--workspace',required=True); sub=ap.add_subparsers(dest='command',required=True)
    p=sub.add_parser('record'); p.add_argument('--objective',required=True); p.add_argument('--completed',action='append'); p.add_argument('--evidence-id',action='append'); p.add_argument('--weak-spot',action='append'); p.add_argument('--next-action',required=True); p.add_argument('--next-review'); p.add_argument('--notes')
    p=sub.add_parser('latest')
    args=ap.parse_args(); ws=require_workspace(args.workspace); sessions=ws/'sessions'; sessions.mkdir(parents=True,exist_ok=True)
    if args.command=='record':
        now=utc_now(); sid=f'{now[:10]}-{slug(args.objective)}-{uuid.uuid4().hex[:6]}'; receipt={'schema_version':'1.0','session_id':sid,'learner_id':load_json(ws/'profile/learner-profile.json').get('learner_id'),'started_at':None,'ended_at':now,'objective':args.objective,'completed':args.completed or [],'evidence_ids':args.evidence_id or [],'weak_spots':args.weak_spot or [],'exact_next_action':args.next_action,'next_review_at':args.next_review,'notes':args.notes or ''}
        path=sessions/f'{sid}.json'; atomic_write_json(path,receipt,backup=False)
        md=['# Session Receipt','',f'- Session: `{sid}`',f'- Ended: {now}',f'- Objective: {args.objective}','','## Completed']+[f'- {x}' for x in receipt['completed'] or ['No completion claim recorded.']]+['','## Evidence']+[f'- `{x}`' for x in receipt['evidence_ids'] or ['No evidence ID recorded.']]+['','## Weak spots']+[f'- {x}' for x in receipt['weak_spots'] or ['None recorded.']]+['',f'## Exact next action\n\n{args.next_action}','',f'- Next review: {args.next_review or "not scheduled"}']
        (sessions/f'{sid}.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
        prog_path=ws/'progress/progress.json'; progress=load_json(prog_path); progress['exact_next_action']=args.next_action; progress['updated_at']=now; atomic_write_json(prog_path,progress)
        print(json.dumps({'session_id':sid,'json':str(path),'markdown':str(sessions/f'{sid}.md')},indent=2)); return 0
    items=sorted(sessions.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    if not items: print('{}'); return 0
    print(items[0].read_text(encoding='utf-8'),end=''); return 0
if __name__=='__main__': raise SystemExit(main())
