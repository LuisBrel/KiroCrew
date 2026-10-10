"""Apply maintained reading-design metadata and original practice studios.

Does not infer new facts from a source, execute code, or alter learner state.
The original lesson prose and IDs remain authoritative and are never replaced.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import re
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from tools.annotated_teaching import chunks, normalize, spans, automatic_emphasis, reading_blocks


def _read(path): return json.loads(path.read_text(encoding='utf-8'))


def curated_view(section, spec):
    text=section['explanation']
    if hashlib.sha256(text.encode()).hexdigest()!=spec['source_sha256']:
        raise ValueError('Source changed: review reading-map annotations for section '+str(section['number']))
    pairs=[]
    if spec.get('breaks'):
        positions=[]
        for prefix,title in spec['breaks']:
            if text.count(prefix)!=1: raise ValueError('Reading boundary is absent or ambiguous: '+prefix)
            positions.append((text.index(prefix),title))
        if positions[0][0]!=0 or positions!=sorted(positions): raise ValueError('Reading boundaries must cover source in order')
        for i,(start,title) in enumerate(positions):
            end=positions[i+1][0] if i+1<len(positions) else len(text)
            pairs.append((title,text[start:end].strip()))
    else:
        paragraphs=text.split('\n\n')
        if len(paragraphs)!=len(spec['paragraph_titles']): raise ValueError('Source paragraph count changed')
        pairs=list(zip(spec['paragraph_titles'],paragraphs))
    blocks=[]
    for title,body in pairs:
        parts=chunks(body)
        for i,part in enumerate(parts):
            selected=[]
            for mark in spec.get('highlights',[])+automatic_emphasis(part,section):
                candidate=selected+[mark]
                try: spans(part,candidate)
                except ValueError: continue
                selected=candidate
                if len(selected)==3: break
            block={'text':part,'emphasis':selected}
            if i==0: block['title']=title
            if i==len(parts)-1 and title in spec.get('notes',{}): block['note']=spec['notes'][title]
            blocks.append(block)
    if normalize(' '.join(b['text'] for b in blocks))!=normalize(text): raise ValueError('Reading view did not preserve source')
    return blocks


def enrich_design(package:dict,slug:str) -> dict:
    p=copy.deepcopy(package)
    p['meta']['reading_design']='annotated-reading-v1'
    p['meta']['annotation_policy']='Selective semantic cues over unchanged source prose; labelled studios are original supplemental practice.'
    sections={str(s['number']):s for u in p['units'] for s in u['sections']}
    if slug=='introduction_to_computer_vision':
        mapping=_read(ROOT/'knowledge/document-design/cv-reading-map.json')['sections']
        for number,spec in mapping.items():
            if number not in sections: raise ValueError('Missing canonical CV section '+number)
            sections[number].setdefault('reading_views',{})['explanation']=curated_view(sections[number],spec)
    if slug=='introduction_to_computer_vision':
        from tools.cv_reading_visuals import apply
        apply(sections)
    studios=[]
    if slug=='python_zero_to_ml_ai':
        studios=_read(ROOT/'knowledge/python-zero-to-ai/annotated-studios.json')['studios']
        for studio in studios:
            number=studio['section']
            if number not in sections: raise ValueError('Missing Python studio destination '+number)
            _attach(sections[number],studio)
    if slug in {'german_a1_b2_researched','german_a1','german_a2','german_b1','german_b2'}:
        studios=_read(ROOT/'knowledge/german-a1-b2/annotated-studios.json')['studios']
        if slug!='german_a1_b2_researched': studios=[x for x in studios if x['level'].lower()==slug.split('_')[-1]]
        for studio in studios:
            candidates=[u for u in p['units'] if studio['level'] in u['title'] and 'Capstone' in u['title']]
            target=candidates[-1]['sections'][-1] if candidates else p['units'][-1]['sections'][-1]
            _attach(target,studio)
    for section in sections.values():
        for field in ('summary','explanation','deep_dive'):
            if section.get(field): reading_blocks(section,field)
    if studios:
        origin='Annotated_Studios_20260906.md'
        if origin not in p['meta'].get('generated_from',[]): p['meta'].setdefault('generated_from',[]).append(origin)
    return p


def _attach(section,studio):
    value=copy.deepcopy(studio)
    value.pop('section',None); value.pop('level',None)
    reading_blocks(value,'explanation')
    current=section.setdefault('learning_studios',[])
    for i,existing in enumerate(current):
        if existing['id']==value['id']: current[i]=value; return
    current.append(value)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('courses',nargs='*'); parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    for slug in args.courses or sorted(p.parent.name for p in (ROOT/'input').glob('*/study_package.json')):
        if not re.fullmatch(r'[a-zA-Z0-9_-]+',slug): parser.error('Invalid course name')
        path=ROOT/'input'/slug/'study_package.json'; original=path.read_bytes()
        package=enrich_design(json.loads(original),slug)
        if args.apply:
            backup=ROOT/'output'/slug/'assets/contract_backups'/(hashlib.sha256(original).hexdigest()+'.json')
            backup.parent.mkdir(parents=True,exist_ok=True)
            if not backup.exists(): backup.write_bytes(original)
            path.write_text(json.dumps(package,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
            if 'Annotated_Studios_20260906.md' in package['meta'].get('generated_from',[]):
                (path.parent/'Annotated_Studios_20260906.md').write_text('# Original annotated practice studios\n\nAuthored 2026-09-06. See knowledge/python-zero-to-ai/annotated-studios.json or knowledge/german-a1-b2/annotated-studios.json for complete original content, primary reference URLs and exact code-output or model-response contracts.\n\nThese are supplemental practice, not official exam items, empirical performance results, or evidence of learner mastery. The base course text and identifiers are unchanged.\n',encoding='utf-8')
        print(json.dumps({'course':slug,'applied':args.apply,'studios':sum(len(s.get('learning_studios',[])) for u in package['units'] for s in u['sections'])}))


if __name__=='__main__': main()
