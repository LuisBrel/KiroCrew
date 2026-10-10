"""Prepare level metadata and explicit form/prerequisite links without renumbering.

All raw source terms remain; corrected display spellings are explicitly attributed.
A repeated spelling form is labelled review rather than counted as a new headword.
"""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.german_lexical import entries, binding
from tools.claim_evidence import audit as evidence_audit, content_hash
from tools.german_catalogue import LEVELS, group, term, Catalogue


def adapt_record(record):
    item=copy.deepcopy(record)
    item.update(term=record.get('lemma',record.get('term','')),
                pos=record.get('part_of_speech',record.get('pos')),
                level=record.get('level_intro',record.get('level')))
    return item


def reference_base(name,forms,url,scope,separable,government):
    details=dict(zip(('present_3sg','preterite_3sg','partizip_ii','auxiliary'),forms))
    details.update(inflection_class='strong / irregular',verb_role='lexical/full verb in this sense',
                   separability=separable,reflexivity='not required in the stated use',government=government,sense_note=scope)
    item={'id':'de.reference.'+name,'term':name,'pos':'verb','meaning':scope,
          'level':'Reference only','lexical_details':details}
    item['lexical_review']={'fields':list(details),'reviewed_on':'2026-09-06','reviewer':'AI-assisted dictionary form/usage review',
        'sources':[url],'binding_sha256':binding(item,details),'scope':'Scoped dictionary-supported forms and author explanation; no CEFR level assigned.'}
    return item


def apply(package,canonical):
    package=copy.deepcopy(package)
    included={r['id']:r for ref in package.get('reference_sections',[]) for r in ref.get('lexicon',[])}
    from collections import defaultdict
    by_name=defaultdict(list)
    for record in canonical:by_name[term(record)].append(record)
    by_term={}
    for name,records in by_name.items():
        verbs=[r for r in records if group(r)=='verb']
        if len(verbs)==1:by_term[name]=verbs[0]
        elif len(records)==1:by_term[name]=records[0]
    if not included:return package
    package['meta']['lexical_layout']='level-wordclass-v2'
    package['meta']['lexical_levels']=[level for level in LEVELS if any(r.get('level')==level for r in included.values())]
    support={}
    specials={
       'geboren':reference_base('gebären',('gebiert / gebärt','gebar','geboren','haben'),'https://www.duden.de/rechtschreibung/gebaeren',
           'Active gebären means give birth. geboren werden / geboren sein describe being born; do not use active haben to replace those constructions.','no','ein Kind gebären (accusative); born: geboren werden/sein'),
       'umgezogen':reference_base('umziehen',('zieht um','zog um','umgezogen','sein'),'https://www.duden.de/rechtschreibung/umziehen_umgezogen',
           'Move residence, intransitive. Clothing changes and transitive transport use different constructions and can take haben.','yes: um|ziehen','umziehen, optionally with destination; not the change-clothes reflexive use')}
    spellings={'waehlen':('wählen','https://www.duden.de/rechtschreibung/waehlen'),
       'spaeter':('später','https://www.duden.de/rechtschreibung/spaeter_kuenftig_irgendwann'),
       'schlieSSlich':('schließlich','https://www.duden.de/rechtschreibung/schlieszlich'),
       'gehoert':('gehört','https://www.duden.de/rechtschreibung/hoeren'),
       'aufgeraeumt':('aufgeräumt','https://www.duden.de/rechtschreibung/aufraeumen'),
       'erzaehlt':('erzählt','https://www.duden.de/rechtschreibung/erzaehlen')}
    def retain(base):
        if base['id'] not in included:support[base['id']]=copy.deepcopy(base)
        return base['id']
    for pointer,item in entries(package):
        if not isinstance(item,dict) or pointer.startswith('/lexical_prerequisites/'):continue
        word=term(item)
        if word in spellings:
            item['display_spelling'],source=spellings[word]
            item['spelling_source']={'url':source,'reviewed_on':'2026-09-06','policy':'Original source spelling retained; display uses inspected standard form.'}
        if word=='spaeter' and 'später' in by_term:
            item['review_of']=retain(by_term['später'])
        if group(item)=='participle':
            base=specials.get(word)
            explicit_alias={'gehoert':'hören','aufgeraeumt':'aufräumen','erzaehlt':'erzählen'}
            if word in explicit_alias:base=by_term.get(explicit_alias[word])
            if not base:
                import re
                found=re.search(r'(?:past )?participle of\s+([^()]+?)(?:\)|$)',str(item.get('meaning','')),re.I)
                if found:base=by_term.get(found.group(1).strip())
            if base and group(base)=='verb':
                item['base_lexical_id']=retain(base)
                item['form_relation']='Partizip II of the explicitly named base in the retained meaning or inspected dictionary.'
    package['lexical_prerequisites']=list(support.values())
    package['lexical_inventory']={level:sorted(r['id'] for r in canonical if r.get('level')==level) for level in package['meta']['lexical_levels']}
    for reference in package.get('reference_sections',[]):
        if reference.get('id','').startswith('DE-LEXICON-'):
            level=reference['id'].split('-')[-1]
            reference['title']=level+' lexical reference — verbs, nouns and other word classes'
    if package.get('grounding'):package['grounding']['content_sha256']=content_hash(package)
    return package


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    canonical=[adapt_record(json.loads(line)) for file in sorted((ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl')) for line in file.read_text().splitlines() if line]
    reports=[]
    for path in sorted((ROOT/'input').glob('german_*/study_package.json')):
        package=json.loads(path.read_text())
        if not evidence_audit(package,root=path.parent)['valid']:raise ValueError('Resolve existing evidence before preparing catalogue: '+str(path))
        updated=apply(package,canonical)
        evidence=evidence_audit(updated,root=path.parent)
        if not evidence['valid']:raise ValueError(evidence['errors'])
        report=Catalogue(updated).report()
        if not report['valid']:raise ValueError(report['errors'])
        if args.apply:path.write_text(json.dumps(updated,indent=2,ensure_ascii=False)+'\n')
        reports.append({'course':path.parent.name,'entries':report['entry_count'],
            'levels':list(report['levels']),'unlinked_participles':report['unlinked_participles'],
            'metadata_pending':report['missing_metadata_entries']})
    print(json.dumps({'applied':args.apply,'courses':reports},indent=2))


if __name__=='__main__':main()
