"""Fail visibly on missing declared scope; never equate page count with competence.

The report is an authoring-gap audit, not an automated judgement of educational
truth. Declared capabilities must link real teaching, practice and required code.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))

VERSION='course-coverage-v1'
GENERIC = ('Implement a minimal version and state every invariant.',
           'Diagnose a deliberately faulty version.',
           'Build a small, testable example that demonstrates ')


def capability_binding(cap,sections):
    value={'capability':{k:v for k,v in cap.items() if k!='review'},
           'sections':{n:sections.get(n) for n in cap.get('sections',[])}}
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def audit(package):
    sections={str(s['number']):s for u in package.get('units',[]) for s in u.get('sections',[])}
    errors=[]; gaps=[]; declarations=package.get('coverage_requirements')
    if declarations is None:
        gaps.append({'kind':'scope_not_declared','detail':'No independently declared capability coverage contract.'})
    else:
        if declarations.get('version')!=VERSION:errors.append('Unknown capability coverage version')
        for key in ('scope','target','limitations','capabilities'):
            if not declarations.get(key):errors.append('Coverage contract needs '+key)
        caps=declarations.get('capabilities',[]); ids=[c.get('id') for c in caps]
        if len(ids)!=len(set(ids)) or not all(ids):errors.append('Capability IDs must be unique and nonempty')
        for cap in caps:
            cid=cap.get('id','unnamed'); status=cap.get('status')
            if status not in {'planned','partial','implemented','reviewed'}:errors.append(cid+': invalid status')
            if not cap.get('outcome') or not cap.get('assessment'):errors.append(cid+': needs observable outcome and assessment')
            for pre in cap.get('prerequisites',[]):
                if pre not in ids and pre not in declarations.get('external_prerequisites',{}):errors.append(cid+': unresolved prerequisite '+pre)
            missing=[x for x in cap.get('sections',[]) if x not in sections]
            if missing:errors.append(cid+': missing section references '+str(missing))
            if status in {'implemented','reviewed'}:
                if not cap.get('sections'):errors.append(cid+': implemented capability has no teaching sections')
                if cap.get('requires_code'):
                    labs={l['id'] for n in cap.get('sections',[]) for l in sections[n].get('implementation_labs',[])} if not missing else set()
                    if not cap.get('implementation_ids') or set(cap.get('implementation_ids',[]))-labs:
                        errors.append(cid+': implemented capability has no matching full implementation')
            if status!='reviewed':gaps.append({'kind':'capability','id':cid,'status':status,'outcome':cap.get('outcome','')})
            elif not all(cap.get('review',{}).get(k) for k in ('reviewer','date','rationale','binding_sha256')):
                errors.append(cid+': reviewed capability needs a complete bound review record')
            elif cap['review']['binding_sha256'] != capability_binding(cap,sections):
                errors.append(cid+': capability review is stale')
        graph={c['id']:c.get('prerequisites',[]) for c in caps if c.get('id')}
        def visit(node,trail,done):
            if node in trail:errors.append('Capability prerequisite cycle: '+node);return
            if node in done:return
            for pre in graph.get(node,[]):visit(pre,trail|{node},done)
            done.add(node)
        done=set()
        for node in graph:visit(node,set(),done)

    for number,section in sections.items():
        if not any(section.get(k) for k in ('explanation','deep_dive','learning_studios')):
            gaps.append({'kind':'teaching_depth','section':number,'detail':'Summary/callouts alone do not demonstrate a developed lesson.'})
        for index,task in enumerate(section.get('practice_problems',[])):
            prompt=task.get('problem',task.get('question','')) if isinstance(task,dict) else task
            if any(str(prompt).startswith(pattern) for pattern in GENERIC):
                gaps.append({'kind':'underspecified_task','section':number,'index':index,'detail':'Replace template task with explicit inputs, constraints and an answer.'})
    from tools.german_lexical import is_german, audit as lexical_audit
    lexical = lexical_audit(package) if is_german(package.get('meta',{})) else None
    if lexical:
        errors.extend('Lexical record '+x['pointer']+': '+str(x['issues']) for x in lexical['errors'])
        if package.get('meta',{}).get('lexical_policy') == 'require-complete' and not lexical['metadata_complete']:
            errors.append('Required German word metadata is incomplete; resolve or explicitly scope the remaining entries before release.')
        if not lexical['metadata_complete']:
            gaps.append({'kind':'lexical_metadata','occurrences':lexical['entries_with_missing_required_metadata'],
                         'missing_fields':lexical['missing_fields']})
    catalogue=None
    if lexical and package.get('meta',{}).get('lexical_layout')=='level-wordclass-v2':
        from tools.german_catalogue import Catalogue
        catalogue=Catalogue(package).report()
        errors.extend(catalogue['errors'])
        if catalogue['unlinked_participles']:
            errors.append('Explicit participle/base links are unresolved')
        if catalogue['unlinked_glossary']:
            gaps.append({'kind':'lexical_glossary_links','detail':catalogue['unlinked_glossary']})
    if package.get('meta',{}).get('coverage_policy') == 'declared-scope-v1' and declarations is None:
        errors.append('This course requires an explicit coverage contract.')
    return {'version':VERSION,'valid':not errors,'errors':errors,'gaps':gaps,
            'scope_complete':bool(declarations) and not errors and not gaps,
            'lexical':lexical,'catalogue':catalogue,'sections':len(sections),
            'meaning':'Coverage of declared teaching requirements, not a guarantee of universal knowledge or learner mastery.'}


def implementation_issues(lab):
    errors=[]
    for field in ('id','title','provenance','explanation','code','code_sha256','run_command',
                  'assumptions','test_contract','limitations','practice','source_refs'):
        if not lab.get(field):errors.append('Implementation lab needs '+field)
    code=lab.get('code','')
    if isinstance(code,str) and hashlib.sha256(code.encode()).hexdigest()!=lab.get('code_sha256'):
        errors.append('Implementation source checksum mismatch')
    if isinstance(code,str) and len(code)>200000:errors.append('Implementation listing exceeds bounded teaching size')
    for task in lab.get('practice',[]):
        if not task.get('question') or not task.get('answer'):errors.append('Implementation task needs an answer')
    return errors


def add_overview(doc, package, report):
    from tools.gen_utils import add_callout, add_table_with_header
    doc.add_heading('Scope, practical depth and remaining work',level=2)
    definition=package.get('coverage_requirements',{})
    add_callout(doc, definition.get('scope','The authored source scope is retained. A complete independent capability map has not yet been declared.'),
                label='Declared scope, not a page-count promise',kind='info',auto_math=False)
    if definition.get('target'):doc.add_paragraph(definition['target'])
    if definition.get('capabilities'):
        rows=[[x['id']+' · '+x['outcome'],x['status'],x['assessment']] for x in definition['capabilities']]
        add_table_with_header(doc,['Capability','Coverage state','Independent evidence needed'],rows,
                              widths_dxa=[2900,1600,4860],auto_math=False)
    lexical=report.get('lexical')
    if lexical:
        add_callout(doc,
            'Nouns need an article, grammatical gender, plural and number/sense note. Verbs need explicitly labelled present and past forms, Partizip II, auxiliary, inflection class, separability, reflexivity and construction. Missing information is shown, not guessed. '+
            str(lexical['entries_with_missing_required_metadata'])+' vocabulary occurrences still need required metadata; repeated reference entries count separately.',
            label='Lexical completeness boundary',kind='trap',auto_math=False)
        doc.add_paragraph('The table distinguishes weak/strong/mixed inflection from verb role and from separability/reflexivity. These are independent properties. A non-reflexive use does not rule out another reflexive construction. Plural die is not evidence of feminine singular gender.')
        doc.add_paragraph('Primary form transcriptions are attributed to German Wiktionary contributors (CC BY-SA 4.0). A listed revision ID resolves at https://de.wiktionary.org/w/index.php?oldid=ID. Dictionary table extraction is not an independent review of every meaning or grammatical property. Selected dictionary-review records are distinguished from these transcriptions.')
    if report['gaps']:
        add_callout(doc,str(len(report['gaps']))+' recorded coverage issues remain. See the internal coverage report for exact locations. A generated guide is not proof of professional readiness, and the curriculum is not declared gap-free.',
                    label='What still needs work',kind='note',auto_math=False)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('contract',type=Path)
    p.add_argument('--require-complete',action='store_true');p.add_argument('--report',type=Path)
    a=p.parse_args();r=audit(json.loads(a.contract.read_text()))
    if a.report:a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in r.items() if k!='lexical'},indent=2))
    raise SystemExit(0 if r['valid'] and (not a.require_complete or r['scope_complete']) else 1)
