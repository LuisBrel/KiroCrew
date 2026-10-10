#!/usr/bin/env python3
"""Bounded task checkpointing. Does not call a model, self-edit, retry automatically or authorize release."""
from __future__ import annotations
import argparse,fnmatch,hashlib,json,os,re
from datetime import datetime,timezone
from pathlib import Path
from kitlib import KIT_ROOT,files,sha,tree_digest,load,write_json,now,within,no_symlink_ancestors,file_fingerprint
PROFILES={'kit','tools','core','simulator-build','simulator-test'}
FAILURE_LINE=re.compile(r'error|fail|assert|exception|traceback|fatal|timed? ?out',re.I)
PATH_TOKEN=re.compile(r'(?:[A-Za-z]:)?(?:[\\/][^\s:\'"()\[\]]+)+')
VOLATILE=re.compile(r'0x[0-9a-fA-F]+|\b[0-9a-fA-F]{12,}\b|\d+(?:\.\d+)?')
def failure_signature(text):
    """What failed, without what varies per run: error lines with paths cut to their
    basename and times, counts, line numbers and ids folded, so one failure repeated
    across attempts fingerprints the same even though each run writes a new log."""
    lines=set()
    for line in text.splitlines():
        if FAILURE_LINE.search(line):
            s=PATH_TOKEN.sub(lambda m:re.split(r'[\\/]',m.group(0))[-1],line.strip())
            lines.add(VOLATILE.sub('#',s))
    return sorted(lines)[:200]
def manifest(root):return {p.relative_to(root).as_posix():file_fingerprint(p) for p in files(root)}
def task_path(repo,tid):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',tid):raise ValueError('Invalid task ID')
    p=repo/'.local/tasks'/(tid+'.json');no_symlink_ancestors(p);return p

def init(repo,tid,objective,paths,checks,gates=(),max_attempts=3):
    repo=repo.resolve();p=task_path(repo,tid)
    if p.exists():raise ValueError('Task already exists; resume it rather than resetting its budget')
    if not objective.strip() or not paths or not checks or set(checks)-PROFILES:raise ValueError('Objective, allowed paths and valid check profiles required')
    if not 1<=max_attempts<=3:raise ValueError('Budget must be 1..3 attempts')
    if any(Path(x).is_absolute() or '..' in Path(x).parts for x in paths):raise ValueError('Allowed paths must stay inside repository')
    known={g['id'] for g in load(KIT_ROOT/'compliance/release-gates.json')['gates']}
    if set(gates)-known:raise ValueError('Unknown gate IDs')
    d={'schema_version':1,'id':tid,'repo_root':str(repo),'objective':objective,'allowed_paths':paths,'required_checks':checks,'gate_ids':list(gates),'max_attempts':max_attempts,'state':'active','created_at':now(),'baseline_files':manifest(repo),'attempts':[],'approval':'independent_review_required'}
    write_json(p,d);return d

def record(repo,tid,receipts,summary):
    repo=repo.resolve();p=task_path(repo,tid);lock=p.with_suffix('.lock')
    lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        d=load(p)
        if d['repo_root']!=str(repo):raise ValueError('Task repository mismatch')
        if d['state']!='active':raise ValueError('Task is not active; review blocker instead of resetting budget')
        if not summary.strip():raise ValueError('A concrete attempt summary is required')
        current=manifest(repo);before=d['baseline_files']
        changed=[x for x in set(current)|set(before) if current.get(x)!=before.get(x)]
        illegal=[x for x in changed if not any(fnmatch.fnmatch(x,pat) for pat in d['allowed_paths'])]
        if illegal:
            d['state']='blocked_scope';d['blocker_files']=sorted(illegal);write_json(p,d);return d
        digest=tree_digest(repo);seen={};ids=[]
        for rel in receipts:
            q=within(repo,rel);r=load(q)
            if r['repo_root']!=str(repo) or r.get('tree_sha256_after')!=digest or not r.get('tree_unchanged'):raise ValueError('Stale, mutated or wrong-repository receipt')
            start=datetime.fromisoformat(r.get('started_at',''))
            created=datetime.fromisoformat(d['created_at'])
            if start.tzinfo is None or created.tzinfo is None or start<created or start>datetime.now(timezone.utc):raise ValueError('Receipt timestamp is stale, naive or future-dated')
            if r.get('schema_version',1)>=2:
                if r.get('kit_tree_sha256_after')!=tree_digest(KIT_ROOT):raise ValueError('Kit changed after check receipt')
                if r['profile'] in {'core','tools','simulator-test'} and r.get('status')=='passed' and not r.get('verification',{}).get('tests_verified'):raise ValueError('Passing test receipt lacks nonempty test evidence')
            lp=within(repo,r['log_path'])
            if sha(lp)!=r['log_sha256']:raise ValueError('Receipt log hash mismatch')
            if r['profile'] in seen:raise ValueError('Duplicate check profile')
            if r['receipt_id'] in [i for a in d['attempts'] for i in a['receipt_ids']]:raise ValueError('Receipt reuse not allowed')
            seen[r['profile']]=r;ids.append(r['receipt_id']);r['_signature']=failure_signature(lp.read_text(encoding='utf-8',errors='replace'))
        if set(seen)!=set(d['required_checks']):raise ValueError('Provide exactly the required check profiles')
        passed=all(r['status']=='passed' and r['exit_code']==0 for r in seen.values())
        # Fingerprint the failure, not the log: every run writes a fresh log (timestamps, paths),
        # so hashing log bytes made blocked_repeated_failure unreachable.
        fingerprint=hashlib.sha256(json.dumps(sorted((k,r['exit_code'],r['status'],bool(r.get('timed_out')),r['_signature']) for k,r in seen.items())).encode()).hexdigest()
        d['attempts'].append({'recorded_at':now(),'summary':summary,'passed':passed,'receipt_ids':ids,'receipt_paths':receipts,'failure_fingerprint':None if passed else fingerprint,'tree_sha256':digest})
        if passed:d['state']='ready_for_review'
        elif len(d['attempts'])>=2 and d['attempts'][-2]['failure_fingerprint']==fingerprint:d['state']='blocked_repeated_failure'
        elif len(d['attempts'])>=d['max_attempts']:d['state']='blocked_attempt_budget'
        write_json(p,d);return d
    finally:os.close(fd);lock.unlink(missing_ok=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=KIT_ROOT);sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('init');a.add_argument('task_id');a.add_argument('--objective',required=True);a.add_argument('--paths',nargs='+',required=True);a.add_argument('--checks',nargs='+',required=True);a.add_argument('--gates',nargs='*',default=[]);a.add_argument('--max-attempts',type=int,default=3)
    b=sub.add_parser('record');b.add_argument('task_id');b.add_argument('--receipts',nargs='+',required=True);b.add_argument('--summary',required=True)
    c=sub.add_parser('status');c.add_argument('task_id');args=p.parse_args()
    try:
        if args.cmd=='init':r=init(args.repo,args.task_id,args.objective,args.paths,args.checks,args.gates,args.max_attempts)
        elif args.cmd=='record':r=record(args.repo,args.task_id,args.receipts,args.summary)
        else:r=load(task_path(args.repo.resolve(),args.task_id))
        r={k:v for k,v in r.items() if k!='baseline_files'};print(json.dumps(r,indent=2))
    except (ValueError,OSError,KeyError) as e:p.exit(2,str(e)+'\n')
