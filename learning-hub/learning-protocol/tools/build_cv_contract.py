"""Compile the reviewed CV lessons against the supplied local source inventory.

No previous generated study pack is an authoring source. Original PDFs and
transcripts remain local. This command writes only the CV course contract,
configuration and internal source reconciliation. Use --repair-authoring-json
once to canonicalize reviewed JSON strings containing literal newlines.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from tools.enrich_unified_courses import visual
from tools.course_intake import build_intake

BOOK = '001-2024-1018_DLBAIICV01_Course_Book.pdf'
SLUG = 'introduction_to_computer_vision'

CORRECTIONS = [
 ('1.3', 'Image array dimensions', 'A conventional grayscale image is H×W; a conventional channel-last colour image is H×W×C. A flattened vector is an alternative representation, not the definition of grayscale.'),
 ('2.1', 'Linearity and shift invariance', 'Linearity preserves weighted sums. Shift invariance means a spatially shifted input produces the corresponding shifted output; a constant offset is not the definition.'),
 ('2.3', 'Gaussian normalization', 'The continuous 1D normalization is 1/(sqrt(2π)σ); the isotropic 2D normalization is 1/(2πσ²). A finite discrete kernel needs its own normalization.'),
 ('3.1', 'Curvature and scale', 'Laplacian, gradient magnitude and Hessian determinant are different. A mixed derivative is not the sum of first derivatives. Normalizing each second derivative by σ² scales a 2×2 Hessian determinant by σ⁴.'),
 ('3.1', 'Difference-of-Gaussians counterexample', 'Different normalized Gaussian scales can still have zero difference on a constant interior image.'),
 ('3.2', 'Second-difference sign', 'The centred second difference at unit spacing is right - 2×centre + left. Test on a constant or ramp.'),
 ('3.2', 'Canny mechanism', 'Smoothing, first-derivative gradients, non-maximum suppression and hysteresis are distinct from a second-derivative zero-crossing method.'),
 ('3.3', 'FAST criterion', 'A variant-specific contiguous arc is required. A few selected ring samples are a rejection shortcut, not the complete corner criterion.'),
 ('3.3', 'Structure tensor versus Hessian', 'Harris uses first-derivative products. A Hessian contains second derivatives.'),
 ('4.1', 'Neural terminology', 'Weights and additive biases are learned parameters; architecture and learning rate are configuration choices. A CNN is an ANN. Dropout is not permanent deletion.'),
 ('4.2', 'Prediction unit', 'An image/crop class is different from a pixelwise semantic map. Nonparametric and unsupervised methods are not assumption-free.'),
 ('4.3', 'DeepLab version attribution', 'The encoder–decoder with atrous separable convolution is associated with DeepLabv3+, distinguished from DeepLabv3.'),
 ('4.4', 'Time-sensitive model ranking', 'The supplied edition’s YOLOv5 latest-version wording is historical, not a current ranking.'),
 ('5.1–5.3', 'Temporal evidence', 'Flow is apparent image motion; predictions during occlusion are not observations. Deep models still require specified sampling, preprocessing and evaluation.'),
]
PRIMARY_CHECKS = [
 ('OpenCV Canny tutorial', 'https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html'),
 ('OpenCV FAST tutorial', 'https://docs.opencv.org/4.x/df/d0c/tutorial_py_fast.html'),
 ('DeepLabv3 primary paper', 'https://arxiv.org/abs/1706.05587'),
 ('DeepLabv3+ primary paper', 'https://arxiv.org/abs/1802.02611'),
 ('scikit-learn leakage guidance', 'https://scikit-learn.org/stable/common_pitfalls.html'),
 ('NumPy array documentation', 'https://numpy.org/doc/stable/user/absolute_beginners.html'),
]


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def preset(name):
    if name in {'neural_network','segmentation','unet','detection','tracking'}:
        return {'kind':name, 'caption':'Original synthetic teaching illustration, not measured data or a layer-exact production architecture.'}
    if name in ('spatial_frequency', 'frequency'):
        xs=[i/8 for i in range(129)]
        return {'kind':'plot','x_label':'Position (pixels)','y_label':'Intensity deviation (arbitrary units)','series':[{'label':'1 cycle in 16 pixels','x':xs,'y':[math.sin(2*math.pi*x/16) for x in xs]},{'label':'4 cycles in 16 pixels','x':xs,'y':[math.sin(2*math.pi*4*x/16) for x in xs]}]}
    if name in ('gaussian_scales','gaussian'):
        xs=[i/20 for i in range(-100,101)]
        return {'kind':'plot','x_label':'Offset (pixels)','y_label':'Normalized 1D density (per pixel)','series':[{'label':f'sigma = {sigma}','x':xs,'y':[math.exp(-x*x/(2*sigma*sigma))/(math.sqrt(2*math.pi)*sigma) for x in xs]} for sigma in (0.6,1.5)]}
    if name=='edge_profiles':
        xs=list(range(13))
        return {'kind':'plot','x_label':'Position (pixels)','y_label':'Intensity (arbitrary units)','series':[{'label':'Step','x':xs,'y':[0 if x<6 else 1 for x in xs]},{'label':'Ramp','x':xs,'y':[max(0,min(1,(x-3)/6)) for x in xs]},{'label':'Ridge','x':xs,'y':[1 if 4<=x<=8 else 0 for x in xs]}]}
    if name=='trajectory_plot':
        xs=[0,0.2,0.4,0.6]
        return {'kind':'plot','x_label':'Time (seconds)','y_label':'Horizontal image position (pixels)','series':[{'label':'Illustrative constant-velocity model','x':xs,'y':[10+20*x for x in xs]}]}
    if name=='morphology':
        return {'kind':'matrix','panels':[{'label':'One original foreground pixel','values':[[int(r==2 and c==2) for c in range(5)] for r in range(5)]},{'label':'One dilation: 9 pixels','values':[[int(1<=r<=3 and 1<=c<=3) for c in range(5)] for r in range(5)]},{'label':'One erosion: no pixels','values':[[0]*5 for _ in range(5)]}], 'caption':'Dilation and erosion are each applied to the original with a centred 3×3 square; zeros outside the image. They are not consecutive operations.'}
    if name=='neural_network':
        return {'kind':'flow','nodes':[{'label':'Inputs','detail':'2 and -1'},{'label':'Affine calculation','detail':'0.5×2 + 1×(-1) + 1 = 1'},{'label':'ReLU','detail':'max(0, 1) = 1'},{'label':'Squared error against target 3','detail':'(1 - 3)² = 4'}]}
    if name=='segmentation':
        return {'kind':'matrix','panels':[{'label':'Semantic mask: same class','values':[[0,1,1,0,1,1],[0,1,1,0,1,1],[0,0,0,0,0,0]]},{'label':'Instance IDs: two objects','values':[[0,1,1,0,2,2],[0,1,1,0,2,2],[0,0,0,0,0,0]]}], 'caption':'Synthetic two-object example. The semantic mask uses the same class for both objects; instance IDs distinguish them. Values are labels, not brightness measurements.'}
    if name=='unet':
        return {'kind':'flow','nodes':[{'label':'Input and early features','detail':'High spatial resolution'},{'label':'Encoder','detail':'Gather context while reducing spatial resolution'},{'label':'Decoder plus skip information','detail':'Combine deeper context with corresponding spatial features'},{'label':'Spatial prediction','detail':'Class scores aligned with image positions'}], 'caption':'Conceptual encoder–decoder description. Skip information joins matching resolutions; the drawing is not a layer-exact implementation.'}
    if name=='detection':
        return {'kind':'matrix','panels':[{'label':'Class + box A: x=[0,4], y=[0,3]','values':[[1,1,1,1,0,0],[1,1,1,1,0,0],[1,1,1,1,0,0],[0,0,0,0,0,0]]},{'label':'Class + box B: x=[2,6], y=[1,4]','values':[[0,0,0,0,0,0],[0,0,1,1,1,1],[0,0,1,1,1,1],[0,0,1,1,1,1]]}], 'caption':'Raster illustration of two coordinate extents. Four cells overlap; each box covers twelve cells. Detection also supplies an object class, not only a mask of a box.'}
    if name=='tracking':
        return {'kind':'sequence','nodes':[{'label':'Frame at t = 0','detail':'Track A observed at x = 10'},{'label':'Frame at t = 0.2 s','detail':'Track A observed at x = 14'},{'label':'Prediction at t = 0.4 s','detail':'x = 18 under constant velocity; not yet observed'}]}
    raise ValueError('Unknown CV visual preset: '+name)


def compile_course(repair=False):
    course=ROOT/'input'/SLUG; assets=ROOT/'output'/SLUG/'assets'
    if not (course/'sources').is_dir():
        raise SystemExit('Supply the authorized CV source archive through archive_sources.import_course_archive first.')
    assets.mkdir(parents=True,exist_ok=True)
    # This is our intake metadata, not an original teaching source.
    old=course/'source_intake.json'
    if old.is_file():
        target=assets/'archive_source_inventory.json'
        if target.exists() and target.read_bytes()!=old.read_bytes():
            raise ValueError('Archive inventory differs; reconcile before replacing.')
        old.replace(target)
    names=['unit-1.json','unit-2.json','unit-3.json','units-4-5.json']
    units=[]
    for name in names:
        path=ROOT/'knowledge/computer-vision'/name
        text=path.read_text()
        if repair:
            write_json(path,json.loads(text,strict=False))
        data=json.loads(path.read_text())
        units.extend(data.get('units',[data]))
    units.sort(key=lambda u:int(u['number']))
    if [str(u['number']) for u in units]!=['1','2','3','4','5']:
        raise ValueError('CV must have exactly the five source-book units.')
    section_numbers=[s['number'] for u in units for s in u['sections']]
    if section_numbers!=['1.1','1.2','1.3','2.1','2.2','2.3','3.1','3.2','3.3','4.1','4.2','4.3','4.4','5.1','5.2','5.3']:
        raise ValueError('CV hierarchy differs from the supplied book.')
    notes=['# Source reconciliation — Introduction to Computer Vision','',
        'Source edition: supplied 2024 IU course book. Original source files remain local. The generated prior study_pack is excluded. Corrections below distinguish a technical correction from an optional curriculum extension.','',
        'PDF locators count the cover as page 1; the supplied book’s printed page is two smaller. Supporting lectures are mapped to their relevant unit. A mapped source is accounted for, not a claim that every sentence is quoted or every illustration reproduced.','',
        '## Technical corrections','']
    for section,title,body in CORRECTIONS: notes.extend([f'### {section} — {title}',body,''])
    notes.extend(['## Primary reference checks','Checked during the 2026-09-05 rebuild. Version-specific behaviour remains tied to the named source, not a universal latest-version claim.',''])
    for title,url in PRIMARY_CHECKS:notes.append(f'- {title}: {url}')
    (course/'Source_Reconciliation.md').write_text('\n'.join(notes)+'\n',encoding='utf-8')
    config=['# Introduction to Computer Vision','', 'Course Code: DLBAIICV01','Course Type: hybrid','Assessment: supplied course book describes unit checks and a final examination; exact current exam weights and format are not supplied.','', '## Required structure','']
    config.extend(f"- {s['number']} {s['title']}" for u in units for s in u['sections'])
    config.extend(['','## Output','One unified Study_Guide.docx with glossary first, integrated teaching/examples/practice, visual resources, separated answers, revision and tutor grounding. Original sources and previous outputs must not be confused.'])
    (course/'COURSE_PROJECT.md').write_text('\n'.join(config)+'\n',encoding='utf-8')
    manifest=build_intake(SLUG,assets/'intake')
    source_entries=[x for x in manifest['sources'] if x.get('role') not in {'course_config','archive_container'}]
    errors=[x for x in source_entries if x['status']!='extracted']
    if errors: raise ValueError('Unresolved source extraction: '+str([(x['path'],x['status']) for x in errors]))
    lookup={}
    for source in source_entries:
        name=Path(source['path']).name
        if name in lookup:raise ValueError('Ambiguous source basename: '+name)
        lookup[name]=source['path']
    if BOOK not in lookup:raise ValueError('The supplied course book is missing.')
    transcript_groups={
      '1':['en-The Human Visual System.txt','en-The Pinhole Camera.txt','en-Image Sensors.txt','en-Vision Fundamentals.txt'],
      '2':['en-Image Filtering.txt','en-Image Filtering (1).txt'],
      '3':['en-Blobs, Edges and Lines.txt','en-Regions of Interests.txt','en-Morphological Interest Regions.txt','en-Low-Level Vision.txt'],
      '4':['en-ANN Structure.txt','en-Machine Learning and Deep Learning.txt','en-Image Classification.txt','en-Image Classification Techniques.txt','en-Applications Image Classification.txt','en-High-Level Vision.txt'],
      '5':['en-Video.txt','en-Object Tracking.txt']}
    slide_groups={'1':['101.pdf','Unit1-Slides.pdf'],'2':['201.pdf','Unit2-Slides.pdf'],'3':['Unit3-Slides.pdf','Unit4-Slides.pdf'],'4':['Unit5-Slides.pdf'],'5':['Unit6-Slides.pdf']}
    for unit in units:
        un=str(unit['number'])
        for section in unit['sections']:
            sn=section['number']
            printed=section.pop('book_pages',None)
            pages=section.pop('pdf_pages',None)
            if printed:
                nums=[int(x) for x in printed.replace('–','-').split('-')]
                pages='–'.join(str(x+2) for x in nums)
            refs=[{'file':lookup[BOOK],'pages':pages,'location':'Printed pages '+printed if printed else 'PDF page numbering; cover = 1','role':'primary'}]
            for name in slide_groups[un]+transcript_groups[un]:
                if name not in lookup:raise ValueError('Supporting source missing: '+name)
                entry=next(x for x in source_entries if x['path']==lookup[name])
                refs.append({'file':lookup[name],'location':f"Slides 1–{entry['pages']}; unit-level supporting lecture" if name.endswith('.pdf') else 'Complete transcript; unit-level supporting explanation','role':'supporting'})
            refs.append({'file':'Source_Reconciliation.md','location':sn+'; technical correction and primary-reference ledger','role':'technical reconciliation'})
            section['source_refs']=refs;section.pop('support',None)
            raw_visuals=section.pop('visuals',[])
            if section.get('visual'):raw_visuals.append(section.pop('visual'))
            for key in ('visual_key','extra_visual_key'):
                if section.get(key):
                    name=section.pop(key);raw=preset(name);raw['title']=name.replace('_',' ').title();raw_visuals.append(raw)
            processed=[]
            for index,raw in enumerate(raw_visuals,1):
                raw=copy.deepcopy(raw)
                if raw.get('preset'):
                    name=raw.pop('preset');raw={**preset(name),**raw}
                title=raw.pop('title',section['title']+' — visual model')
                processed.append(visual(raw,'CV-'+sn+'-'+str(index),title,refs,question=raw.get('question','Explain what this representation shows and one thing it does not establish.'),answer=raw.get('answer','Use the caption and lesson to explain the represented mechanism. Do not infer a measured performance result or a semantic conclusion that is absent from the visual.')))
            section['visuals']=processed
            for ex in section.get('worked_examples',[]):
                for step in ex.get('steps',[]):
                    if 'working' in step and 'work' not in step:step['work']=step.pop('working')
                if ex.get('verification_id') and not ex.get('verification'):
                    ex['verification']='Reference calculation '+ex['verification_id']+'; execution status is recorded separately in the numerical verification report.'
            section['voice_activity']='Explain the visual or worked example in your own words. The tutor asks one prediction, waits for your attempt, then changes one condition. Use the written image or calculation whenever speech alone cannot establish the skill.'
        unit['unit_self_test']=[copy.deepcopy(s['recall_questions'][0]) for s in unit['sections'] if s.get('recall_questions')]
    glossary=[];seen=set()
    for s in (s for u in units for s in u['sections']):
        for term in s.get('definitions',[]):
            term=term if isinstance(term,dict) else {'term':term[0],'definition':term[1]}
            if term['term'].casefold() not in seen:glossary.append(term);seen.add(term['term'].casefold())
    glossary.sort(key=lambda x:x['term'].casefold())
    exam=[]
    for i,s in enumerate(s for u in units for s in u['sections']):
        p=s['practice_problems'][-1]
        exam.append({'id':'CV-MIX-'+str(i+1),'question':p['problem'],'answer':p['answer']})
    exam.append({'id':'CV-CAPSTONE','question':'Design a playing-card recognition pipeline that must tolerate new scenes, varying distance and partial occlusion. Explain acquisition, preprocessing, candidate geometry, task output, video identity and evaluation without claiming that one detector solves everything.','answer':'Specify focus/exposure/resolution first; preserve dtype/channel/coordinate conventions; choose filtering against the actual disturbance; use edge/corner or region evidence with geometric checks; distinguish crop classification from labelled-box detection and pixel masks; maintain temporal association with uncertainty if video is used; split evaluation by original scene/video rather than nearby frames; inspect failure slices and separate predictions from observations.'})
    package={'schema_version':'1.0','content_profile':'unified-visual-v1','meta':{'course_name':'Introduction to Computer Vision','course_code':'DLBAIICV01','course_type':'hybrid','assessment_type':'exam','language':'en','institution':'IU course materials · independently authored study synthesis','source_policy':'The supplied course book controls the five-unit hierarchy. Supporting lectures and transcripts clarify the same scope. Identified technical errors are corrected transparently using definitions, numerical checks and named primary sources; optional extensions are labelled.','source_policy_note':'Based on the supplied 2024 course-book edition. These are original practice tasks, not an official exam or a guarantee of the current platform requirements.','generated_from':[x['path'] for x in source_entries],'excluded_sources':['study_outputs','study_pack and all previous generated guides','archive metadata'],'unresolved_sources':['Current examination weights, question counts and platform rules were not supplied.','No claim that a concept guide alone establishes implementation skill or mastery.'],'source_reproducibility':'27 original teaching files supplied locally: nine PDFs, including the book and eight slide resources, plus eighteen transcripts. Source hashes and explicit correction notes retained; copyrighted originals are not redistributed.'},'how_to_use':'Begin with the glossary as a reference, not a memorization prerequisite. Follow the five source-book units. At each lesson, predict one result, study a worked model, solve a changed problem, explain a visual, and revisit the idea after a delay. Solutions are separated from independent questions within this same guide.','diagnostic':[{'question':'A grayscale image has 20 rows and 30 columns. How many spatial pixels does it contain?','answer':'20 × 30 = 600 pixels. Grayscale normally uses one value at each position.'},{'question':'Explain why a detected intensity edge is not automatically an object boundary.','answer':'Shadows, texture, reflections and noise also create intensity changes; additional task evidence is needed.'}],'units':units,'glossary':glossary,'assessment':{'overview':'Original cumulative rehearsal covering the supplied hierarchy. The source book describes unit checks and a final examination, but no unsupported official weights, frequency estimates or exact final-paper format are asserted.','task_types':['Explain and compare mechanisms','Calculate a small numerical example with stated units and conventions','Interpret an image representation or diagram','Choose a method and justify its limitations','Integrate acquisition, filtering, features, learned recognition and temporal evidence'],'signals':['The supplied edition is the authority for the course hierarchy; confirm any current platform-specific exam rules separately.'],'checklist':['State the task output and coordinate/data conventions.','Define every symbol before substituting.','Separate a model assumption from an observation.','Use a held-out evaluation design appropriate to the scene or video.'],'practice_exam':exam},'reference_sections':[{'id':'CV-CORRECTIONS','title':'Source corrections and edition boundaries','introduction':'These notes prevent known source ambiguities from becoming memorized errors. The course hierarchy is preserved; technical corrections and optional extensions are identified explicitly.','lessons':[{'id':'CV-CORRECTION-'+str(i+1),'title':section+' · '+title,'explanation':body} for i,(section,title,body) in enumerate(CORRECTIONS)]}]}
    package['orientation_visual']=visual({'kind':'mind_map','root':'Computer vision: from light to task evidence','nodes':[{'label':'1 · Image formation','detail':'Optics, exposure, sensors and array representation'},{'label':'2 · Filtering','detail':'Spatial responses, frequencies and noise tradeoffs'},{'label':'3 · Local structure','detail':'Blobs, edges, lines, corners and morphology'},{'label':'4 · Task interpretation','detail':'Neural models, classes, masks and detections'},{'label':'5 · Time','detail':'Motion, identity and actions'}]},'CV-COURSE-MAP','The five-unit course map',[{'file':lookup[BOOK],'pages':'5–6','role':'course hierarchy'}],question='Which stages can fail before a classifier sees the image?',answer='Optical acquisition, exposure, sensor representation and preprocessing can lose or corrupt useful information before classification. Later stages cannot be assumed to recover evidence that was not measured.')
    from tools.apply_cv_proofreading import visual_answers
    package=visual_answers(package)
    write_json(course/'study_package.json',package)
    write_json(assets/'source_reconciliation.json',{'original_teaching_sources':27,'manifest_source_count':len(source_entries),'source_hashes':{s['path']:s['sha256'] for s in source_entries},'corrections':[{'section':s,'title':t,'correction':b} for s,t,b in CORRECTIONS],'previous_outputs_used_as_sources':False})
    # Originals are deliberately not committed or copied into a distributable archive.
    (course/'.gitignore').write_text('sources/\n',encoding='utf-8')
    print(json.dumps({'course':SLUG,'units':len(units),'sections':len(section_numbers),'glossary':len(glossary),'worked_examples':sum(len(s.get('worked_examples',[])) for u in units for s in u['sections']),'source_entries':len(source_entries)},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--repair-authoring-json',action='store_true');args=parser.parse_args();compile_course(args.repair_authoring_json)
