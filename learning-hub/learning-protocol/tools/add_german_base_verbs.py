"""Fill explicit missing infinitive prerequisites with bounded source-backed records."""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.german_lexical import binding,project
from tools.claim_evidence import audit as evidence_audit,content_hash
from tools.prepare_german_catalogue import adapt_record,apply as organize


def additions():
    raw=json.loads((ROOT/'knowledge/german-a1-b2/base-verb-additions.json').read_text())
    rows=[]
    for item in raw['entries']:
        word=item['term'];details=copy.deepcopy(item['fields'])
        record={'id':'de.'+item['level'].lower()+'.base.'+word,
            'lemma':word,'normalized_lemma':word.lower(),'meaning':item['meaning'],
            'part_of_speech':'verb','authored_pos':'verb','level_intro':item['level'],
            'default_learning_status':'not-started','theme_tags':['daily-life','base-verb','past-event'],
            'example':item['example'],'example_translation':item['example_translation'],
            'notes':details['sense_note'],'lexical_details':details,'morphology_provenance':'scoped-dictionary-review',
            'source_refs':[item['source_url']],'rights':'Original teaching gloss/example; inspected dictionary form facts and scoped categories.'}
        record['forms']={'article_or_gender':None,'plural':None,
            'principal_parts':' – '.join(details[k] for k in ('present_3sg','preterite_3sg','partizip_ii')),
            'perfect_auxiliary':details['auxiliary'],'separable':details['separability'].startswith('yes'),
            'reflexive':False,'paradigm':None}
        record['lexical_review']={'fields':list(details),'reviewer':'AI-assisted scoped dictionary/usage review',
            'reviewed_on':item['reviewed_on'],'sources':[item['source_url']],
            'binding_sha256':binding(record,details),'scope':item['review_basis']}
        record['missing_required_metadata']=project(record)['missing']
        if record['missing_required_metadata'] or project(record)['errors']:
            raise ValueError('Incomplete new base-verb record: '+word)
        rows.append(record)
    return rows


# Match retained section titles rather than renumbering either course variant.
SECTION_PREFIX={
    'sagen':'Begrüßung und Vorstellung','verstehen':'Begrüßung und Vorstellung',
    'anrufen':'Tagesablauf und Uhrzeit','treffen':'Hobbys und regelmäßige Verben',
    'laufen':'Hobbys und regelmäßige Verben','sehen':'Hobbys und regelmäßige Verben',
    'einkaufen':'Im Geschäft: Artikel und Akkusativ','geben':'Im Geschäft: Artikel und Akkusativ',
    'bleiben':'Wohnung und Möbel','regnen':'Tagesablauf und Uhrzeit',
    'warten':'Wegbeschreibung und Präpositionen','vergessen':'Tagesablauf und Uhrzeit',
    'wachsen':'Das Perfekt: über Vergangenes sprechen','passieren':'Das Perfekt: über Vergangenes sprechen',
    'verlieren':'Reisen, Wege, Verkehrsmittel','erzählen':'Das Perfekt: über Vergangenes sprechen',
}


def enrich(package,records):
    package=copy.deepcopy(package)
    levels={r['id'].split('-')[-1] for r in package.get('reference_sections',[]) if r.get('id','').startswith('DE-LEXICON-')}
    for record in records:
        level=record['level_intro']
        if level not in levels:continue
        item=adapt_record(record)
        reference=next(r for r in package['reference_sections'] if r['id']=='DE-LEXICON-'+level)
        existing={r['id']:r for r in reference['lexicon']}
        if item['id'] in existing:
            # Later layout enrichment is additive and is not a new linguistic claim.
            for key in ('meaning','lexical_details','example','example_translation'):
                if existing[item['id']].get(key)!=item.get(key):raise ValueError('New entry drift: '+item['term'])
        else:reference['lexicon'].append(copy.deepcopy(item))
        candidates=[s for u in package['units'] for s in u['sections'] if s['title'].startswith(SECTION_PREFIX[item['term']])]
        if len(candidates)!=1:raise ValueError('Exact lesson placement not resolved: '+item['term'])
        section=candidates[0]
        for key in ('vocabulary','vocabulary_core'):
            if key!='vocabulary' and key not in section:continue
            rows=section.setdefault(key,[])
            if not any(r.get('id')==item['id'] for r in rows if isinstance(r,dict)):
                rows.append(copy.deepcopy(item))
    practice=json.loads((ROOT/'knowledge/german-a1-b2/base-verb-practice.json').read_text())
    selected=[copy.deepcopy(l) for l in practice['lessons'] if l['level'] in levels]
    if selected:
        extra={'id':'DE-BASE-FORM-PRACTICE','title':'Base verbs and participles — progressive reconstruction practice',
               'introduction':practice['provenance'],'lessons':selected}
        existing=next((r for r in package['reference_sections'] if r.get('id')==extra['id']),None)
        if existing is not None:
            if existing!=extra:raise ValueError('Existing base-form practice differs; explicit review required')
        else:package['reference_sections'].append(extra)
    return package


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();new=additions();writes={};canonical=[];added=[]
    for level in ('A1','A2','B1','B2'):
        path=ROOT/'knowledge/german-a1-b2/lexicon'/(level.lower()+'.jsonl')
        rows=[json.loads(line) for line in path.read_text().splitlines() if line]
        for item in new:
            if item['level_intro']!=level:continue
            same=[r for r in rows if r['id']==item['id']]
            if same:
                if any(same[0].get(k)!=item.get(k) for k in ('lemma','meaning','lexical_details')):
                    raise ValueError('Refuse to overwrite a changed canonical entry')
            else:
                if any(r['lemma'].lower()==item['lemma'].lower() for r in rows):
                    raise ValueError('Existing lemma needs a sense review, not duplication: '+item['lemma'])
                rows.append(item);added.append(item['id'])
        canonical.extend(rows)
        writes[path]=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
    reports=[]
    for path in sorted((ROOT/'input').glob('german_*/study_package.json')):
        package=json.loads(path.read_text())
        if not evidence_audit(package,root=path.parent)['valid']:raise ValueError('Existing evidence is stale: '+str(path))
        updated=organize(enrich(package,new),[adapt_record(r) for r in canonical])
        if updated.get('grounding'):updated['grounding']['content_sha256']=content_hash(updated)
        check=evidence_audit(updated,root=path.parent)
        if not check['valid']:raise ValueError('Existing claim context changed: '+str(check['errors']))
        from tools.german_catalogue import Catalogue
        report=Catalogue(updated).report()
        if not report['valid'] or report['unlinked_participles']:
            raise ValueError('Unresolved catalogue links: '+str(report['errors'])+str(report['unlinked_participles']))
        writes[path]=json.dumps(updated,indent=2,ensure_ascii=False)+'\n'
        reports.append({'course':path.parent.name,'entries':report['entry_count'],'unlinked_participles':0})
    program=ROOT/'knowledge/german-a1-b2/program.json';data=json.loads(program.read_text())
    for phase in data['phases']:
        phase['lexical_records']=sum(r['level_intro']==phase['id'] for r in canonical)
    writes[program]=json.dumps(data,indent=2,ensure_ascii=False)+'\n'
    if args.apply:
        # All validation occurs before any write. Retry is idempotent.
        import os,tempfile
        for path,text in writes.items():
            if path.read_text()==text:continue
            fd,temp=tempfile.mkstemp(prefix='.'+path.name,dir=path.parent)
            try:
                with os.fdopen(fd,'w',encoding='utf-8') as stream:stream.write(text)
                os.replace(temp,path)
            finally:Path(temp).unlink(missing_ok=True)
    print(json.dumps({'applied':args.apply,'new_ids':added,'canonical_records':len(canonical),'courses':reports},indent=2))


if __name__=='__main__':main()
