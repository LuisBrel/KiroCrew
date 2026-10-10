#!/usr/bin/env python3
"""Validate review coverage/integrity, not aesthetics. Does not render, run Git or authenticate reviewers."""
from __future__ import annotations
import argparse,json,re,struct
from datetime import datetime,timezone
from pathlib import Path
from kitlib import KIT_ROOT,load,within,sha,tree_digest

MAX_IMAGE=40_000_000
MAX_RECORDING=200_000_000

def text(value,n=8):return isinstance(value,str) and len(value.strip())>=n and value.strip() not in {'OWNER_REQUIRED','TBD','TODO','UNSET'}
def recent(value,today):
    when=datetime.fromisoformat(value)
    if when.tzinfo is None:raise ValueError('Capture/review time must include timezone')
    age=(today-when.astimezone(timezone.utc)).total_seconds()
    if not 0<=age<=7*24*3600:raise ValueError('Stale or future capture/review')

def image_header(path):
    size=path.stat().st_size
    if not 33<=size<=MAX_IMAGE:raise ValueError('Screenshot size outside bounds')
    with path.open('rb') as f:header=f.read(24)
    # PNG is the deliberately narrow interchange format for this inspection tool.
    # Header checks do NOT decode all chunks or prove the image shows the claimed app.
    if header[:8]!=b'\x89PNG\r\n\x1a\n' or header[12:16]!=b'IHDR':raise ValueError('Screenshot must be PNG')
    width,height=struct.unpack('>II',header[16:24])
    if not 100<=width<=20000 or not 100<=height<=20000:raise ValueError('Screenshot dimensions implausible')

def validate(record,repo,commit,build,scope='task',root=KIT_ROOT,today=None):
    today=today or datetime.now(timezone.utc);bad=[];repo=repo.expanduser().resolve()
    try:
        matrix=load(root/'design/review-matrix.json');screens=load(root/'design/screen-contracts.json')['screens']
        sm={s['id']:s for s in screens};scenarios={s['id']:s for s in matrix['required_scenarios']}
        if not isinstance(record,dict) or record.get('schema_version')!=1:raise ValueError('Unknown visual review schema')
        if scope not in {'task','release'} or record.get('scope')!=scope:bad.append('Review scope mismatch')
        if not repo.is_dir():bad.append('Selected repository missing')
        candidate=record.get('candidate',{})
        if not isinstance(commit,str) or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',commit):bad.append('Exact expected commit missing')
        if not text(build,1):bad.append('Expected build missing')
        if candidate.get('repo_root')!=str(repo) or candidate.get('commit')!=commit or candidate.get('build')!=build:bad.append('Wrong repository/commit/build')
        if candidate.get('source_tree_sha256')!=tree_digest(repo):bad.append('Source fingerprint mismatch')
        if not text(record.get('reviewer')):bad.append('Identified reviewer missing')
        recent(record.get('reviewed_at',''),today)
        if record.get('decision')!='pass':bad.append('Review not passed')
        if record.get('provenance')!='native_runtime_review':bad.append('Native runtime review required; previews/mockups are not evidence')
        selected=record.get('screen_ids',[])
        if not isinstance(selected,list) or not selected or any(not isinstance(s,str) for s in selected) or len(set(selected))!=len(selected) or set(selected)-set(sm):raise ValueError('Screen scope missing/duplicated/unknown')
        states=record.get('states',{})
        if not isinstance(states,dict) or set(states)!=set(selected):bad.append('Explicit state scope required for every selected screen')
        else:
            for sid in selected:
                v=states[sid]
                if not isinstance(v,list) or not v or any(not isinstance(x,str) for x in v) or len(v)!=len(set(v)) or set(v)-set(sm[sid]['states']):bad.append('Invalid state scope: '+sid)
                if scope=='release' and set(v)!=set(sm[sid]['states']):bad.append('Release must review all declared states: '+sid)
        if scope=='release':
            if not set(matrix['required_screen_ids']).issubset(set(selected)):bad.append('Release product screens missing')
            for sid in matrix['required_screen_ids']:
                if sm[sid].get('implemented')!='implemented':bad.append('Release screen still not implemented: '+sid)
        criteria=record.get('criteria',[])
        ids=[c.get('id') for c in criteria if isinstance(c,dict)] if isinstance(criteria,list) else []
        if len(ids)!=len(set(ids)) or set(ids)!=set(matrix['required_criteria']):bad.append('Criterion set missing/duplicated/unknown')
        for c in criteria if isinstance(criteria,list) else []:
            if not isinstance(c,dict) or c.get('status')!='pass' or not text(c.get('notes'),20):bad.append('Incomplete criterion assessment')
        issues=record.get('issues')
        if not isinstance(issues,list):bad.append('Explicit issues list required')
        else:
            for i in issues:
                if not isinstance(i,dict) or i.get('severity') not in {'critical','major','minor'} or i.get('status') not in {'open','fixed','accepted'} or not text(i.get('description'),20):bad.append('Malformed issue')
                elif i['severity'] in matrix['blocking_severity'] and i['status']!='fixed':bad.append('Unfixed blocking visual issue')
                elif i['status']=='fixed' and not text(i.get('verification'),20):bad.append('Fixed issue lacks re-verification notes')
        captures=record.get('captures')
        if not isinstance(captures,list):raise ValueError('Capture list required')
        covered=set();paths=set()
        for row in captures:
            try:
                if not isinstance(row,dict):raise ValueError('Capture must be an object')
                scenario=row.get('scenario_id');screen=row.get('screen_id');state=row.get('state')
                if scenario not in scenarios or screen not in selected or state not in states.get(screen,[]):raise ValueError('Wrong scenario/screen/state')
                key=(scenario,screen,state)
                if key in covered:raise ValueError('Duplicate capture tuple')
                covered.add(key)
                for field in ['device','os','sdk','notes']:
                    if not text(row.get(field),20 if field=='notes' else 2):raise ValueError('Missing capture '+field)
                if row.get('build')!=build or row.get('settings_origin')!='system':raise ValueError('Wrong capture build/settings provenance')
                recent(row.get('captured_at',''),today)
                artifacts=row.get('artifacts',[])
                if not isinstance(artifacts,list) or not artifacts:raise ValueError('Missing captured artifacts')
                kinds=set()
                for a in artifacts:
                    path=within(repo,a['path'])
                    if path in paths:raise ValueError('Artifact path reused across captures')
                    paths.add(path)
                    if not path.is_file() or path.stat().st_size>MAX_RECORDING:raise ValueError('Missing or oversized artifact')
                    if sha(path)!=a.get('sha256'):raise ValueError('Artifact hash mismatch')
                    kind=a.get('kind');kinds.add(kind)
                    if kind=='screenshot':image_header(path)
                    elif kind=='recording':
                        if path.suffix.lower() not in {'.mp4','.mov'} or not 1024<=path.stat().st_size<=MAX_RECORDING:raise ValueError('Invalid bounded recording artifact')
                    elif kind=='manual_notes':
                        if path.suffix.lower()!='.md' or not 80<=path.stat().st_size<=1_000_000:raise ValueError('Specific manual notes required')
                    else:raise ValueError('Unknown artifact kind')
                need=scenarios[scenario]['evidence_kind']
                if need.startswith('screenshot') and 'screenshot' not in kinds:raise ValueError('Actual screenshot required')
                if need.endswith('interaction') and not {'recording','manual_notes'} & kinds:raise ValueError('Interaction evidence required')
                if need=='recording_or_manual' and not {'recording','manual_notes'} & kinds:raise ValueError('Motion/assistive interaction evidence required')
            except (ValueError,KeyError,TypeError,OSError,AttributeError) as e:bad.append('Capture: '+str(e))
        # Risk-based coverage, not an impractical full Cartesian product:
        # every selected screen under each scenario, and every declared state at least once.
        expected_pairs={(q,s) for q in scenarios for s in selected}
        expected_states={(s,t) for s in selected for t in states.get(s,[]) if isinstance(t,str)}
        missing_pairs=expected_pairs-{(q,s) for q,s,t in covered}
        missing_states=expected_states-{(s,t) for q,s,t in covered}
        if missing_pairs or missing_states:bad.append(f'Missing {len(missing_pairs)} scenario/screen pairs and {len(missing_states)} screen/state captures')
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as e:bad.append(str(e))
    return bad
def load_record(repo,record):
    """The review record lives with the reviewed repository's evidence, not in the kit."""
    return load(within(repo.expanduser().resolve(),record))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--record',help='review record path, relative to --repo');p.add_argument('--repo',required=True,type=Path);p.add_argument('--commit');p.add_argument('--build');p.add_argument('--scope',choices=['task','release'],default='task');p.add_argument('--fingerprint',action='store_true');a=p.parse_args()
    if a.fingerprint:
        print(json.dumps({'repo_root':str(a.repo.expanduser().resolve()),'source_tree_sha256':tree_digest(a.repo.expanduser().resolve()),'claim':'content fingerprint only; Git revision not checked'}));raise SystemExit(0)
    if not a.record or not a.commit or not a.build:p.error('--record, --commit and --build are required for review validation')
    try:e=validate(load_record(a.repo,a.record),a.repo,a.commit,a.build,a.scope)
    except (ValueError,OSError) as exc:e=[str(exc)]
    print(json.dumps({'review_record_valid':not e,'issues':e,'app_release_ready':False,'limitations':'No pixel scoring, image semantic verification, authenticated reviewer identity or actual Git HEAD check. Caller supplies expected candidate identity; release_preflight checks actual HEAD independently.'},indent=2));raise SystemExit(1 if e else 0)
