#!/usr/bin/env python3
"""Validate cross-file integrity of an initialized KopfSprung workspace."""
from __future__ import annotations
import argparse,json
from datetime import datetime
from pathlib import Path
from _common import load_json,require_workspace


def iso(value):
    if value is None: return True
    try: datetime.fromisoformat(str(value).replace('Z','+00:00')); return True
    except ValueError: return False


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--workspace',required=True); args=ap.parse_args(); ws=require_workspace(args.workspace); errors=[]; warnings=[]
    profile=load_json(ws/'profile/learner-profile.json'); progress=load_json(ws/'progress/progress.json'); reviews=load_json(ws/'reviews/review-queue.json'); misconceptions=load_json(ws/'misconceptions/misconception-log.json'); sources=load_json(ws/'sources/source-manifest.json'); config=load_json(ws/'configuration.json')
    learner_ids={x.get('learner_id') for x in [profile,progress,reviews,misconceptions,config] if x.get('learner_id') is not None}
    if len(learner_ids)>1: errors.append(f'learner_id mismatch: {sorted(learner_ids)}')
    topics=progress.get('topics',{}); evidence=progress.get('evidence',[]); evidence_ids=[e.get('id') for e in evidence]
    if len(evidence_ids)!=len(set(evidence_ids)): errors.append('duplicate evidence IDs')
    for e in evidence:
        if not e.get('id') or not e.get('topic_id'): errors.append(f'invalid evidence record: {e}')
        if e.get('topic_id') not in topics: warnings.append(f'evidence {e.get("id")} references topic absent from progress: {e.get("topic_id")}')
        if not iso(e.get('created_at')): errors.append(f'evidence {e.get("id")} has invalid created_at')
    known=set(evidence_ids)
    for tid,t in topics.items():
        missing=[x for x in t.get('evidence_ids',[]) if x not in known]
        if missing: errors.append(f'topic {tid} references missing evidence: {missing}')
        for key in ['last_practiced_at','next_review_at']:
            if not iso(t.get(key)): errors.append(f'topic {tid} has invalid {key}')
    review_ids=[]
    for r in reviews.get('items',[]):
        rid=r.get('id'); review_ids.append(rid)
        if not rid or not r.get('topic_id') or not r.get('cue'): errors.append(f'invalid review record: {r}')
        if not iso(r.get('due_at')): errors.append(f'review {rid} has invalid due_at')
        if r.get('topic_id') not in topics: warnings.append(f'review {rid} references topic absent from progress: {r.get("topic_id")}')
    if len(review_ids)!=len(set(review_ids)): errors.append('duplicate review IDs')
    mids=[m.get('id') for m in misconceptions.get('items',[])]
    if len(mids)!=len(set(mids)): errors.append('duplicate misconception IDs')
    source_ids=[s.get('id') for s in sources.get('sources',[])]
    if len(source_ids)!=len(set(source_ids)): errors.append('duplicate source IDs')
    for path in (ws/'curricula').glob('*.json'):
        try: c=json.loads(path.read_text(encoding='utf-8'))
        except Exception as exc: errors.append(f'invalid curriculum JSON {path.name}: {exc}'); continue
        tids=[t.get('id') for t in c.get('topics',[])]
        if len(tids)!=len(set(tids)): errors.append(f'{path.name}: duplicate topic IDs')
        tset=set(tids)
        for t in c.get('topics',[]):
            for edge in t.get('prerequisites',[]):
                if edge.get('topic_id') not in tset: warnings.append(f'{path.name}: prerequisite {edge.get("topic_id")} for {t.get("id")} is outside this curriculum')
    report={'workspace':str(ws),'errors':errors,'warnings':warnings,'counts':{'topics':len(topics),'evidence':len(evidence),'reviews':len(reviews.get('items',[])),'misconceptions':len(misconceptions.get('items',[])),'sources':len(sources.get('sources',[])),'curricula':len(list((ws/'curricula').glob('*.json')))}}
    print(json.dumps(report,indent=2,ensure_ascii=False)); return 1 if errors else 0
if __name__=='__main__': raise SystemExit(main())
