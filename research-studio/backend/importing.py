"""Explicit adoption of selected inert archive records into a usable project.

References are remapped, learning credit and execution authority are never restored.
An archived run becomes a historical observation, not a newly executed result.
"""
from __future__ import annotations
from .common import fields,require,text,safe_id,dumps
from .admission import require_quiescent


def adopt(tx,d):
    from .engine import save_source,save_protocol,save_claim,save_manuscript,venue,note,save_investigation
    fields(d,{'original_ids','reason','confirm'},{'original_ids','reason','confirm'})
    require_quiescent(tx);require(d['confirm'] is True,'confirmation_required','Confirm that imported material is unverified and receives no execution or learning credit.')
    reason=text(d['reason'],'adoption review',5000,20)
    ids=d['original_ids'];require(isinstance(ids,list) and 1<=len(ids)<=200 and all(isinstance(x,str) for x in ids) and len(set(ids))==len(ids),'invalid_selection','Select 1–200 distinct original record IDs.')
    for rid in ids:safe_id(rid)
    # An imported record's ``original`` is owner-editable, so read it defensively:
    # a body that lost ``original`` (or left it a non-object, or without a usable
    # id/kind) used to raise an unlabelled KeyError/AttributeError out of adopt.
    originals={};damaged=False
    for r in tx.list('imported_record'):
        original=r.get('original')
        if not isinstance(original,dict) or not isinstance(original.get('id'),str) or not isinstance(original.get('kind'),str):
            damaged=True;continue
        originals[original['id']]=r
    require(not damaged,'damaged_import','An archived record is missing its original identity or kind; restore this home from a backup before adopting.',409)
    require(all(r in originals for r in ids),'missing_import','An original record is not present in this archive.')
    mapping={r['original_id']:r['adopted_id'] for r in tx.list('import_adoption')}
    # Stable topological grouping: sources/runs before claims before manuscript.
    order={'source':0,'protocol':1,'run':2,'investigation':2,'claim':3,'manuscript':4,'venue':4,'note':4,'report':4}
    require(all(originals[r]['original']['kind'] in order for r in ids),'inert_only','This record type must remain historical; approvals, learning scores and policies cannot be activated.')
    result=[]
    def refs(values):
        require(isinstance(values,list) and len(values)<=100,'invalid_references','Invalid original references.')
        require(all(isinstance(v,str) and v in mapping for v in values),'missing_dependency','Select and adopt referenced sources/observations/claims first or in this same transaction.')
        return [mapping[v] for v in values]
    for rid in sorted(ids,key=lambda r:order[originals[r]['original']['kind']]):
        if rid in mapping:result.append(mapping[rid]);continue
        old=originals[rid]['original'];kind=old['kind']
        if kind=='source':
            row=save_source(tx,{'title':old.get('title'),'url':old.get('url'),'doi':old.get('doi',''),'access':'metadata','license':old.get('license','Unknown; verify before sharing.'),'limitations':'Imported bibliographic record. Prior inspection and retraction status must be rechecked. '+str(old.get('limitations',''))[:4000]})
        elif kind=='protocol':
            row=save_protocol(tx,{'content':old.get('content'),'primary_outcome':old.get('primary_outcome'),'stopping_rule':old.get('stopping_rule')})
            row.update(declared_before_results=False,note='Imported historical plan; never retrospective preregistration.');row=tx.update(row['id'],row)
        elif kind in ('run','investigation'):
            summary=old.get('content') or dumps({k:old[k] for k in ('tool','input','output','code_sha256','dataset_provenance','limitations') if k in old})
            if len(summary)>37500:summary=summary[:37000]+'\n[Historical observation preview truncated; inspect the preserved original archive record for the remainder.]'
            row=save_investigation(tx,{'type':'replication_observation','content':'Historical imported observation, NOT executed by this controller.\n'+text(summary,'historical observation',38000),'source_ids':refs(old.get('source_ids',[])),'limitations':'Unverified historical output. Reproduce from reviewed inputs/code to establish a current execution record.'})
        elif kind=='claim':
            row=save_claim(tx,{'statement':old.get('statement'),'source_ids':refs(old.get('source_ids',[])),'run_ids':refs(old.get('run_ids',[])),'limitations':'Imported interpretation; revalidate evidence and scope. '+str(old.get('limitations',''))[:8000],'relation':'proposed'})
        elif kind=='manuscript':
            row=save_manuscript(tx,{'section':old.get('section'),'content':old.get('content'),'claim_ids':refs(old.get('claim_ids',[])),'run_ids':refs(old.get('run_ids',[]))})
            row.update(status='imported draft; not validated',origin='operator-adopted historical archive');row=tx.update(row['id'],row)
        elif kind=='venue':row=venue(tx,{'name':old.get('name'),'official_url':old.get('official_url'),'policy_url':old.get('policy_url'),'notes':'Imported policy notes; NOT freshly rechecked. '+str(old.get('notes',''))[:8000]})
        else:
            body=str(old.get('content') or '')
            if len(body)>18000:body=body[:17900]+'\n[Truncated; inspect the preserved archive record.]'
            row=note(tx,{'content':'Imported historical '+kind+':\n'+text(body,'content',18000),'kind':'research'})
        mapping[rid]=row['id'];result.append(row['id'])
        tx.record('import_adoption',{'original_id':rid,'archive_record_id':originals[rid]['id'],'adopted_id':row['id'],'original_kind':kind,'reason':reason,'authority':'Selected historical material re-linked; no prior learning or execution authority restored.'})
    return {'adopted_ids':result,'mapping':{rid:mapping[rid] for rid in ids},'notice':'Bibliographic sources require reinspection. Historical runs are observations, not completed executions. Learning gates remain unchanged except source/protocol invalidation.'}
