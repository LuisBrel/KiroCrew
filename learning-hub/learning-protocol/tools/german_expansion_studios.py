"""Maintained contextual use of the new vocabulary, not an official CEFR syllabus."""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import content_hash,audit as evidence_audit


def enrich(package,levels):
    package=copy.deepcopy(package)
    source=ROOT/'knowledge/german-a1-b2/expansion/studios.json'
    data=json.loads(source.read_text())
    for raw in data['studios']:
        if raw['level'] not in levels:continue
        section=next(s for u in package['units'] for s in u['sections'] if s['title'].startswith(raw['section_title']))
        studio=copy.deepcopy(raw);studio.pop('section_title');studio.pop('level')
        nodes=studio.pop('visual_nodes')
        studio['provenance']=data['provenance']
        studio['source_refs']=[{'file':'Vocabulary_Expansion_20260906.md','location':'Retained form-source revision ledger; all scenarios/examples are original authored practice.','role':'supplement'}]
        studio['visuals']=[{'id':studio['id']+'-MAP','kind':'flow',
            'title':studio['title']+' · communication route',
            'purpose':'Organize the specific message without changing its evidential strength.',
            'caption':'Original map of the fictional message. The sequence is a communication plan, not causal evidence.',
            'alt_text':' → '.join(nodes),'nodes':nodes,
            'question':'Which step separates an observation from a proposed explanation or request?',
            'answer':'State only what the fictional passage establishes. A possible cause, a desired refund and an expected duration are not guaranteed facts. Explain the distinction using the actual passage.',
            'source_refs':studio['source_refs']}]
        current={s['id']:s for s in section.get('learning_studios',[])}
        current[studio['id']]=studio;section['learning_studios']=list(current.values())
    package['meta'].setdefault('generated_from',[])
    if 'Vocabulary_Expansion_20260906.md' not in package['meta']['generated_from']:
        package['meta']['generated_from'].append('Vocabulary_Expansion_20260906.md')
    return package


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    sources=json.loads((ROOT/'knowledge/german-a1-b2/expansion/primary-form-sources.json').read_text())
    notes=['# Vocabulary expansion: sources and limits','','Original examples, translations and fictional scenarios are authored educational supplements. B1/B2 placement is a local curriculum decision, not an official CEFR word list.','',
        'Forms adapted from German Wiktionary contributors under CC BY-SA 4.0. Immutable revision references follow. Source-table transcription is not independent expert review of every sense.','']
    notes.extend(r['term']+': '+'; '.join(s['url'] for s in r['dictionary_evidence']['sources']) for r in sources['entries'])
    notes.extend(['','Selected verb classification/usage checks:']+['https://www.duden.de/rechtschreibung/'+s for s in ('abspeichern','verschluesseln','aktualisieren','weiterleiten')])
    for slug,levels in [('german_b1',{'B1'}),('german_b2',{'B2'}),('german_a1_b2_researched',{'B1','B2'})]:
        path=ROOT/'input'/slug/'study_package.json';package=json.loads(path.read_text())
        if not evidence_audit(package,root=path.parent)['valid']:raise ValueError('Pre-existing evidence invalid')
        package=enrich(package,levels)
        package['grounding']['content_sha256']=content_hash(package)
        if not evidence_audit(package,root=path.parent)['valid']:raise ValueError('Existing reviewed context was changed')
        if args.apply:
            path.write_text(json.dumps(package,indent=2,ensure_ascii=False)+'\n')
            (path.parent/'Vocabulary_Expansion_20260906.md').write_text('\n'.join(notes)+'\n')
        print(slug,'expanded studios:',sum(len(s.get('learning_studios',[])) for u in package['units'] for s in u['sections']))


if __name__=='__main__':main()
