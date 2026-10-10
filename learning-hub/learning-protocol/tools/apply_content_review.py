"""Apply exact source-reviewed corrections; preserve prior text and review history.

No fuzzy rewrite or independent-certification claim. Existing reviewed targets
that no longer match are explicitly retired, never silently rebound.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import audit, content_hash, resolve, stable_hash

RULE_FILE=ROOT/'knowledge/completeness/content-review-corrections-20260907.json'
SKIP={'grounding','lexical_review','dictionary_evidence','lexical_completion','source_refs'}


def correct(package):
    result=copy.deepcopy(package);changes=[]
    rules=json.loads(RULE_FILE.read_text())['rules']
    def walk(value,path=''):
        if isinstance(value,dict):
            return {k:(v if k in SKIP else walk(v,path+'/'+k.replace('~','~0').replace('/','~1'))) for k,v in value.items()}
        if isinstance(value,list):return [walk(v,path+'/'+str(i)) for i,v in enumerate(value)]
        if not isinstance(value,str):return value
        for rule in rules:
            if rule['before'] in value:
                before=value;value=value.replace(rule['before'],rule['after'])
                changes.append({'rule':rule['id'],'pointer':path,'before':before,'after':value,
                    'source':rule['source'],'rationale':rule['rationale']})
        return value
    result=walk(result)
    retired=[]
    if result.get('grounding'):
        kept=[]
        for claim in result['grounding']['claims']:
            try:
                field=resolve(result,claim['target']['pointer'])
                valid=isinstance(field,str) and stable_hash(field)==claim['target']['field_sha256']
                for context in claim['target'].get('context',[]):
                    context_value=resolve(result,context['pointer'])
                    valid=valid and stable_hash(context_value)==context['sha256']
            except (KeyError,ValueError,IndexError):valid=False
            if valid:kept.append(claim)
            else:retired.append({'reason':'Exact reviewed target/context changed; do not transfer approval.','claim':claim})
        kept_ids={c['id'] for c in kept}
        retained_fields=[]
        for field_review in result['grounding'].get('field_reviews',[]):
            try:valid=stable_hash(resolve(result,field_review['pointer']))==field_review['text_sha256'] and all(i in kept_ids for i in field_review['claim_ids'])
            except (KeyError,IndexError,ValueError):valid=False
            if valid:retained_fields.append(field_review)
            else:retired.append({'reason':'Field or mapped claim changed; full-field approval retired.','field_review':field_review})
        result['grounding']['field_reviews']=retained_fields
        result['grounding']['claims']=kept
        result['grounding']['content_sha256']=content_hash(result)
    return result,changes,retired


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();writes=[];journal=[]
    for file in sorted((ROOT/'input').glob('*/study_package.json')):
        package=json.loads(file.read_text())
        before=audit(package,root=file.parent)
        if not before['valid']:raise ValueError('Existing review is stale: '+str(file))
        updated,changes,retired=correct(package)
        if not changes:continue
        after=audit(updated,root=file.parent)
        if not after['valid']:raise ValueError(after['errors'])
        writes.append((file,updated));journal.append({'course':file.parent.name,'changes':changes,'retired_reviews':retired})
    if args.apply:
        target=ROOT/'knowledge/completeness/content-review-journal-20260907.json'
        previous=json.loads(target.read_text()) if target.exists() else []
        if journal:target.write_text(json.dumps(previous+journal,indent=2,ensure_ascii=False)+'\n')
        for file,package in writes:file.write_text(json.dumps(package,ensure_ascii=False,separators=(',',':'))+'\n')
    print(json.dumps({'applied':args.apply,'changed_courses':len(journal),
        'correction_occurrences':sum(len(r['changes']) for r in journal),
        'retired_reviews':sum(len(r['retired_reviews']) for r in journal),
        'rules':sorted({c['rule'] for r in journal for c in r['changes']})},indent=2))


if __name__=='__main__':main()
