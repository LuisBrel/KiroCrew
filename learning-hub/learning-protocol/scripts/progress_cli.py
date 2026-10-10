#!/usr/bin/env python3
"""Read and update KopfSprung progress with validated evidence transitions."""
from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from _common import atomic_write_json, load_json, require_workspace, utc_now

STATUSES = ['not-started','diagnosing','learning','guided-practice','independent-practice','transfer-ready','mastered-pending-retention','mastered','remediation']
STAGES = ['none','recognition','recall','explanation','guided-execution','independent-execution','transfer','delayed-retention']
RESULTS = ['pass','partial','fail','not-scored']

ALLOWED = {
    'not-started': {'diagnosing','learning'},
    'diagnosing': {'learning','guided-practice','independent-practice','remediation'},
    'learning': {'guided-practice','remediation'},
    'guided-practice': {'independent-practice','remediation'},
    'independent-practice': {'transfer-ready','remediation'},
    'transfer-ready': {'mastered-pending-retention','remediation','independent-practice'},
    'mastered-pending-retention': {'mastered','remediation','independent-practice'},
    'mastered': {'remediation','independent-practice'},
    'remediation': {'learning','guided-practice','independent-practice'},
}


def ensure_topic(progress: dict, topic_id: str) -> dict:
    topics = progress.setdefault('topics', {})
    return topics.setdefault(topic_id, {
        'status':'not-started','highest_evidence_stage':'none','evidence_ids':[],
        'confidence':None,'last_practiced_at':None,'next_review_at':None,
        'review_required':False,'active_misconception_ids':[],'notes':''
    })


def stage_rank(stage: str) -> int:
    return STAGES.index(stage)


def has_pass(progress: dict, topic_id: str, minimum_stage: str, confirmed_only: bool = False) -> bool:
    min_rank = stage_rank(minimum_stage)
    return any(e.get('topic_id') == topic_id and e.get('result') == 'pass'
               and stage_rank(e.get('stage','none')) >= min_rank
               and (not confirmed_only or e.get('confirmed') is True)
               for e in progress.get('evidence', []))


def cmd_summary(ws: Path, args) -> int:
    p = load_json(ws/'progress/progress.json')
    counts = {s:0 for s in STATUSES}
    for t in p.get('topics',{}).values(): counts[t.get('status','not-started')] = counts.get(t.get('status','not-started'),0)+1
    print(json.dumps({'learner_id':p.get('learner_id'),'active_track_id':p.get('active_track_id'),'topic_counts':{k:v for k,v in counts.items() if v},'evidence_count':len(p.get('evidence',[])),'exact_next_action':p.get('exact_next_action'),'updated_at':p.get('updated_at')},indent=2))
    return 0


def check_status_change(progress: dict, topic_id: str, old: str, new: str, *, force: bool) -> None:
    """The single gate for a topic status change: adjacency plus the evidence each
    retention status requires.

    Both entry points must use it. add-topic previously wrote any STATUSES value
    straight into the record, so `--status mastered` fabricated mastery with no
    evidence at all while transition enforced the gate.
    """
    if new == old:
        return
    if new not in ALLOWED.get(old, set()) and not force:
        raise SystemExit(f'Invalid transition {old} -> {new}. Use --force only for audited migration.')
    if new == 'transfer-ready' and not has_pass(progress, topic_id, 'independent-execution', confirmed_only=True) and not force:
        raise SystemExit('transfer-ready requires user-CONFIRMED passing independent-execution evidence (unconfirmed model proposals do not count)')
    if new == 'mastered-pending-retention' and not has_pass(progress, topic_id, 'transfer', confirmed_only=True) and not force:
        raise SystemExit('mastered-pending-retention requires user-CONFIRMED passing transfer evidence')
    if new == 'mastered' and not has_pass(progress, topic_id, 'delayed-retention', confirmed_only=True) and not force:
        raise SystemExit('mastered requires user-CONFIRMED passing delayed-retention evidence')


def cmd_add_topic(ws: Path, args) -> int:
    path=ws/'progress/progress.json'; p=load_json(path); topic=ensure_topic(p,args.topic_id)
    if args.status:
        # add-topic used to write any STATUSES value directly, so
        # `--status mastered` fabricated mastery with no evidence at all: the tree's
        # only mastery gate lives in transition (with --force for an audited
        # migration). Route the status change through the same gate.
        check_status_change(p,args.topic_id,topic.get('status','not-started'),args.status,force=False)
        topic['status']=args.status
    if args.notes: topic['notes']=args.notes
    p['updated_at']=utc_now(); atomic_write_json(path,p); print(f'Upserted {args.topic_id}: {topic["status"]}'); return 0


def cmd_evidence(ws: Path, args) -> int:
    path=ws/'progress/progress.json'; p=load_json(path); topic=ensure_topic(p,args.topic_id)
    eid=args.evidence_id or f'ev-{uuid.uuid4().hex[:12]}'
    if any(e.get('id')==eid for e in p.get('evidence',[])): raise SystemExit(f'Duplicate evidence ID: {eid}')
    ev={'id':eid,'topic_id':args.topic_id,'stage':args.stage,'created_at':utc_now(),'result':args.result,'score':args.score,'confidence':args.confidence,'support_used':args.support or [],'artifact_path':args.artifact,'notes':args.notes or '','source_version':args.source_version,'confirmed':bool(args.confirmed)}
    p.setdefault('evidence',[]).append(ev); topic.setdefault('evidence_ids',[]).append(eid); topic['last_practiced_at']=ev['created_at']
    if args.confidence is not None: topic['confidence']=args.confidence
    if args.result=='pass' and stage_rank(args.stage)>stage_rank(topic.get('highest_evidence_stage','none')): topic['highest_evidence_stage']=args.stage
    p['updated_at']=utc_now(); atomic_write_json(path,p); print(eid); return 0


def cmd_transition(ws: Path, args) -> int:
    path=ws/'progress/progress.json'; p=load_json(path); topic=ensure_topic(p,args.topic_id); old=topic['status']; new=args.status
    if new==old: print(f'No change: {args.topic_id} already {new}'); return 0
    check_status_change(p,args.topic_id,old,new,force=args.force)
    topic['status']=new
    # A forced change is recorded as such: a later reader must be able to tell an
    # audited migration from an evidence-backed status.
    if args.force: topic['status_provenance']='operator-forced'
    p['updated_at']=utc_now(); atomic_write_json(path,p); print(f'{args.topic_id}: {old} -> {new}'); return 0


def cmd_set_next(ws: Path,args) -> int:
    path=ws/'progress/progress.json'; p=load_json(path); p['exact_next_action']=args.action; p['updated_at']=utc_now(); atomic_write_json(path,p); print('Updated exact next action.'); return 0


def cmd_topic(ws: Path,args) -> int:
    p=load_json(ws/'progress/progress.json'); topic=p.get('topics',{}).get(args.topic_id)
    if not topic: raise SystemExit(f'Unknown topic: {args.topic_id}')
    evidence=[e for e in p.get('evidence',[]) if e.get('topic_id')==args.topic_id]
    print(json.dumps({'topic_id':args.topic_id,'progress':topic,'evidence':evidence},indent=2,ensure_ascii=False)); return 0


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--workspace',required=True)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('summary')
    p=sub.add_parser('add-topic'); p.add_argument('--topic-id',required=True); p.add_argument('--status',choices=STATUSES); p.add_argument('--notes')
    p=sub.add_parser('evidence'); p.add_argument('--topic-id',required=True); p.add_argument('--stage',required=True,choices=STAGES[1:]); p.add_argument('--result',required=True,choices=RESULTS); p.add_argument('--score',type=float); p.add_argument('--confidence',type=float,choices=None); p.add_argument('--artifact'); p.add_argument('--notes'); p.add_argument('--source-version'); p.add_argument('--support',action='append'); p.add_argument('--evidence-id'); p.add_argument('--confirmed',action='store_true',help='User asserts this evidence was personally verified (only confirmed evidence unlocks mastery gates)')
    p=sub.add_parser('transition'); p.add_argument('--topic-id',required=True); p.add_argument('--status',required=True,choices=STATUSES); p.add_argument('--force',action='store_true')
    p=sub.add_parser('set-next'); p.add_argument('--action',required=True)
    p=sub.add_parser('topic'); p.add_argument('--topic-id',required=True)
    args=parser.parse_args(); ws=require_workspace(args.workspace)
    if getattr(args,'confidence',None) is not None and not 0<=args.confidence<=1: raise SystemExit('--confidence must be between 0 and 1')
    return globals()[f'cmd_{args.command.replace("-","_")}'](ws,args)

if __name__=='__main__': raise SystemExit(main())
