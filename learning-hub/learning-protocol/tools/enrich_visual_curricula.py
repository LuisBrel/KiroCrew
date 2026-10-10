"""Apply maintained teaching notes, inspectable illustrations and original studios.

Only recognized generated boilerplate is removed. Core source explanations,
original exercises, official unit/section IDs and learner state are preserved.
The resulting contract records both source hashes and removed scaffold hashes.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from tools.pedagogy_quality import clean_generated_scaffolds


def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))

def fingerprint(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def scene(kind,identifier,title,description,question,answer,*,placement=True,caption=None):
    result={'id':identifier,'kind':kind,'scene_revision':'v1','title':title,
        'purpose':'Inspect a concrete representation and distinguish what the model does and does not establish.',
        'caption':caption or 'Original synthetic schematic, not to scale and not measured model performance.',
        'alt_text':description,'question':question,'answer':answer,
        'source_refs':[{'file':'Visual_Teaching_20260906.md','role':'supplement'}]}
    if placement:result['placement']={'field':'explanation','after_block':0}
    return result

CV_SCENES={
 '1.1':[scene('eye_optics','CV-EYE-OPTICS','From incoming light to interpretation',
   'An eye cross-section labels cornea, pupil, lens and retina. An arrow connects retinal output to neural interpretation. The camera analogy separates optics, sensing and software; it is functional rather than a complete biological equivalence.',
   'A card is sharply imaged but assigned the wrong rank. Which distinction in the illustration guides the first diagnosis?',
   'Check that the actual resized model input retains the rank marks. If it does, investigate recognition rather than assuming optical focus is the cause. Capture and interpretation are different stages.'),
   scene('acquisition_comparison','CV-ACQUISITION-LOSS','The image can lose evidence before recognition',
   'Three synthetic card-like patches show retained detail, defocus blur and clipped bright values. They are transformations of the same original pattern.',
   'Why is more classifier computation not a guaranteed repair for a clipped or blurred input?',
   'Distinct scene information may already have become indistinguishable in the recorded input. A later model cannot uniquely recover information never retained without additional assumptions.',placement=False)],
 '1.3':[scene('sampling_grid','CV-BAYER-PLANES','Raw colour samples are not complete RGB pixels',
   'A repeating red-green/green-blue sensor-filter mosaic is contrasted with three reconstructed colour planes. A demosaicing arrow denotes estimating missing channels.',
   'Does each raw Bayer site independently measure three RGB values?',
   'No. The filtered site measures a limited spectral response; reconstruction estimates the other components using additional assumptions and neighbouring measurements.')],
 '2.2':[scene('frequency_pair','CV-FREQUENCY-PICTURE','See spatial frequency before calculating it',
   'Two equal-width strips contain 3 and 15 grayscale cycles. The second changes intensity more rapidly across the same interval.',
   'Which strip would stronger low-pass smoothing tend to attenuate more, and why?',
   'The strip with 15 cycles has higher spatial frequency, so a low-pass response that attenuates that band reduces its variation more. The exact effect depends on the filter.')],
 '4.2':[scene('metric_grid','CV-METRICS-PICTURE','Different denominators answer different questions',
   'A labelled confusion grid has eight true positives, two false positives, four false negatives and sixteen true negatives. Rows denote predictions and columns actual classes.',
   'Why are precision and recall not the same fraction for these counts?',
   'Precision is 8/10 because it conditions on predicted positives. Recall is 8/12 because it conditions on actual positives.')],
}

PY_SCENES={
 '5.1':scene('stack_frames','PY-CALL-STACK-PICTURE','Separate the state of a call from its returned value',
   'A synthetic module rate of 2 is used by subtotal(3) to produce local value 6. Return passes the value back through price(3) to the module.',
   'Does returning a value rebind a global name with the same spelling as a local variable?',
   'No. Returning supplies a value to the caller; local bindings and the caller’s assignment are separate operations.'),
 '14.1':scene('data_split','PY-FIT-BOUNDARY-PICTURE','Fit on training data; apply to held-out data',
   'Training, validation and final-test groups are separate. The fitted statistic originates only from the training group.',
   'Where should a scaler learn its mean for the stated held-out evaluation?',
   'From the training data only. Reuse that stored statistic when transforming validation and test data.')
}


def attach(section, item):
    items=section.setdefault('learning_studios',[])
    for i,existing in enumerate(items):
        if existing['id']==item['id']:items[i]=copy.deepcopy(item);return
    items.append(copy.deepcopy(item))


def enrich(package:dict,slug:str,root:Path=ROOT) -> dict:
    p=copy.deepcopy(package);p['meta']['teaching_design']='concept-specific-v2'
    p['meta']['visual_design']='illustrated-learning-v2'
    p['meta']['proofing_language']='de-DE' if p['meta'].get('language')=='de' else 'en-GB'
    note_bank=load(root/'knowledge/document-design/concept-teaching-notes.json')['courses']
    notes=note_bank.get(slug,{})
    if slug in {'german_a1','german_a2','german_b1','german_b2'}:
        combined=load(root/'input/german_a1_b2_researched/study_package.json')
        title_notes={sec['title']:note_bank['german_a1_b2_researched'][sec['number']] for unit in combined['units'] for sec in unit['sections'] if sec['number'] in note_bank['german_a1_b2_researched']}
        notes={sec['number']:title_notes[sec['title']] for unit in p['units'] for sec in unit['sections'] if sec['title'] in title_notes}
    sections={str(s['number']):s for u in p['units'] for s in u['sections']}
    for number,s in sections.items():
        original={f:s.get(f) for f in ('number','title','summary','explanation','deep_dive','source_refs')}
        removed=clean_generated_scaffolds(s)
        history=s.setdefault('generated_scaffold_replacements',[])
        seen={x['sha256'] for x in history}
        for row in removed:
            item={'field':row['field'],'sha256':fingerprint(row['text']),'reason':'Recognized circular/generated filler removed; source teaching retained.'}
            if item['sha256'] not in seen:history.append(item);seen.add(item['sha256'])
        if number in notes:
            for field,value in notes[number].items():
                if field not in s or s.get('teaching_note_provenance'): s[field]=copy.deepcopy(value)
            s['teaching_note_provenance']={'kind':'authored pedagogical synthesis','basis':'retained lesson and linked course concepts',
                'source_fields_sha256':fingerprint(original),'record':'knowledge/document-design/concept-teaching-notes.json'}
        s['teaching_mode']='language' if p['meta'].get('course_type')=='language' else ('procedure' if s.get('procedure') or s.get('formulas') else 'concept')
        if slug.startswith('python_'):s['teaching_mode']='programming'
        additions=CV_SCENES.get(number,[]) if slug=='introduction_to_computer_vision' else ([PY_SCENES[number]] if slug=='python_zero_to_ml_ai' and number in PY_SCENES else [])
        index={v['id']:v for v in s.get('visuals',[])}
        for v in additions:
            v=copy.deepcopy(v)
            if v.get('placement') and not s.get(v['placement']['field']):
                if s.get('summary'): v['placement']={'field':'summary','after_block':0}
                else: v.pop('placement',None)
            index[v['id']]=v
        if index:s['visuals']=list(index.values())
    if slug=='python_zero_to_ml_ai':
        for studio in load(root/'knowledge/python-zero-to-ai/visual-studios.json')['studios']:
            item=copy.deepcopy(studio); number=item.pop('section');attach(sections[number],item)
    if slug.startswith('german_'):
        corpus=load(root/'knowledge/german-a1-b2/visual-studios.json')['studios']
        for studio in corpus:
            level=studio['level']
            if slug!='german_a1_b2_researched' and slug.rsplit('_',1)[-1].upper()!=level:continue
            matching=[u for u in p['units'] if level in u['title'] and 'Capstone' in u['title']]
            target=matching[-1]['sections'][-1] if matching else p['units'][-1]['sections'][-1]
            item=copy.deepcopy(studio);item.pop('level');attach(target,item)
    sources=p['meta'].setdefault('generated_from',[])
    if 'Visual_Teaching_20260906.md' not in sources:sources.append('Visual_Teaching_20260906.md')
    return p


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('courses',nargs='*');parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    for slug in args.courses or sorted(p.parent.name for p in (ROOT/'input').glob('*/study_package.json')):
        if not re.fullmatch(r'[A-Za-z0-9_-]+',slug):parser.error('Invalid course slug')
        path=ROOT/'input'/slug/'study_package.json';old=path.read_bytes();result=enrich(json.loads(old),slug)
        if args.apply:
            backup=ROOT/'output'/slug/'assets/contract_backups'/(hashlib.sha256(old).hexdigest()+'.json')
            backup.parent.mkdir(parents=True,exist_ok=True)
            if not backup.exists():backup.write_bytes(old)
            path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
            (path.parent/'Visual_Teaching_20260906.md').write_text(
                '# Illustrated teaching supplement\n\nOriginal pedagogical synthesis and synthetic visual practice, 2026-09-06. '
                'Core source explanations and existing exercise IDs are preserved. Recognized generated boilerplate is replaced or removed; '
                'the contract records hashes of those replaced fields. Original figures are schematic, not empirical data. '
                'Image assets require an explicit local file, hash, licence and attribution; the renderer does not fetch the internet.\n\n'
                'Primary checks: National Eye Institute https://www.nei.nih.gov/learn-about-eye-health/healthy-vision/how-eyes-work ; '
                'Python https://docs.python.org/3.12/tutorial/classes.html ; https://docs.python.org/3.12/tutorial/errors.html ; '
                'IDS Grammis https://grammis.ids-mannheim.de/progr%40mm/6858 ; https://grammis.ids-mannheim.de/terminologie/183 .\n'
                'Supplemental studios retain their own exact reference and answer contracts. No official assessment or learner mastery is implied.\n',encoding='utf-8')
        print(json.dumps({'course':slug,'applied':args.apply,'curated_notes':sum('teaching_note_provenance' in s for s in sections_of(result)),
                          'studios':sum(len(s.get('learning_studios',[])) for s in sections_of(result))}))


def sections_of(p):return [s for u in p['units'] for s in u['sections']]

if __name__=='__main__':main()
