"""Assemble maintained German/Python enhancements into unified course contracts.

Authoring data is reviewed text/JSON, not executable generated code. Existing
unit/section IDs are preserved. No learner workspace is read or changed.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    from tools.apply_content_review import correct
    data,changes,retired=correct(data)
    if retired:raise ValueError('Authoring would invalidate reviewed content; apply and journal the correction explicitly first.')
    if data.get('meta',{}).get('target_language')=='de':
        raw=load(ROOT/'knowledge/german-a1-b2/listening-studios.json')
        levels=set(data.get('meta',{}).get('lexical_levels',[]))
        levels.update(unit.get('level') for unit in data.get('units',[]) if isinstance(unit,dict))
        data['listening_studios']=[s for s in raw['studios'] if s['level'] in levels]
        data['listening_policy']={key:raw[key] for key in ('version','provenance','boundary','rubric_source')}
    from tools.claim_evidence import content_hash
    if data.get('grounding'):data['grounding']['content_sha256']=content_hash(data)
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')


def visual(raw, identifier, title, refs, *, answer='', question=''):
    raw=copy.deepcopy(raw)
    raw.update({'id':identifier,'title':title,'purpose':raw.get('purpose','Make the relationship or mechanism visible, then ask the learner to reconstruct it.'),'caption':raw.get('caption','Original teaching diagram. Follow the labelled relationships; it is a schematic, not measured experimental data.'),'source_refs':refs})
    if 'nodes' in raw:
        text='; '.join(n if isinstance(n,str) else n.get('label','')+(': '+n['detail'] if n.get('detail') else '') for n in raw['nodes'])
    elif 'panels' in raw:
        text='; '.join(p.get('label','Matrix')+': '+str(p['values']) for p in raw['panels'])
    else:text=raw.get('alt_text',title)
    raw['alt_text']=raw.get('alt_text',text+'.')
    raw['question']=question or 'Explain the main relationship shown without reading the labels aloud.'
    raw['answer']=answer or 'A correct explanation reconstructs these relationships and justifies them using the lesson: '+text+'.'
    return raw


def german_references(levels, enhancement):
    grammar=load(ROOT/'knowledge/german-a1-b2/grammar/grammar-curriculum.json')
    references=[]
    for level in levels:
        lessons=[]
        for item in grammar['levels'][level]:
            examples=item['examples']
            practice=[]
            for index,ex in enumerate(examples,1):
                practice.append({'question':f"Reconstruct this model in German, then explain the target pattern: {ex['en']}",'answer':ex['de']+' The model illustrates '+item['domain']+'. Meaning-preserving alternatives are acceptable when they demonstrate the same grammatical target.','hint':'Use the domain patterns above; do not copy the model until you have attempted a reconstruction.'})
            practice.append({'question':'Identify and explain the main error to avoid in this domain.','answer':item['common_error']})
            lessons.append({'id':item['id'],'title':item['domain'].title(),'explanation':item['explanation'],'patterns':item['patterns'],'examples':examples,'common_error':item['common_error'],'practice':practice,'transfer':'Produce a new real-life example using this pattern, explain its form and meaning, then repeat with a different context after a delay. A model reconstruction alone does not prove free production.'})
        references.append({'id':'DE-GRAMMAR-'+level,'title':level+' grammar: complete domain reference and targeted checks','introduction':'Every canonical domain is included. The practice is explicitly tied to that domain’s examples rather than borrowing an unrelated first exercise from another lesson. Use this reference alongside the integrated course lessons.','lessons':lessons})
    clinics=[]
    for item in enhancement['clinics']:
        if item['level'] not in levels:continue
        lesson=copy.deepcopy(item)
        if lesson.get('visual'):
            lesson['visuals']=[visual(lesson.pop('visual'),item['id']+'-MAP',item['title'],[{'file':'Unified_Program_Notes.md','location':'German contrast clinics; canonical grammar curriculum and IDS Grammis','role':'supplement'}])]
        clinics.append(lesson)
    references.append({'id':'DE-CONTRAST-CLINICS','title':'Grammar contrast clinics: understand the choice','introduction':'Use these focused lessons when two plausible patterns are being confused. Attempt the controlled checks before the answer key, then transfer to a new situation.','lessons':clinics})
    references.append({'id':'DE-COMMUNICATION','title':'Communication projects and voice-mode scenarios','introduction':'These are authored practice tasks, not official exam papers. The tutor should introduce one new constraint after the first attempt, allow repair and record assistance. Assess listening only when actual audio is supplied.','lessons':[copy.deepcopy(x) for x in enhancement['scenarios'] if x['level'] in levels]})
    lexicon=[]
    for path in sorted((ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl')):
        for line in path.read_text().splitlines():
            if not line.strip():continue
            item=json.loads(line)
            if item['level_intro'] not in levels:continue
            forms=item.get('forms',{})
            lexicon.append({'term':item['lemma'],'meaning':item['meaning'],'pos':item.get('part_of_speech',''),'gender':forms.get('article_or_gender') or '', 'plural':forms.get('plural') or '', 'principal_parts':forms.get('principal_parts') or '', 'auxiliary':forms.get('perfect_auxiliary') or '', 'separable':forms.get('separable'),'reflexive':forms.get('reflexive'), 'morphology_provenance':item.get('morphology_provenance'), 'lexical_details':item.get('lexical_details',{}), 'lexical_review':item.get('lexical_review',{}), 'lexical_completion':item.get('lexical_completion'), 'lexical_form_type':item.get('lexical_form_type'), 'base_infinitive':item.get('base_infinitive'), 'spelling_alias_of':item.get('spelling_alias_of'), 'display_spelling':item.get('display_spelling'), 'dictionary_forms':item.get('dictionary_forms',{}), 'dictionary_evidence':item.get('dictionary_evidence',{}),'forms':forms.get('paradigm') or '', 'comparative':item.get('comparative') or forms.get('comparative'), 'superlative':item.get('superlative') or forms.get('superlative'), 'comparison_scope':item.get('comparison_scope') or forms.get('comparison_scope'), 'case':item.get('government') or '', 'example':item.get('example',''),'example_translation':item.get('example_translation',''),'notes':item.get('notes',''),'id':item['id'],'level':item['level_intro']})
    for level in levels:
        items=[x for x in lexicon if x['level']==level]
        items.sort(key=lambda x:x['term'].casefold())
        references.append({'id':'DE-LEXICON-'+level,'title':level+' vocabulary reference: meanings, forms and context','introduction':'A curriculum vocabulary bank, not a claim to contain every German word or an official universal CEFR vocabulary count. Track recognition, independent production and delayed use separately. Entries retain the canonical forms and their known limitations.','lexicon':items})
    return references


def enrich_german(slug):
    path=ROOT/'input'/slug/'study_package.json';p=load(path)
    enhancement=load(ROOT/'knowledge/german-a1-b2/unified-enhancement.json')
    levels=['A1','A2','B1','B2'] if slug=='german_a1_b2_researched' else [slug.split('_')[-1].upper()]
    p['content_profile']='unified-visual-v1'
    p['reference_sections']=german_references(levels,enhancement)
    p['meta']['source_reproducibility']='Retained research-backed curriculum and locally available canonical grammar/vocabulary; original supplemental teaching authored 2026-09-05. Not an official CEFR certification.'
    if 'Unified_Program_Notes.md' not in p['meta']['generated_from']:p['meta']['generated_from'].append('Unified_Program_Notes.md')
    p['orientation_visual']=visual({'kind':'flow','nodes':[{'label':level,'detail':{'A1':'Basic personal needs and short exchanges','A2':'Routine independence and past events','B1':'Connected explanation and practical negotiation','B2':'Qualified argument, mediation and register'}[level]} for level in levels]},slug+'-ROUTE','Your German learning route',[{'file':'Unified_Program_Notes.md','role':'curriculum'}],question='What evidence—not a page count—would justify moving to the next stage?',answer='Independent level-appropriate communication, changed-context performance and delayed retention across the relevant skills. A single fluent AI conversation is insufficient.')
    for unit in p['units']:
        for section in unit['sections']:
            section['voice_activity']='Use this lesson’s can-do goal and vocabulary in a short exchange. The tutor asks one question, waits, prompts one high-value repair, and changes one detail. Finish by summarizing the exchange without reading the model. Written dialogue alone is not listening evidence.'
    p['meta']['study_guide_intro']='One integrated program with glossary, lessons, grammar, vocabulary, diagrams, practice, answer keys, communication projects and tutor grounding.'
    p=universalize(p,slug)
    if p.get('study_system',{}).get('principle')=='Learn by retrieval and changed-context performance, not by page completion.':
        p['study_system']={
            'principle':'Build communicative ability through retrieval, meaningful input, production, interaction, repair, and changed-context use; completing pages does not establish a CEFR level.',
            'weekly_cadence':['Mix vocabulary/grammar study with reading, writing, interaction, pronunciation, and voice/listening work when real audio is available.'],
            'session_loop':['Retrieve earlier language without looking.','Notice one form or phrase in meaningful context.','Produce it in a controlled task.','Use it in a short exchange or new message.','Repair one high-value error.','Repeat with changed content after a delay.'],
            'progress_rule':['Track receptive understanding and independent production separately; a model dialogue or text-only voice transcript is not listening evidence.'],
            'review_system':['Recycle earlier vocabulary and grammar inside later communicative tasks instead of reviewing isolated lists only.']}
    p['ai_use_policy']={
        'principle':'Use AI as a tutor and conversation scaffold, not as a substitute speaker or automatic level certificate.',
        'allowed':['Model a dialogue, ask one question at a time, explain a grammar contrast, give a progressive hint, and create changed-context practice grounded in this guide.'],
        'learner_must':['Produce target-language answers, repair errors, write without copying, and use real audio when listening or pronunciation is being assessed.'],
        'verification':['Accept meaning-preserving alternatives; separate communication from form; do not infer listening, pronunciation, or CEFR mastery from text conversation alone.']}
    notes=ROOT/'input'/slug/'Unified_Program_Notes.md'
    notes.write_text('# Unified German program supplement\n\nAuthored 2026-09-05. Original teaching synthesis; not an official examination specification.\n\nCanonical scope: knowledge/german-a1-b2/grammar/grammar-curriculum.json and all four canonical lexicon JSONL files. All 55 domains appear in the complete program. The core lessons retain their stable IDs.\n\nReference checks: Council of Europe action-oriented approach https://www.coe.int/en/web/common-european-framework-reference-languages/the-action-oriented-approach ; IDS Grammis finite-verb placement https://grammis.ids-mannheim.de/vggf/2289 ; official Goethe practice portal https://www.goethe.de/de/spr/prf/ueb.html .\n\nThe newly authored contrast clinics distinguish constituent position from word count, spatial destination from mere motion, relative-pronoun function from antecedent case, and reported attribution from proof of doubt.\n\nPractice reconstruction is controlled production, not free-production mastery. Audio and consequential pronunciation/level decisions require appropriate evidence; no audio assessment is claimed by a text-only guide.\n',encoding='utf-8')
    if set(levels) & {'B1','B2'}:
        from tools.german_expansion_studios import enrich as expand_contextual_vocabulary
        p = expand_contextual_vocabulary(p,set(levels))
    from tools.prepare_german_catalogue import apply as organize_lexicon, adapt_record
    all_words=[adapt_record(json.loads(line)) for f in sorted((ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl')) for line in f.read_text().splitlines() if line]
    from tools.add_german_base_verbs import enrich as add_base_lessons, additions as base_entries
    p=add_base_lessons(p,base_entries())
    p=organize_lexicon(p,all_words)
    return path,p


def enrich_python():
    path=ROOT/'input/python_zero_to_ml_ai/study_package.json';p=load(path)
    data=load(ROOT/'knowledge/python-zero-to-ai/unified-enhancement.json')
    p['content_profile']='unified-visual-v1'
    original={str(s['number']):s for u in p['units'] for s in u['sections']}
    for lab in data['foundation_labs']:
        section=original[lab['section']]
        existing={x['id']:x for x in section.get('execution_labs',[])}
        existing[lab['id']]={k:v for k,v in lab.items() if k!='section'}
        section['execution_labs']=list(existing.values())
    for section in original.values():
        if section.get('execution_labs') and not section.get('procedure'):
            section['procedure']=[
                {'step':'1','action':'Predict before running.','write':'Expected output or behavior + one reason.'},
                {'step':'2','action':'Run the reviewed example exactly.','write':'Actual stdout, result, or error.'},
                {'step':'3','action':'Explain the mechanism.','write':'State what each important name, state change, shape, branch, or boundary does.'},
                {'step':'4','action':'Modify one condition.','write':'New prediction, changed code/input, and observed result.'},
                {'step':'5','action':'Debug or test a boundary.','write':'Minimal failing case → cause → fix → regression check.'}]
    p['units']=[u for u in p['units'] if str(u['number']) not in {str(x['number']) for x in data['advanced_units']}]
    refs=[{'file':'Unified_Program_Notes.md','location':'Advanced continuation; retained official technical references','role':'supplement'}]
    for item in data['advanced_units']:
        unit={'number':item['number'],'title':item['title'],'phase_id':item['phase_id'],'objectives':[x['title'] for x in item['sections']],'sections':[],'unit_self_test':[]}
        for i,raw in enumerate(item['sections'],1):
            sn=f"{item['number']}.{i}"
            section={k:copy.deepcopy(v) for k,v in raw.items() if k not in {'question','answer','visual'}}
            section.update({'number':sn,'source_refs':refs,'recall_questions':[{'question':raw['question'],'answer':raw['answer'],'type':'explain'}],'practice_problems':[{'problem':'Apply the lesson to a different bounded example. State the assumptions, expected behavior and one failure case before producing a result.','answer':'A valid solution identifies the relevant mechanism, supplies a concrete changed example and checks it independently. Use the lesson’s explicit calculation or contract as a reference, but do not merely reproduce it. Explain why the chosen failure case violates a stated assumption.','difficulty':'medium'}],'knowledge_gate':{'pass_rule':'Require an independent explanation and a changed-context task; a completed reading is not passing evidence.','independent_tasks':[raw['question']],'explain':raw['key_points'][:2],'debug':['Introduce one concrete violation of a stated invariant and explain how a check detects it.'],'retention':['Repeat a different bounded task after a delay without reading the prior solution.']}})
            section['visuals']=[visual(raw['visual'],'PY-'+sn+'-VIS',raw['title'],refs,question=raw['question'],answer=raw['answer'])]
            section['practice_problems'] = [copy.deepcopy(load(ROOT/'knowledge/python-zero-to-ai/transfer-tasks.json')[sn])]
            unit['sections'].append(section)
            unit['unit_self_test'].append({'question':raw['question'],'answer':raw['answer'],'type':'application'})
        p['units'].append(unit)
    projects=load(ROOT/'knowledge/python-zero-to-ai/project-ladder.json')['projects']
    matrix=load(ROOT/'knowledge/python-zero-to-ai/competency-matrix.json')
    phases=load(ROOT/'knowledge/python-zero-to-ai/program.json')['phases']
    phase_by={x.get('id',x.get('phase_id')):x for x in phases}
    lessons=[]
    for project in projects:
        phase=phase_by.get(project['phase'],{})
        matching=next((x for x in matrix.get('phases',[]) if x.get('phase_id')==project['phase']),{})
        lessons.append({'id':project['id'],'title':project['id']+' · '+project['phase']+' · '+project['title'],'explanation':'Required evidence: '+project['required_evidence'],'patterns':['AI-use boundary: '+project['ai_policy']]+['Competency: '+x for x in matching.get('competencies',[])]+matching.get('observable_evidence',[]),'practice':[{'question':'Explain how your artifact satisfies this project’s evidence contract. Identify the independently produced work, one defect you repaired, and a changed-context task.','answer':project['required_evidence']+' The defense must refer to actual tests and artifacts; a generic verbal assurance is insufficient.'}],'transfer':str(matching.get('knowledge_gate','Repeat a related task independently after a delay.'))})
    p['reference_sections']=[{'id':'PY-COMPLETE-LADDER','title':'The complete P00–P14 project ladder','introduction':'All 15 canonical projects and phase identifiers are preserved. These phase gates complement the detailed lessons; a project title alone is not evidence of completion.','lessons':lessons}]
    p['diagnostic']=[{'question':'What does print(2 + 3 * 4) display? Explain the order of operations.','answer':'14. Multiplication is performed before addition: 3 times 4 is 12, then 2 plus 12 is 14.'},{'question':'Explain the difference between displaying a value with print and returning a value from a function.','answer':'print sends a representation to an output stream; return provides a result to the caller and ends that function call.'}]
    p['orientation_visual']=visual({'kind':'flow','nodes':['Run and trace small programs','Build tested Python applications','Work with data and numerical models','Evaluate ML and neural networks','Build retrieval and bounded agents','Release, observe and recover']},'PY-ROUTE','From first program to production AI',refs)
    p['meta']['source_reproducibility']='Retained official-reference curriculum plus original supplemental lessons. New bounded execution labs are separately tested; not every legacy project or external dependency has been executed in this build.'
    if 'Unified_Program_Notes.md' not in p['meta']['generated_from']:p['meta']['generated_from'].append('Unified_Program_Notes.md')
    (path.parent/'Unified_Program_Notes.md').write_text('# Unified Python program supplement\n\nAuthored 2026-09-05. Preserves the 18 foundation units and canonical P00–P14 project identities. Nine continuation units add concrete mechanisms, examples and visual checks. The 22 new execution labs are bounded authored examples; verification logs are stored separately.\n\nPrimary authorities: https://docs.python.org/3/tutorial/index.html ; https://docs.python.org/3/reference/datamodel.html ; https://numpy.org/doc/stable/user/basics.broadcasting.html ; https://scikit-learn.org/stable/common_pitfalls.html ; https://docs.pytorch.org/docs/stable/notes/randomness.html ; https://docs.pytorch.org/docs/stable/generated/torch.nn.Conv2d.html .\n\nToy calculations explain a mechanism. They do not establish full system performance, security, generalization or production readiness. Library-specific behavior requires the tested version and retained evidence.\n',encoding='utf-8')
    from tools.python_visual_reference import expand
    p = expand(p)
    from tools.apply_completeness_expansion import expand as complete_program
    p, _ = complete_program(p)
    p = universalize(p,'python_zero_to_ml_ai')
    if isinstance(p.get('study_system'),list):
        items=p['study_system'];p['study_system']={'principle':'Progress by independent execution, debugging, transfer, and delayed retention rather than reading alone.','weekly_cadence':[items[0],items[4]],'session_loop':[items[2],items[3]],'review_system':[items[1]],'progress_rule':['Pass a gate only with the evidence required by the corresponding unit/project.']}
    if isinstance(p.get('ai_use_policy'),list):
        items=p['ai_use_policy'];p['ai_use_policy']={'principle':'Increase AI assistance only after you can specify, test, review, debug, and roll back the same work.','allowed':items[1:5],'learner_must':[items[0]],'verification':[items[-1]]}
    return path,p


def other_courses():
    result=[]
    for slug in ('math_analysis','statistics','cloud_computing'):
        path=ROOT/'input'/slug/'study_package.json';p=load(path)
        p['content_profile']='unified-visual-v1'
        p['meta']['source_reproducibility']='Contract-only visual-format migration. The named original university sources are not present in this worktree; no fresh source-edition verification is claimed.'
        refs=[{'file':'retained course contract','role':'curriculum synthesis'}]
        if slug=='math_analysis':
            x=[i/10 for i in range(-30,31)]
            v={'kind':'plot','id':'MATH-QUADRATIC-TANGENT','title':'A function and its tangent at a point','purpose':'Distinguish a function value from its local rate of change.','caption':'Illustrative graph: y = x squared and its tangent y = 2x - 1 at x = 1. This is a calculated example, not measured data.','alt_text':'The parabola and line touch at (1, 1). The line has slope 2 and approximates the parabola locally.','x_label':'x (dimensionless)','y_label':'y (dimensionless)','series':[{'label':'x squared','x':x,'y':[t*t for t in x]},{'label':'tangent at x = 1','x':x,'y':[2*t-1 for t in x]}],'question':'What is the tangent slope at x = 1, and does it equal the function value there?','answer':'The slope is 2, whereas the function value is 1. They represent different quantities.','source_refs':refs}
            p['orientation_visual']=v
        elif slug=='statistics':
            xs=list(range(0,11));probs=[math.comb(10,k)*(.5**10) for k in xs]
            p['orientation_visual']={'kind':'plot','id':'STAT-BINOMIAL','title':'A discrete distribution is not a single outcome','purpose':'Separate an outcome, a probability and a distribution.','caption':'Calculated Binomial(n = 10, p = 0.5) probabilities at integer outcomes. Connecting lines guide the eye; probabilities are defined at the integer points.','alt_text':'Probabilities are symmetric around 5 successes, with smaller probabilities near 0 and 10.','x_label':'Number of successes (count)','y_label':'Probability','series':[{'label':'Binomial probability','x':xs,'y':probs}],'question':'Does the most probable outcome have probability 1?','answer':'No. Five successes is the most probable outcome, but its probability is 252 / 1024, approximately 0.2461.','source_refs':refs}
        elif slug=='cloud_computing':
            p['orientation_visual']=visual({'kind':'flow','nodes':['Define workload and service requirements','Allocate compute, storage and networking','Control identity and access','Observe reliability, capacity and cost','Recover from failure and revise the design']},'CLOUD-DESIGN-LOOP','Cloud design as a lifecycle',refs)
        else:
            p['orientation_visual']=visual({'kind':'flow','nodes':['Clarify the decision and affected people','Separate facts from assumptions','Compare relevant values and obligations','Examine alternatives and consequences','Justify and revisit the decision']},'ETHICS-REASONING','A structure for ethical analysis',refs)
        p=universalize(p,slug)
        result.append((path,p))
    return result



def enrich_preserved_course(slug):
    path=ROOT/'input'/slug/'study_package.json'
    p=universalize(load(path),slug)
    return path,p

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    # Notes are authored only when the explicit apply flag is present.
    if not args.apply:
        print('Planned: expand Python, all German levels and combined program; visually migrate four retained university contracts. Use --apply to write.');return
    changed=[enrich_python()]+[enrich_german(s) for s in ('german_a1','german_a2','german_b1','german_b2','german_a1_b2_researched')]+other_courses()+([enrich_preserved_course('introduction_to_computer_vision')] if (ROOT/'input/introduction_to_computer_vision/study_package.json').is_file() else [])
    for path,p in changed:
        save(path,p)
        print(path.parent.name, 'units=',len(p['units']), 'sections=',sum(len(u['sections']) for u in p['units']), 'references=',len(p.get('reference_sections',[])))


# --- Comprehensive unified-course scaffolding ---------------------------------

def _clip(value, limit=240):
    import re
    text=re.sub(r'\s+',' ',str(value or '')).strip()
    return text if len(text)<=limit else text[:limit-1].rstrip()+'…'


def _first_sentence(value):
    import re
    text=re.sub(r'\s+',' ',str(value or '')).strip()
    match=re.search(r'(?<=[.!?])\s+',text)
    return text[:match.start()+1] if match else text


def _unit_prompt(meta, unit):
    sections='; '.join(str(s.get('number',''))+' '+str(s.get('title','')) for s in unit.get('sections',[]))
    practice='For calculations or code, make me predict and show each step before correction.' if meta.get('course_type') in {'procedural','hybrid'} else 'Make me explain, compare, apply, and justify rather than merely recognize terms.'
    if meta.get('course_type')=='language': practice='Use short target-language turns, wait for my attempt, repair one high-value error, then change one detail. Do not treat written dialogue as listening evidence.'
    return (f"Act as my source-grounded tutor for {meta.get('course_name','this course')}, Unit {unit.get('number','')} — {unit.get('title','')}. "
            f"Stay inside these sections: {sections}. Ask which mode I want: teach, practise, Socratic, test, revise, or role-play. "
            f"{practice} Use the unit objectives and visuals, wait for my answer, hint before giving a complete solution, and distinguish independent work from assisted work. "
            "Finish with a mixed check, the first error to repair, a delayed-review recommendation, and one concrete next action. Do not invent source facts, assessment weights, or mastery.")


def _source_derived_scaffold(section, course_type, previous_title='', next_title=''):
    from tools.pedagogy_quality import clean_generated_scaffolds
    s=copy.deepcopy(section)
    clean_generated_scaffolds(s)
    if not s.get('key_points'):
        s['key_points']=[str(x) for x in (s.get('cando') or s.get('can_do') or []) if str(x).strip()]
        if not s['key_points'] and s.get('summary'):s['key_points']=[s['summary']]
    if not s.get('voice_activity'):
        s['voice_activity']=('Respond one turn at a time; repair one error and change the situation. Text-only work is not listening or pronunciation evidence.' if course_type=='language' else 'Explain the lesson without reading; attempt a changed task and state any assistance used.')
    return s



def universalize(package, slug):
    p=copy.deepcopy(package);p['content_profile']='unified-visual-v1'
    p['meta']['document_layout']='comprehensive-unified'
    p['meta']['document_theme']='learning-protocol-terracotta'
    p['meta']['study_guide_intro']='One comprehensive Learning Protocol guide: glossary first, unit tutor instructions and objectives, rich lessons, purposeful visuals, full worked/model examples, independent practice, separated hints/answers, cumulative assessment, revision, and AI/voice grounding.'
    p.setdefault('study_system',{
        'principle':'Learn by retrieval and changed-context performance, not by page completion.',
        'session_loop':['Retrieve one earlier idea without looking.','Study one bounded concept and its visual.','Explain a worked/model example.','Attempt an independent or changed task.','Correct the first error and record the next review.'],
        'progress_rule':['Independent performance is stronger evidence than recognition or hinted success.'],
        'review_system':['Revisit weak skills after a delay and mix an earlier unit into later sessions.']})
    p.setdefault('ai_use_policy',{
        'principle':'AI may scaffold learning but must not silently replace the learner’s retrieval, implementation, reasoning, or source verification.',
        'allowed':['Explain an available section, ask Socratic questions, give progressive hints, compare an attempt with the model answer, and create changed-context practice grounded in the guide.'],
        'learner_must':['Attempt before checking, explain reasoning, distinguish help used, and perform practical skills in the appropriate medium.'],
        'verification':['Do not infer mastery from fluent conversation, a copied solution, generated code, or an unretrieved source.']})
    previous=''
    for unit in p.get('units',[]):
        if not str(unit.get('tutor_prompt','')).strip(): unit['tutor_prompt']=_unit_prompt(p['meta'],unit)
        sections=unit.get('sections',[])
        for index,section in enumerate(sections):
            nxt=str(sections[index+1].get('title','')) if index+1<len(sections) else ''
            sections[index]=_source_derived_scaffold(section,p['meta'].get('course_type','conceptual'),previous,nxt)
            previous=str(section.get('title',''))
    from tools.learning_design import enrich_design
    from tools.enrich_visual_curricula import enrich
    return enrich(enrich_design(p, slug), slug)


if __name__=='__main__':
    main()
