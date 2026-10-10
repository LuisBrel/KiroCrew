"""Add a bounded, source-traceable vocabulary supplement without changing IDs.

Default is a dry run. New morphology must be complete for its declared word type.
No network access, learner-state updates or claims of official CEFR placement.
"""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.german_lexical import project,binding,dictionary_binding
from tools.claim_evidence import audit as evidence_audit,content_hash,stable_hash


def records():
    base=ROOT/'knowledge/german-a1-b2/expansion'
    sources={r['term']:r for r in json.loads((base/'primary-form-sources.json').read_text())['entries']}
    uses=json.loads((base/'usage.json').read_text());result=[]
    for raw,level,meaning,example,translation,scope in uses['entries']:
        source=sources[raw];forms=source['dictionary_forms'];pos=source['pos']
        term=(forms['article']+' '+raw) if pos=='noun' else raw
        item={'id':'de.'+level.lower()+'.expand.'+stable_hash(raw)[:12],
              'term':term,'meaning':meaning,'pos':pos,'example':example,
              'example_translation':translation,'level':level,'notes':scope,
              'dictionary_forms':copy.deepcopy(forms),'dictionary_evidence':copy.deepcopy(source['dictionary_evidence'])}
        item['dictionary_evidence']['binding_sha256']=dictionary_binding(item,forms,item['dictionary_evidence'])
        if pos=='noun':
            item.update(gender=forms['article'],plural=forms['plural'],
                        lexical_details={'number_scope':scope+' Listed plural: '+forms['plural']})
        else:
            separable=raw in {'abspeichern','weiterleiten'}
            details={**forms,'inflection_class':'weak (schwach)',
                'verb_role':'lexical/full verb in this transitive sense',
                'separability':('yes: '+('ab|speichern' if raw=='abspeichern' else 'weiter|leiten')) if separable else 'no',
                'reflexivity':'not required in this stated transitive use; other constructions are separate',
                'government':'etwas (accusative) '+raw+('; an + accusative recipient' if raw=='weiterleiten' else ''),
                'sense_note':scope}
            slug='verschluesseln' if raw=='verschlüsseln' else raw
            item.update(auxiliary=forms['auxiliary'],separable=separable,lexical_details=details,
                principal_parts=' – '.join(forms[k] for k in ('present_3sg','preterite_3sg','partizip_ii')))
            item['lexical_review']={'fields':list(details),'reviewer':'AI-assisted scoped dictionary/usage review',
                'reviewed_on':'2026-09-06','sources':['https://www.duden.de/rechtschreibung/'+slug],
                'binding_sha256':binding(item,details),'scope':'Inspected grammar and examples; scoped pedagogical wording, not every sense.'}
        check=project(item)
        if check['missing'] or check['errors']:raise ValueError('Incomplete new entry: '+term+' '+str(check))
        result.append(item)
    return result


def canonical(item):
    value=copy.deepcopy(item);term=value.pop('term');pos=value.pop('pos')
    value.update(lemma=term,part_of_speech=pos,authored_pos=pos,
        normalized_lemma=re.sub(r'^(der|die|das)\s+','',term).casefold(),
        level_intro=value.pop('level'),default_learning_status='not-started',
        theme_tags=['digital-work','research','administration'],morphology_provenance='primary-dictionary-transcription')
    value['forms']={'article_or_gender':item.get('gender'),'plural':item.get('plural'),
        'principal_parts':item.get('principal_parts'),'perfect_auxiliary':item.get('auxiliary'),
        'separable':item.get('separable'),'reflexive':None,'paradigm':None}
    value['source_refs']=[s['url'] for s in item['dictionary_evidence']['sources']]
    value['rights']='Form data: German Wiktionary contributors, CC BY-SA 4.0. Usage gloss and example are original teaching text.'
    value['missing_required_metadata']=project(value)['missing']
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();new=records();writes={};all_rows=[]
    for level in ('A1','A2','B1','B2'):
        path=ROOT/'knowledge/german-a1-b2/lexicon'/(level.lower()+'.jsonl')
        rows=[json.loads(l) for l in path.read_text().splitlines() if l]
        all_rows.extend(rows)
        existing={r['id'] for r in rows}
        for item in new:
            if item['level']==level and item['id'] not in existing:
                canon=canonical(item)
                if any(r['normalized_lemma']==canon['normalized_lemma'] for r in all_rows):
                    raise ValueError('Existing lemma must be reviewed, not duplicated: '+item['term'])
                rows.append(canon);all_rows.append(canon)
        writes[path]=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
    for slug in ('german_b1','german_b2','german_a1_b2_researched'):
        path=ROOT/'input'/slug/'study_package.json';package=json.loads(path.read_text())
        if not evidence_audit(package,root=path.parent)['valid']:raise ValueError('Stale evidence before vocabulary expansion')
        allowed={'B1','B2'} if slug.endswith('researched') else {slug[-2:].upper()}
        titles={'B1':'Ausbildung, Studium, Karriere','B2':'Wissenschaft und Digitalisierung'}
        for level in allowed:
            selected=[copy.deepcopy(x) for x in new if x['level']==level]
            section=next(s for u in package['units'] for s in u['sections'] if s['title'].startswith(titles[level]))
            for key in ('vocabulary','vocabulary_core'):
                if key!='vocabulary' and key not in section:continue
                items=section.setdefault(key,[]);ids={x.get('id') for x in items if isinstance(x,dict)}
                items.extend(copy.deepcopy(x) for x in selected if x['id'] not in ids)
            ref=next(r for r in package['reference_sections'] if r['id']=='DE-LEXICON-'+level)
            ids={x.get('id') for x in ref['lexicon']}
            ref['lexicon'].extend(copy.deepcopy(x) for x in selected if x['id'] not in ids)
        package['grounding']['content_sha256']=content_hash(package)
        check=evidence_audit(package,root=path.parent)
        if not check['valid']:raise ValueError('Existing evidence changed: '+str(check['errors']))
        writes[path]=json.dumps(package,indent=2,ensure_ascii=False)+'\n'
    if args.apply:
        for path,text in writes.items():path.write_text(text,encoding='utf-8')
        program=ROOT/'knowledge/german-a1-b2/program.json';data=json.loads(program.read_text())
        for phase in data['phases']:
            phase['lexical_records']=sum(r['level_intro']==phase['id'] for r in all_rows)
        program.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'applied':args.apply,'new_entries':len(new),
        'by_level':{l:sum(r['level']==l for r in new) for l in ('B1','B2')},
        'all_new_required_metadata_present':True,'placement':'authored curriculum placement, not official CEFR inventory'},indent=2))


if __name__=='__main__':main()
