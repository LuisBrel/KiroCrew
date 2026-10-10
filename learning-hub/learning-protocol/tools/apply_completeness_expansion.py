"""Apply maintained scoped additions without replacing prior teaching or learner state."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import audit as evidence_audit, content_hash
from tools.curriculum_coverage import implementation_issues


def expand(package):
    package=copy.deepcopy(package)
    lessons=json.loads((ROOT/'knowledge/python-zero-to-ai/foundation-deepening.json').read_text())
    depth=dict(lessons['lessons'])
    for suffix in ('2','3'):
        depth.update(json.loads((ROOT/f'knowledge/python-zero-to-ai/foundation-deepening-{suffix}.json').read_text()))
    headings=json.loads((ROOT/'knowledge/python-zero-to-ai/foundation-reading-headings.json').read_text())
    sections={s['number']:s for u in package['units'] for s in u['sections']}
    for number, explanation in depth.items():
        section=sections[number]
        if section.get('explanation') and section['explanation']!=explanation:
            raise ValueError('Refuse to overwrite another authored explanation: '+number)
        section['explanation']=explanation
        section['explanation_provenance']=lessons['provenance']
        blocks=explanation.split('\n\n')
        if len(blocks)!=len(headings[number]):raise ValueError('Reading heading count differs: '+number)
        section.setdefault('reading_views',{})['explanation']=[{'title':title,'text':text} for title,text in zip(headings[number],blocks)]

    folder=ROOT/'knowledge/python-zero-to-ai/implementation-labs'
    added=[]
    for lesson in json.loads((folder/'lessons.json').read_text())['lessons']:
        lab=copy.deepcopy(lesson);number=lab.pop('section');filename=lab.pop('file')
        lab['code']=(folder/filename).read_text()
        lab['code_sha256']=hashlib.sha256(lab['code'].encode()).hexdigest()
        lab['run_command']='python '+filename
        lab['source_filename']=filename
        lab['provenance']='Original bounded implementation by the Learning Protocol author; execute the maintained tests. Not copied upstream code or production certification.'
        problems=implementation_issues(lab)
        if problems:raise ValueError(problems)
        by_id={l['id']:l for l in sections[number].get('implementation_labs',[])}
        by_id[lab['id']]=lab;sections[number]['implementation_labs']=list(by_id.values());added.append(lab['id'])
    fragment_changes=[]
    for section in sections.values():
        for example in section.get('worked_examples',[]):
            if example.get('title','').startswith('Minimal complete '):
                fragment_changes.append({'section':section['number'],'old_title':example['title']})
                example['title']='Illustrative code fragment · '+example['title'][len('Minimal complete '):]
                example['execution_scope']='Illustrative fragment: supply the imports, inputs and environment shown or named by the lesson. This is not a complete application or a record of execution.'
    actions_path=ROOT/'knowledge/completeness/gap-review-actions-20260906.json'
    if actions_path.is_file():
        for change in json.loads(actions_path.read_text()):
            target=package['units'][0]['sections'][0]
            if target['practice_problems'] not in (change['before'],change['after']):
                raise ValueError('The reviewed task changed independently; inspect before applying the correction')
            target['practice_problems']=copy.deepcopy(change['after'])
    package['coverage_requirements']=json.loads((ROOT/'knowledge/completeness/python-capabilities.json').read_text())
    package['meta']['coverage_policy']='declared-scope-v1'
    return package, {'sections_deepened':len(depth),'implementations':added,'fragment_changes':fragment_changes}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();path=ROOT/'input/python_zero_to_ml_ai/study_package.json'
    package=json.loads(path.read_text());before=copy.deepcopy(package)
    if not evidence_audit(package,root=path.parent)['valid']:raise ValueError('Existing evidence must be valid first')
    package, expansion=expand(package)
    if args.apply and expansion['fragment_changes']:
        journal=ROOT/'knowledge/completeness/python-fragment-title-corrections.json'
        journal.write_text(json.dumps(expansion['fragment_changes'],indent=2,ensure_ascii=False)+'\n')
    package['grounding']['content_sha256']=content_hash(package)
    evidence=evidence_audit(package,root=path.parent)
    if not evidence['valid']:raise ValueError(evidence['errors'])
    if args.apply:
        backups=ROOT/'output/python_zero_to_ml_ai/assets/contract_backups';backups.mkdir(parents=True,exist_ok=True)
        raw=json.dumps(before,sort_keys=True,ensure_ascii=False).encode()
        target=backups/(hashlib.sha256(raw).hexdigest()+'.json')
        if not target.exists():target.write_bytes(raw)
        path.write_text(json.dumps(package,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'applied':args.apply,'foundation_sections_deepened':expansion['sections_deepened'],
        'full_implementations':expansion['implementations'],'declared_capabilities':len(package['coverage_requirements']['capabilities']),
        'claim_review_status':evidence['status'],'learner_state_changed':False},indent=2))


if __name__=='__main__':main()
