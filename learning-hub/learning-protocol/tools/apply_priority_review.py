"""Apply a finite, reviewed correction batch; dry-run unless --apply is explicit.

Not a model, web fetcher or universal fact checker. Original authored wording is
retained in the correction journal. Existing evidence is validated before edits;
changed reviewed targets are rejected, not silently re-approved by rewriting hashes.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from tools.claim_evidence import audit, content_hash, stable_hash, resolve, review_binding, make_field_review
from tools.grounding_cli import atomic_write
BATCH=ROOT/'knowledge/priority-review-20260906/review-batch.json'
DATE='2026-09-06'
REVIEWER='ChatGPT: explicit source comparison and counterexample review, not independent expert certification'


def register_source(package, course, sid, batch, snapshots):
    ledger=package['grounding']
    if any(s['id']==sid for s in ledger['sources']): return
    entry=batch['sources'][sid]; payload=entry['excerpt'].encode('utf-8')
    relative='evidence/priority-'+sid+'.txt'
    source={'id':sid,'title':entry['title'],'owner':entry['owner'],'origin':'web',
            'authority':'official-assessment' if sid.startswith('GOETHE') else 'official-documentation',
            'url':entry['url'],'edition':entry['edition'],'accessed_on':DATE,
            'capture_method':'Reviewer-selected short passages from the opened primary page; inline markup and whitespace normalized; surrounding context inspected separately.',
            'capture_kind':'source_passage',
            'rights_note':'Brief attributed excerpts for criticism and verification; not a redistribution of the complete publication.',
            'snapshot':{'path':relative,'sha256':hashlib.sha256(payload).hexdigest()}}
    snapshots[course/relative]=payload
    ledger['sources'].append(source)


def claim(package, course, batch, snapshots, *, cid, pointer, text=None, source_ids=(),
          rationale, challenge, kind='inference', status=None, whole_field=False, time_scope='stable', version_scope=None):
    value=resolve(package,pointer)
    assert isinstance(value,str),pointer
    text=text or value
    assert text in value,(pointer,text)
    if any(c['id']==cid for c in package['grounding']['claims']): raise ValueError('Duplicate reviewed claim: '+cid)
    for sid in source_ids: register_source(package,course,sid,batch,snapshots)
    records=[]
    for sid in source_ids:
        source=next(s for s in package['grounding']['sources'] if s['id']==sid)
        passage=batch['sources'][sid]['excerpt']
        records.append({'source_id':sid,'start_line':1,'end_line':len(passage.splitlines()),'excerpt':passage.strip()})
    c={'id':cid,'kind':kind,'origin':'model','status':status or {'fact':'supported','inference':'inferred','example':'illustrative'}[kind],
       'target':{'pointer':pointer,'text':text,'field_sha256':stable_hash(value)},
       'support':records,'time_scope':time_scope,'challenge':challenge,
       'limitations':'Review covers only this stated claim under its explicit conditions, not the entire lesson or curriculum.'}
    if kind=='inference':
        c['reasoning']=rationale;c['assumptions']=['Use the stated construction, numerical inputs and conventions; do not generalize beyond them.']
    if time_scope=='versioned':c['version_scope']=version_scope or 'The explicitly cited source editions; not every future release.'
    if time_scope=='current':c['valid_through']='2027-03-06'
    c['review']={'reviewer':REVIEWER,'reviewed_on':DATE,'rationale':rationale,
                 'binding_sha256':review_binding(c,package['grounding']['sources'])}
    package['grounding']['claims'].append(c)
    if whole_field:
        package['grounding']['field_reviews'].append(make_field_review(package,pointer,[cid],reviewer=REVIEWER,
            reviewed_on=DATE,rationale=rationale,classification='instruction_or_example' if kind=='example' else 'claims_mapped'))
    return c


def replace_text(value, patches, records, pointer=''):
    if isinstance(value,dict):
        return {k:(v if k in {'grounding','meta'} else replace_text(v,patches,records,pointer+'/'+k.replace('~','~0').replace('/','~1'))) for k,v in value.items()}
    if isinstance(value,list):return [replace_text(v,patches,records,pointer+'/'+str(i)) for i,v in enumerate(value)]
    if not isinstance(value,str):return value
    result=value
    for patch in patches:
        if patch['old'] in result:
            before=result;result=result.replace(patch['old'],patch['new'])
            records.append({'rule':patch['id'],'pointer':pointer,'before':before,'after':result,
                            'before_sha256':stable_hash(before),'after_sha256':stable_hash(result),
                            'source_ids':patch['source_ids'],'rationale':patch['rationale']})
    return result


def update_relative_rows(package, records):
    for ui,u in enumerate(package['units']):
        for si,s in enumerate(u['sections']):
            for pi,p in enumerate(s.get('paradigms',[])):
                rows=p.get('rows',[])
                for ri,row in list(enumerate(rows)):
                    if row==['preposition + Akk.','für den / auf die','Das Projekt, an dem wir arbeiten, ist groß.','The project we are working on is big.']:
                        new=['preposition + Dat.','an dem',row[2],row[3]]
                        rows[ri]=new
                        rows.insert(ri+1,['preposition + Akk.','für den','Der Kollege, für den ich arbeite, ist freundlich.','The colleague I work for is friendly.'])
                        records.append({'rule':'DE-RELATIVE-CASE-ROW','pointer':f'/units/{ui}/sections/{si}/paradigms/{pi}/rows/{ri}',
                            'before':row,'after':new,'before_sha256':stable_hash(row),'after_sha256':stable_hash(new),
                            'source_ids':['IDS-RELATIVE'],
                            'rationale':'The original row labelled an dem as accusative. Retain that correct German sentence under dative and add a separate für den accusative example.'})


def changed_views(package):
    # A rewritten sentence may have spanned multiple curated reading blocks.
    # Remove only a now-invalid presentation view, leaving the full corrected
    # text to the existing lossless paragraph renderer; do not reword other text.
    from tools.annotated_teaching import view_issues
    removed=[]
    for u in package['units']:
        for s in u['sections']:
            if s.get('reading_views') and view_issues(s):
                for field in list(s['reading_views']):
                    test=copy.deepcopy(s);test['reading_views']={field:s['reading_views'][field]}
                    if view_issues(test):
                        removed.append({'section':s['number'],'field':field,'old_view':s['reading_views'].pop(field)})
    return removed


def review_course(path, batch):
    original=json.loads(path.read_text()); initial=audit(original,root=path.parent)
    if not initial['valid']:raise ValueError('Repair stale existing evidence before this batch: '+path.parent.name+': '+str(initial['errors']))
    if original['meta'].get('priority_review_batch')==DATE:return original,[],{},[]
    package=copy.deepcopy(original);records=[];snapshots={}
    german=path.parent.name.startswith('german_')
    if german:
        package=replace_text(package,batch['text_corrections'],records)
        update_relative_rows(package,records)
    if path.parent.name=='python_zero_to_ml_ai':
        sections={s['number']:(ui,si,s) for ui,u in enumerate(package['units']) for si,s in enumerate(u['sections'])}
        for edit in batch['python_practice']:
            ui,si,s=sections[edit['section']];idx=edit['index'];old=copy.deepcopy(s['practice_problems'][idx])
            if old['problem']!=edit['old_problem']:raise ValueError('Reviewed exercise base changed: '+edit['section'])
            new={k:edit[k] for k in ('problem','answer','hint')};new['difficulty']='medium'
            s['practice_problems'][idx]=new
            records.append({'rule':'PY-CONCRETE-'+edit['section']+'-'+str(idx),'pointer':f'/units/{ui}/sections/{si}/practice_problems/{idx}',
                'before':old,'after':new,'before_sha256':stable_hash(old),'after_sha256':stable_hash(new),
                'source_ids':edit['source_ids'],'rationale':'Replace an underspecified prompt/rubric with an explicit input, question and checkable answer while keeping its position and generated question ID.'})
    # Never refresh an old review merely because a patch changed its context.
    for c in original['grounding']['claims']:
        if resolve(package,c['target']['pointer'])!=resolve(original,c['target']['pointer']):
            raise ValueError('A previously reviewed claim changed; explicit re-review required: '+c['id'])
    removed_views=changed_views(package)
    package['meta']['priority_review_batch']=DATE
    package['grounding']['policy']={'mode':'verified_expansion','authorization':'Learner requested the highest-impact factual, formula, answer-key, software and German grammar review, with explicit corrections on 2026-09-06.'}
    by_rule={p['id']:p for p in batch['text_corrections']}
    for n,r in enumerate(records,1):
        if '/reading_views/' in r['pointer'] or '/reference_sections/' in r['pointer']:continue
        if r['rule'].startswith('DE-') and r['rule']!='DE-RELATIVE-CASE-ROW' and not r['pointer'].endswith('/question'):
            if not r['source_ids']:continue
            patch=by_rule[r['rule']]
            # Text spans may be in a larger multi-claim field; do not approve the whole field in that case.
            final=resolve(package,r['pointer'])
            claim(package,path.parent,batch,snapshots,cid=r['rule']+'-'+str(n),pointer=r['pointer'],text=patch['new'],
                  source_ids=r['source_ids'],rationale=r['rationale'],
                  challenge='Apply a contrasting construction and inspect the cited rule and its qualifiers; the previous wording is retained in the correction journal.',
                  whole_field=final==patch['new'])
        if r['rule']=='DE-RELATIVE-CASE-ROW':
            claim(package,path.parent,batch,snapshots,cid='DE-RELATIVE-CASE-'+str(n),pointer=r['pointer']+'/0',
                  source_ids=r['source_ids'],rationale=r['rationale'],
                  challenge='Inspect the paired phrase an dem: dem is dative here, whereas the separate example für den uses accusative.',whole_field=True)
    if records:
        compact=[]
        for key in dict.fromkeys(r['rule'] for r in records):
            first=next(r for r in records if r['rule']==key)
            compact.append({'id':'REVIEW-'+key,'title':key,'explanation':first['rationale']})
        package.setdefault('reference_sections',[]).append({'id':'PRIORITY-REVIEW-20260906','title':'Priority-review corrections and clearer practice',
            'introduction':'This targeted review corrects earlier Learning Protocol authored wording, not an assertion that the cited publishers made these mistakes. The full old/new journal and checked bindings remain in the repository; other course content is not thereby certified.',
            'lessons':compact})
    package['grounding']['content_sha256']=content_hash(package)
    return package,records,snapshots,removed_views


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    batch=json.loads(BATCH.read_text()); plans=[];journal=[];snapshots={};views=[]
    slugs=['german_a1','german_a2','german_b1','german_b2','german_a1_b2_researched','python_zero_to_ml_ai']
    for slug in slugs:
        path=ROOT/'input'/slug/'study_package.json'
        package,records,files,removed=review_course(path,batch)
        plans.append((path,package));snapshots.update(files)
        journal.extend(dict(course=slug,**r) for r in records)
        views.extend(dict(course=slug,**r) for r in removed)
    if args.apply:
        for path,payload in snapshots.items():
            if path.exists() and path.read_bytes()!=payload:raise ValueError('Evidence snapshot collision: '+path.name)
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
        for path,package in plans:
            result=audit(package,root=path.parent)
            if not result['valid']:raise ValueError(str(result['errors']))
        for path,package in plans:atomic_write(path,package)
        if journal:
            atomic_write(ROOT/'knowledge/priority-review-20260906/corrections.json',
                {'date':DATE,'reviewer':REVIEWER,'changes':journal,'invalidated_reading_views':views,
                 'original_sources_changed':False,'coverage':'Only named corrections and tasks; not complete curriculum verification.'})
    print(json.dumps({'applied':args.apply,'changes':len(journal),'evidence_files':len(snapshots),
                      'courses':{p.parent.name:sum(x['course']==p.parent.name for x in journal) for p,_ in plans},
                      'reading_views_using_lossless_fallback':len(views)},indent=2))


if __name__=='__main__':main()
