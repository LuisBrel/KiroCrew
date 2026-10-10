#!/usr/bin/env python3
"""Fail-closed local evidence check. Does not sign, upload, authorize, submit or guarantee Apple approval."""
from __future__ import annotations
import argparse,json,os,re,subprocess
from datetime import date
from pathlib import Path
from kitlib import KIT_ROOT,load,within,sha,git_revision,source_problems
EXPECTED={f'G{i:03}' for i in range(1,91)}
BASELINE={f'G{i:03}' for i in list(range(1,73))+list(range(82,91))}
UNSET={'','UNSET','UNASSIGNED','OWNER_REQUIRED','OWNER_REVIEW_REQUIRED','TBD','TODO','REVIEW_REQUIRED'}
CONDITIONAL={'G073':['accounts'],'G074':['social_login'],'G075':['hosted_backend','cloud_sync'],'G076':['cloud_ai'],'G077':['public_ugc'],'G078':['subscriptions'],'G079':['native_mac_distribution'],'G080':['alternative_payments'],'G081':['children_or_regulated']}
def nonempty(v):return isinstance(v,str) and v.strip() not in UNSET

def problems(data,root,today=None,check_revision=False,trust_repo=False):
    if not isinstance(data,dict):return ["Release input must be an object"]
    root=root.resolve();today=today or date.today();bad=[]
    if data.get('schema_version')!=2:bad.append('Release evidence schema_version must be 2')
    build=data.get('build_id');commit=data.get('commit')
    if not nonempty(build):bad.append('Exact build_id missing')
    if not isinstance(commit,str) or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',commit):bad.append('Exact full git commit missing')
    if data.get('release_authorized_by_owner') is not True:bad.append('Owner release authorization absent')
    auth=data.get('owner_authorization') or {}
    if not isinstance(auth,dict) or not nonempty(auth.get('reviewer')) or auth.get('build_id')!=build or auth.get('commit')!=commit or not nonempty(auth.get('scope')):bad.append('Action-specific owner attestation missing/mismatched')
    if not isinstance(auth,dict):auth={}
    artifact=data.get('artifact') or {}
    if not isinstance(artifact,dict):artifact={}
    try:
        ap=within(root,artifact['path'])
        if not ap.is_file() or sha(ap)!=artifact['sha256']:bad.append('Release artifact hash mismatch')
        if auth.get('artifact_sha256')!=artifact['sha256']:bad.append('Owner approval does not bind the artifact')
    except (KeyError,ValueError,OSError,TypeError):bad.append('Exact local release artifact/hash missing')
    rows=data.get('gates')
    if not isinstance(rows,list):return bad+['Missing complete gate list']
    ids=[g.get('id') for g in rows if isinstance(g,dict)]
    if len(rows)!=90 or len(ids)!=90 or set(ids)!=EXPECTED:bad.append('Gate set must contain each canonical G001..G090 exactly once')
    sources={s['id']:s for s in load(KIT_ROOT/'research/sources.json')['sources']}
    canonical={g['id']:g for g in load(KIT_ROOT/'compliance/release-gates.json')['gates']}
    required_sources=set()
    declared=data.get('features')
    try:
        actual=load(KIT_ROOT/'config/feature-flags.json')['inactive_until_owner_approved']
        if not isinstance(declared,dict) or set(declared)!=set(actual) or any(type(v) is not bool for v in declared.values()) or declared!=actual:bad.append('Release feature snapshot missing, malformed, or differs from project declarations')
    except (OSError,ValueError,KeyError,TypeError):
        actual={};bad.append('Cannot verify project feature declarations')
    for g in rows:
        if not isinstance(g,dict):bad.append('Malformed gate');continue
        gid=g.get('id','MISSING');active=g.get('applies_to_v1')
        if not isinstance(active,bool):bad.append(gid+': applicability must be boolean')
        if gid in BASELINE and active is not True:bad.append(gid+': baseline gate cannot be deactivated')
        if any(actual.get(flag) is True for flag in CONDITIONAL.get(gid,[])) and active is not True:bad.append(gid+': enabled feature cannot be marked not applicable')
        original=canonical.get(gid)
        if original:
            for key in ['source_ids','primary_skill','supporting_skills','requirement_type','evidence_kind','requirement','acceptance','applicability_rule']:
                if g.get(key)!=original.get(key):bad.append(gid+': altered canonical definition '+key)
            if active:required_sources.update(original.get('source_ids',[]))
        if not nonempty(g.get('owner')) or not nonempty(g.get('reviewed_by')):bad.append(gid+': owner/reviewer missing')
        status=g.get('status')
        if status=='not_applicable':
            if active or not nonempty(g.get('notes')):bad.append(gid+': invalid not-applicable claim')
            continue
        if status!='passed':bad.append(gid+': unresolved');continue
        if not isinstance(g.get('evidence'),list) or not g['evidence']:bad.append(gid+': evidence missing');continue
        for entry in g['evidence']:
            try:
                if not isinstance(entry,dict):raise ValueError('Evidence must be an object')
                path=within(root,entry['path'])
                if not path.is_file() or sha(path)!=entry['sha256']:raise ValueError('Evidence hash mismatch')
                r=load(path)
                if r.get('kind') != (original or {}).get('evidence_kind') or r.get('decision')!='passed':raise ValueError('Record is not a completed review')
                ids=r.get('gate_ids')
                if not isinstance(ids,list) or not all(isinstance(x,str) for x in ids):raise ValueError('Evidence gate_ids must be a list of gate IDs')
                if gid not in ids or r.get('build_id')!=build or r.get('commit')!=commit:raise ValueError('Wrong gate/build/revision evidence')
                if not isinstance(r,dict) or not nonempty(r.get('reviewer')) or not nonempty(r.get('summary')):raise ValueError('Review details missing')
                if r['reviewer']!=g['reviewed_by']:raise ValueError('Gate reviewer differs from evidence reviewer')
                rd=date.fromisoformat(r['reviewed_on'])
                if (today-rd).days not in range(0,8):raise ValueError('Review is stale or future-dated')
                if not r.get('attachments'):raise ValueError('Underlying redacted evidence attachment missing')
                for a in r['attachments']:
                    ap=within(root,a['path'])
                    if not ap.is_file() or sha(ap)!=a['sha256']:raise ValueError('Attachment hash mismatch')
                if gid=='G063':
                    from visual_review import validate as validate_visual
                    vr=r.get('visual_record') or {}
                    vp=within(root,vr['path'])
                    if not vp.is_file() or sha(vp)!=vr['sha256']:raise ValueError('Visual record hash mismatch')
                    visual=load(vp)
                    if visual.get('reviewer')!=r['reviewer']:raise ValueError('Visual reviewer differs from gate reviewer')
                    from datetime import datetime,time,timezone
                    visual_issues=validate_visual(visual,root,commit,build,'release',KIT_ROOT,datetime.combine(today,time.max,timezone.utc))
                    if visual_issues:raise ValueError('Visual review incomplete: '+'; '.join(visual_issues[:3]))
            except (ValueError,KeyError,OSError,TypeError,AttributeError) as e:bad.append(gid+': '+str(e))
    sr=data.get('source_review') or {}
    if not isinstance(sr,dict):sr={}
    try:
        if not nonempty(sr.get('reviewer')) or sr.get('build_id')!=build or sr.get('commit')!=commit:raise ValueError('Source review identity missing')
        age=(today-date.fromisoformat(sr['reviewed_on'])).days
        if not 0<=age<=2:raise ValueError('Source review must be within two days of this release check (kit policy)')
        if not required_sources.issubset(set(sr['source_ids'])):raise ValueError('Applicable sources not all reviewed')
        note=within(root,sr['path'])
        if not note.is_file() or sha(note)!=sr['sha256']:raise ValueError('Source review note hash mismatch')
    except (ValueError,KeyError,OSError,TypeError) as e:bad.append('Source review: '+str(e))
    bad+=source_problems(sources,required_sources,today,release=True)
    if check_revision:
        if git_revision(root)!=commit:bad.append('Actual target HEAD differs from candidate commit')
        # As inspect_repo: git status may run repository filters, so it needs --trust-repo; unverified blocks.
        if not trust_repo:bad.append('Clean checkout not verified: rerun with --trust-repo after reviewing the repository config and filters')
        else:
          try:
            # Same hardening as inspect_repo: no fsmonitor command, no hooks, no index lock.
            p=subprocess.run(['git','-c','core.fsmonitor=false','-c','core.hooksPath=/dev/null','-C',str(root),'status','--porcelain'],
                             capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=10,
                             env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'})
            if p.returncode or p.stdout.strip():bad.append('Target is not a verified clean Git checkout')
          except (OSError,subprocess.TimeoutExpired):bad.append('Cannot verify Git checkout')
    return bad
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--gates',type=Path,default=KIT_ROOT/'compliance/release-gates.json');p.add_argument('--repo',type=Path,default=KIT_ROOT)
    p.add_argument('--trust-repo',action='store_true',help='Permit git status after reviewing repository configuration and filters');a=p.parse_args()
    try:
        from check_kit import validate
        structural,_=validate()
        bad=['Kit structure: '+issue for issue in structural]+problems(load(a.gates),a.repo,check_revision=True,trust_repo=a.trust_repo)
    except (ValueError,KeyError,OSError,TypeError) as e:bad=['Invalid input: '+str(e)]
    print(json.dumps({'release_ready':not bad,'issues':bad,'note':'Local checks cannot authenticate a human attestation or prove Apple approval. No publication action is performed.'},indent=2))
    raise SystemExit(2 if bad else 0)
