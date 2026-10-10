#!/usr/bin/env python3
"""Manage adaptive spaced-review items in an KopfSprung workspace."""
from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timedelta, timezone

from _common import atomic_write_json, load_json, require_workspace, utc_now


def parse_now(value: str | None) -> datetime:
    if not value: return datetime.now(timezone.utc)
    return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc)


def grade_item(item: dict, quality: int, now: datetime) -> None:
    ease=float(item.get('ease',2.5)); reps=int(item.get('repetitions',0)); interval=float(item.get('interval_days',0))
    if quality < 3:
        reps=0; interval=1
    else:
        if reps==0: interval=1
        elif reps==1: interval=3
        else: interval=max(1,round(interval*ease))
        reps += 1
    ease=max(1.3, ease + (0.1 - (5-quality)*(0.08 + (5-quality)*0.02)))
    item.update({'ease':round(ease,3),'repetitions':reps,'interval_days':interval,'last_quality':quality,'last_reviewed_at':now.replace(microsecond=0).isoformat().replace('+00:00','Z'),'due_at':(now+timedelta(days=interval)).replace(microsecond=0).isoformat().replace('+00:00','Z'),'status':'scheduled'})


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--workspace',required=True); parser.add_argument('--now',help='Override current time (ISO-8601) for testing')
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('add'); p.add_argument('--topic-id',required=True); p.add_argument('--outcome-id'); p.add_argument('--prompt-type',default='free-recall'); p.add_argument('--cue',required=True); p.add_argument('--answer-reference'); p.add_argument('--due-in',type=float,default=1); p.add_argument('--tag',action='append')
    p=sub.add_parser('grade'); p.add_argument('--item-id',required=True); p.add_argument('--quality',required=True,type=int,choices=range(0,6))
    p=sub.add_parser('due'); p.add_argument('--limit',type=int,default=50)
    p=sub.add_parser('suspend'); p.add_argument('--item-id',required=True)
    args=parser.parse_args(); ws=require_workspace(args.workspace); now=parse_now(args.now); path=ws/'reviews/review-queue.json'; q=load_json(path); items=q.setdefault('items',[])
    if args.command=='add':
        iid=f'rv-{uuid.uuid4().hex[:12]}'; due=now+timedelta(days=args.due_in); items.append({'id':iid,'topic_id':args.topic_id,'outcome_id':args.outcome_id,'prompt_type':args.prompt_type,'cue':args.cue,'answer_reference':args.answer_reference,'due_at':due.replace(microsecond=0).isoformat().replace('+00:00','Z'),'interval_days':args.due_in,'ease':2.5,'repetitions':0,'last_quality':None,'status':'scheduled','tags':args.tag or []}); q['updated_at']=utc_now(); atomic_write_json(path,q); print(iid)
    elif args.command=='grade':
        item=next((x for x in items if x.get('id')==args.item_id),None)
        if not item: raise SystemExit(f'Unknown review item: {args.item_id}')
        grade_item(item,args.quality,now); q['updated_at']=utc_now(); atomic_write_json(path,q); print(json.dumps(item,indent=2))
    elif args.command=='due':
        due=[]
        for item in items:
            if item.get('status') in {'suspended','retired'}: continue
            dt=datetime.fromisoformat(item['due_at'].replace('Z','+00:00')).astimezone(timezone.utc)
            if dt<=now: due.append(item)
        due.sort(key=lambda x:x['due_at']); print(json.dumps(due[:args.limit],indent=2,ensure_ascii=False))
    elif args.command=='suspend':
        item=next((x for x in items if x.get('id')==args.item_id),None)
        if not item: raise SystemExit(f'Unknown review item: {args.item_id}')
        item['status']='suspended'; q['updated_at']=utc_now(); atomic_write_json(path,q); print(f'Suspended {args.item_id}')
    return 0

if __name__=='__main__': raise SystemExit(main())
