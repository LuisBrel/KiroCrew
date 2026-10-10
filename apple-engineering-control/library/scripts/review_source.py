#!/usr/bin/env python3
"""Preview/record a deliberately reviewed source observation. No network or automatic policy approval."""
from __future__ import annotations
import argparse,json,re,sys,uuid,os
from datetime import date,datetime,timezone
from pathlib import Path
from kitlib import KIT_ROOT,load,sha,write_json,within,now,no_symlink_ancestors


def proposal(registry,observation,source_id,reviewer,summary,reviewed_on=None):
    reviewed_on=reviewed_on or date.today()
    if not isinstance(reviewer,str) or not reviewer.strip() or len(reviewer)>200:raise ValueError('Reviewer identity required')
    if not isinstance(summary,str) or len(summary.strip())<30:raise ValueError('Describe exactly what claims were read and what changes are required')
    sources=registry.get('sources',[]);matches=[s for s in sources if s.get('id')==source_id]
    if len(matches)!=1:raise ValueError('Source must exist exactly once')
    source=matches[0]
    if observation.get('source_id')!=source_id or observation.get('url')!=source['url']:raise ValueError('Observation does not belong to this source')
    if observation.get('fetch_url',source['url'])!=source.get('fetch_url',source['url']):raise ValueError('Observation fetched a different source endpoint')
    profile=source.get('content_profile','default_v2')
    if observation.get('content_profile','default_v2')!=profile:raise ValueError('Observation content profile differs; refetch before review')
    if observation.get('normalizer_version')!=2:raise ValueError('Observation needs current normalization; refetch')
    if observation.get('status') not in {'unbaselined','changed','same_hash'}:raise ValueError('Failed/thin observations cannot establish a baseline')
    digest=observation.get('sha256','')
    if not isinstance(digest,str) or not re.fullmatch(r'[0-9a-f]{64}',digest):raise ValueError('Missing observation hash')
    when=datetime.fromisoformat(observation.get('retrieved_at',''))
    if when.tzinfo is None or not 0<=(reviewed_on-when.astimezone(timezone.utc).date()).days<=2:raise ValueError('Observation must be recent and timezone-aware')
    if reviewed_on>date.today():raise ValueError('Cannot review in the future')
    return {'baseline_content_profile':profile,'source_id':source_id,'previous_baseline':source.get('baseline_sha256'),'previous_semantic_review':source.get('last_semantic_review'),'previous_review_record':source.get('baseline_review_record'),'baseline_sha256':digest,'normalizer_version':2,'last_semantic_review':reviewed_on.isoformat(),'verification':'page_read','reviewer':reviewer.strip(),'summary':summary.strip(),'review_origin':'explicit_reviewer_record','retrieved_at':observation['retrieved_at']}


def integration_root(root):
    """Where an applied review is recorded: None for a standalone kit, else the protocol root.

    A standalone kit's research/sources.json IS its registry. In an integrated module
    (PROTOCOL_ADAPTER.md) or a sealed packaged copy (its own agent-system source catalog)
    that file is a generated view, so writing only the view would be lost at the next
    regeneration. --apply therefore fails closed unless the parent catalog and its
    writer are both reachable.
    """
    root=root.resolve();protocol=root.parent
    adapter=(root/'PROTOCOL_ADAPTER.md').is_file();sealed=(root/'agent-system/registries/source-catalog.json').is_file()
    if not adapter and not sealed:return None
    writer=protocol/'packages/apple-agents-core/src/apple_agents_core/source_catalog.py'
    if adapter and not sealed and (protocol/'agent-system/registries/source-catalog.json').is_file() and writer.is_file():return protocol
    raise ValueError('Refusing --apply: this kit is an integrated or sealed copy whose research/sources.json is a generated view, '
                     'and the canonical source-catalog writer is not reachable from here. Record the review in the editable '
                     'Apple Protocol source (_sources/apple-protocol-dormant/kit/app-kit), regenerate, then reseal the app library. '
                     'Preview without --apply still works.')


def _apply_review(root,observation_path,source_id,reviewer,summary):
    root=root.resolve();protocol=integration_root(root);registry_path=root/'research/sources.json';registry=load(registry_path)
    observation_file=within(root,observation_path)
    data=load(observation_file)
    rows=data.get('observations',[]) if isinstance(data,dict) and 'observations' in data else [data]
    matches=[o for o in rows if isinstance(o,dict) and o.get('source_id')==source_id]
    if len(matches)!=1:raise ValueError('Select one unambiguous observation')
    result=proposal(registry,matches[0],source_id,reviewer,summary)
    # Preserve a review record; record fields are attestations, not authenticated human signatures.
    record_path=root/'research/source-reviews'/(source_id+'-'+uuid.uuid4().hex+'.json')
    record={**result,'schema_version':1,'recorded_at':now(),'source_url':next(s['url'] for s in registry['sources'] if s['id']==source_id),'observation_sha256':sha(observation_file),'limitations':'Reviewer statement is not cryptographic proof; independently inspect source content and impacts.'}
    write_json(record_path,record)
    for source in registry['sources']:
        if source['id']==source_id:
            source.update({k:result[k] for k in ('baseline_sha256','baseline_content_profile','normalizer_version','last_semantic_review','verification','review_origin')})
            source['last_retrieved_at']=result['retrieved_at'];source['baseline_review_record']=str(record_path.relative_to(root))
    if protocol is not None:
        sys.path.insert(0,str(protocol/'packages/apple-agents-core/src'))
        from apple_agents_core.source_catalog import record_review
        record_review(protocol,source_id,result,str(record_path.relative_to(root)))
    else:
        write_json(registry_path,registry)
    return result

def apply_review(root,observation_path,source_id,reviewer,summary):
    integration_root(root)  # refuse before the lock, the review record or any registry write
    lock=root.resolve()/'.local/source-review.lock'
    no_symlink_ancestors(lock);lock.parent.mkdir(parents=True,exist_ok=True)
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError: raise ValueError('Another source review may be active; inspect .local/source-review.lock before recovery')
    try:
        with os.fdopen(fd,'w') as f:f.write(str(os.getpid()))
        return _apply_review(root,observation_path,source_id,reviewer,summary)
    finally:lock.unlink(missing_ok=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-id',required=True);p.add_argument('--observation',required=True);p.add_argument('--reviewer',required=True);p.add_argument('--summary',required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
    try:
        if a.apply:result=apply_review(KIT_ROOT,a.observation,a.source_id,a.reviewer,a.summary)
        else:
            data=load(within(KIT_ROOT,a.observation));rows=data.get('observations',[]) if 'observations' in data else [data]
            selected=[s for s in rows if s.get('source_id')==a.source_id]
            if len(selected)!=1:raise ValueError('Select one observation for the named source')
            result=proposal(load(KIT_ROOT/'research/sources.json'),selected[0],a.source_id,a.reviewer,a.summary)
        print(json.dumps({'applied':a.apply,'review':result,'next':'Regenerate catalog; review affected requirements/code/tests; do not auto-close release gates.'},indent=2))
    except (OSError,ValueError,KeyError,TypeError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
