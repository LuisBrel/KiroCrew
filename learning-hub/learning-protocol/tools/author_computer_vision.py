"""Compile the reviewed Computer Vision lessons into the unified contract.

The maintained lesson files are the authored synthesis. Original course sources
remain local; only source names, locators, hashes and reconciliation are retained
for reproducibility. Previous generated study packs are never synthesis inputs.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import statistics
from fractions import Fraction
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.enrich_unified_courses import visual

SLUG='introduction_to_computer_vision'
AUTHORITIES=[
 ('OpenCV filtering and correlation conventions','https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html'),
 ('OpenCV smoothing','https://docs.opencv.org/4.x/d4/d13/tutorial_py_filtering.html'),
 ('OpenCV Canny tutorial','https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html'),
 ('OpenCV Harris corner tutorial','https://docs.opencv.org/4.x/dc/d0d/tutorial_py_features_harris.html'),
 ('OpenCV optical flow tutorial','https://docs.opencv.org/4.x/d4/dee/tutorial_optical_flow.html'),
 ('Original YOLO paper, historical architecture','https://arxiv.org/abs/1506.02640'),
 ('DeepLabv3+ encoder-decoder paper','https://arxiv.org/abs/1802.02611'),
]
CORRECTIONS=[
 ('Image array dimensions','A grayscale image retains two spatial axes; channel-last RGB adds a channel axis. Do not describe grayscale as intrinsically one-dimensional.'),
 ('Camera distances','Focal length and focused sensor distance are not generally identical; state the thin-lens and sign conventions.'),
 ('Convolution and correlation','Mathematical convolution reverses kernel offsets. OpenCV filter2D and common CNN layers use correlation semantics.'),
 ('Gaussian normalization','The normalized one-dimensional and isotropic two-dimensional Gaussian prefactors differ.'),
 ('Second finite difference','For unit spacing use f(x+1) - 2f(x) + f(x-1). A constant or linear-ramp check detects the erroneous final sign.'),
 ('Difference of Gaussians','Different smoothing scales do not guarantee nonzero response everywhere. Constant interiors under normalized smoothing give zero difference.'),
 ('Hessian derivatives','A mixed derivative is not a sum of first derivatives. State whether derivatives are scale-normalized before applying a determinant normalization.'),
 ('Canny','Teach gradient estimation, nonmaximum suppression and hysteresis; distinguish Laplacian zero-crossing methods.'),
 ('FAST','Use the configured contiguous-arc brightness test; arbitrary selected bright neighbors are not the complete criterion.'),
 ('Neural-network terminology','Weights and biases are learned parameters; a CNN is an ANN subtype. A bias is additive, not automatically the prediction error. Dropout is not permanent neuron removal.'),
 ('Classification and segmentation','An image/crop class and a pixelwise semantic mask are different output contracts.'),
 ('Model assumptions','Nonparametric and unsupervised do not mean assumption-free. A softmax output is not automatically calibrated.'),
 ('DeepLab versions','Distinguish DeepLabv3 from the encoder-decoder with atrous separable convolution in DeepLabv3+.'),
 ('Historical model versions','The source-edition latest-YOLO statement is not repeated as a current claim.'),
 ('Tracking and action interpretation','Tracking does not inherently require deep learning; a track ID is not verified real-world identity, and an action label does not establish intent.'),
]


def numeric_checks():
    """Independent, explicit tiny oracles; no eval or arbitrary source-code execution."""
    records=[]
    def check(identifier,actual,expected,method):
        def same(a,b):
            if isinstance(a,(tuple,list)) and isinstance(b,(tuple,list)):
                return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
            return math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-10)
        ok=same(actual,expected)
        records.append({'id':identifier,'actual':actual,'expected':expected,'passed':ok,'method':method})
        if not ok:raise AssertionError(identifier)
    check('CV-PINHOLE',50*200/2000,5,'Similar-triangle arithmetic with all distances in mm')
    check('CV-LENS',float(1/(Fraction(1,50)-Fraction(1,1000))),float(Fraction(1000,19)),'Exact rational thin-lens rearrangement')
    check('CV-IMAGE-BYTES',640*480*3,921600,'Integer storage arithmetic')
    check('CV-BOX',sum(range(1,10))/9,5,'Explicit normalized patch sum')
    patch=[2,5,9];kernel=[-1,0,1]
    check('CV-CORRELATION',[sum(a*b for a,b in zip(patch,kernel)),sum(a*b for a,b in zip(patch,kernel[::-1]))],[7,-7],'Direct and reversed kernel dot products')
    check('CV-FREQUENCY',[1/8,1/2],[.125,.5],'Reciprocal spatial periods')
    values=[10]*8+[250]
    check('CV-MEDIAN',[statistics.mean(values),statistics.median(values),statistics.mode(values)],[330/9,10,10],'Independent standard-library order and frequency statistics')
    a=[0,0,10];b=[0,10,0]
    check('CV-MEDIAN-NONLINEAR',[statistics.median(a)+statistics.median(b),statistics.median([x+y for x,y in zip(a,b)])],[0,10],'Explicit additivity counterexample')
    check('CV-HESSIAN',[3*2-1**2,3+2],[5,5],'Determinant and Laplacian definitions')
    check('CV-DERIVATIVES',[8-5,8-2*5+2],[3,0],'First and central second differences')
    check('CV-GRADIENT',math.hypot(3,4),5,'Euclidean norm')
    check('CV-HOUGH',3*math.cos(0)+7*math.sin(0),3,'Substitute a point on x=3 into normal-form line equation')
    check('CV-HARRIS',[4*3-.04*(4+3)**2,min(4,3)],[10.04,3],'Eigenvalue product, sum and minimum')
    foreground={(2,2)};offsets={(r,c) for r in (-1,0,1) for c in (-1,0,1)}
    dilated={(r+dr,c+dc) for r,c in foreground for dr,dc in offsets}
    eroded={(r,c) for r in range(5) for c in range(5) if all((r+dr,c+dc) in foreground for dr,dc in offsets)}
    check('CV-MORPHOLOGY',[len(dilated),len(eroded)],[9,0],'Binary set operations with a centered 3x3 element')
    z=.5*2+1*(-1)+1
    check('CV-NEURON',[z,max(0,z),(max(0,z)-3)**2],[1,1,4],'Separate affine, ReLU and loss calculations')
    values=[1,0,4,6]
    check('CV-POOLING',[max(values),min(values),sum(values)/len(values),sum(values)],[6,0,2.75,11],'Four independent pooling statistics')
    check('CV-CLASS-METRICS',[8/(8+2),8/(8+4)],[.8,2/3],'Count-based precision and recall')
    check('CV-SEGMENT-IOU',5/(6+8-5),5/9,'Set-cardinality union identity')
    check('CV-DILATION',2*(3-1)+1,5,'Effective kernel span')
    aw,ah,bw,bh=4,3,4,3
    inter=max(0,min(4,6)-max(0,2))*max(0,min(3,4)-max(0,1))
    check('CV-BOX-IOU',inter/(aw*ah+bw*bh-inter),.2,'Continuous-coordinate rectangle overlap')
    check('CV-VIDEO-RATE',[1920*1080*3,1920*1080*3*30],[6220800,186624000],'Integer raw pixel-volume calculation')
    check('CV-FLOW',[6/2,4/2],[3,2],'Two independent compatible linear constraints')
    check('CV-TRACK-PREDICT',14+(14-10)/.2*.2,18,'Constant-velocity extrapolation')
    check('CV-ASSOCIATION',[1+2,4+3],[3,7],'Enumerate both complete two-by-two assignments')
    check('CV-TEMPORAL-IOU',2/(4+4-2),1/3,'Continuous interval overlap')
    return {'schema_version':'1.0','scope':'25 authored numerical examples only; not a benchmark or full model validation','passed':all(x['passed'] for x in records),'checks':records,'python':sys.version.split()[0],'verifier_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def plot_spec(key):
    if key=='frequency_plot':
        x=[i/20 for i in range(0,321)]
        return {'kind':'plot','title':'Slow and fast spatial variation','x_label':'Position (pixels)','y_label':'Intensity variation (arbitrary units)','series':[{'label':'Period 8 pixels','x':x,'y':[math.sin(2*math.pi*t/8) for t in x]},{'label':'Period 2 pixels','x':x,'y':[math.sin(2*math.pi*t/2) for t in x]}],'alt_text':'Across the same spatial interval, the period-2 sinusoid completes four times as many cycles as the period-8 sinusoid.','caption':'Calculated continuous sinusoid illustration. The dense drawing samples are for display, not a claim that a pixel grid resolves every phase at the sampling limit.'}
    if key=='gaussian_plot':
        x=[i/20 for i in range(-100,101)]
        return {'kind':'plot','title':'Gaussian scale changes the smoothing weights','x_label':'Spatial offset (arbitrary distance units)','y_label':'Normalized density (inverse distance units)','series':[{'label':f'sigma = {sigma}','x':x,'y':[math.exp(-t*t/(2*sigma*sigma))/(sigma*math.sqrt(2*math.pi)) for t in x]} for sigma in (0.6,1.5)],'alt_text':'The smaller sigma has a narrower, taller normalized peak. The larger sigma spreads its weight farther from the center.','caption':'Analytic normalized one-dimensional Gaussians. A finite digital kernel additionally needs a sampling, truncation and normalization policy.'}
    if key=='edge_profiles':
        x=list(range(11))
        return {'kind':'plot','title':'A step and a ramp produce different local profiles','x_label':'Sample position (pixels)','y_label':'Intensity (arbitrary units)','series':[{'label':'Step','x':x,'y':[0 if t<5 else 10 for t in x]},{'label':'Ramp','x':x,'y':[max(0,min(10,(t-2)*2)) for t in x]}],'alt_text':'The step changes abruptly near position 5. The ramp changes gradually over several samples before becoming constant.','caption':'Synthetic intensity profiles. Lines connect samples to aid interpretation; actual derivative values depend on the discrete operator.'}
    if key=='trajectory_plot':
        x=[0,.2,.4,.6]
        return {'kind':'plot','title':'Position and velocity are different quantities','x_label':'Time (seconds)','y_label':'Horizontal image position (pixels)','series':[{'label':'Constant velocity: 20 pixels/s','x':x,'y':[10+20*t for t in x]}],'alt_text':'The position rises from 10 to 22 pixels over 0.6 seconds along a straight line. The slope is 20 pixels per second.','caption':'Calculated constant-velocity teaching trajectory, not a measured tracking result.'}
    if key=='morphology':
        return {'kind':'matrix','title':'One binary point under dilation and erosion','panels':[{'label':'Original foreground','values':[[0,0,0,0,0],[0,0,0,0,0],[0,0,1,0,0],[0,0,0,0,0],[0,0,0,0,0]]},{'label':'3×3 dilation','values':[[0,0,0,0,0],[0,1,1,1,0],[0,1,1,1,0],[0,1,1,1,0],[0,0,0,0,0]]},{'label':'3×3 erosion','values':[[0]*5 for _ in range(5)]}],'caption':'Centered all-ones structuring element; outside-image values are zero. Dilation and erosion are each applied to the original, not one after the other.'}
    descriptions={
      'neural_network':('A layered neural-network computation','Inputs feed hidden units through weighted connections, and hidden representations feed outputs. This diagram omits biases and activation equations, which are explained in the lesson.'),
      'segmentation':('Class masks versus separate instance masks','Two objects of the same class have the same semantic-mask label; the instance mask assigns separate identifiers 1 and 2.'),
      'unet':('Context and localization in an encoder–decoder','The encoder reduces spatial resolution while gathering context. The decoder increases resolution, with skip connections carrying corresponding-resolution information.'),
      'detection':('Detection returns localized object instances','Two synthetic objects are each enclosed in a separate labelled rectangle. The boxes localize them but do not define exact foreground masks.'),
      'tracking':('Keep an identity across changing positions','The same synthetic object retains ID 7 across three frames while its image location changes.'),
    }
    title,alt=descriptions[key]
    return {'kind':key,'title':title,'alt_text':alt,'caption':'Original schematic with synthetic objects and geometry. It is not an exact architecture specification or a measured system result.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    if not args.apply:
        print('Compile the reviewed 16-section CV synthesis; use --apply to write its contract and evidence.');return
    course=ROOT/'input'/SLUG
    inventory_path=course/'source_intake.json'
    if not inventory_path.is_file():raise SystemExit('Import the authorized course archive first; source_intake.json is required.')
    inventory=json.loads(inventory_path.read_text())
    sources=inventory['sources']
    book=next(s['path'] for s in sources if 'Course_Book.pdf' in s['path'])
    missing=[s['path'] for s in sources if not (course/s['path']).is_file()]
    if missing:raise SystemExit('Original source files are absent; do not claim fresh reauthoring: '+str(missing))
    for s in sources:
        if hashlib.sha256((course/s['path']).read_bytes()).hexdigest()!=s['sha256']:
            raise SystemExit('Source hash changed: '+s['path'])
    units=[]
    for file in ('units-1-2.json','unit-3.json','units-4-5.json'):
        units.extend(json.loads((ROOT/'knowledge/computer-vision'/file).read_text())['units'])
    verification=numeric_checks();by_id={x['id']:x for x in verification['checks']}
    glossary={};coverage=[]
    for unit in units:
        unit['unit_self_test']=[]
        for section in unit['sections']:
            pages=section.pop('pdf_pages')
            refs=[{'file':book,'pages':pages,'location':'PDF pages '+pages+'; printed page numbers are two lower','role':'primary'},{'file':'Source_Reconciliation.md','location':'Corrections and independent technical authorities','role':'supplement'}]
            section['source_refs']=refs
            section['visuals']=[]
            raw=section.pop('visual',None)
            if raw:
                if section['number']=='1.1':raw['nodes']=['Incoming light','Cornea: initial optical refraction','Pupil: regulates admitted light','Lens: focus adjustment','Retina and neural pathways: transduction and interpretation']
                section['visuals'].append(visual(raw,'CV-'+section['number']+'-VIS',section['title']+' — visual model',refs))
            for field in ('visual_key','extra_visual_key'):
                key=section.pop(field,None)
                if key:
                    raw=plot_spec(key)
                    section['visuals'].append(visual(raw,'CV-'+section['number']+'-'+key,raw['title'],refs))
            for item in section.get('definitions',[]):glossary.setdefault(item['term'],item['definition'])
            for example in section.get('worked_examples',[]):
                identifier=example.get('verification_id')
                if identifier:
                    result=by_id[identifier]
                    example['verification']=f"Executed reference check {identifier}: PASS. {result['method']}. Scope: this numerical example, not full model validation."
            section['knowledge_gate']={'pass_rule':'Explain the mechanism and complete a changed example without reading the solution; revisit it after a delay.','independent_tasks':[x['problem'] for x in section['practice_problems'][:2]],'explain':[x['question'] for x in section['recall_questions'][:1]],'debug':['Identify one violated assumption or mistaken convention in a new example.'],'retention':['Repeat one calculation or conceptual comparison in a changed setting after at least a later study session.']}
            section['voice_activity']='Name this section and ask the tutor for one prerequisite check. Describe the visual, predict one result, then attempt the section question before hearing the answer. For numerical work, state the formula, substitute values, show each step and verify units or assumptions.'
            unit['unit_self_test'].extend(copy.deepcopy(section['recall_questions'][:1]))
            coverage.append({'section':section['number'],'title':section['title'],'book_pdf_pages':pages,'source_refs':refs,'visuals':[v['id'] for v in section['visuals']],'worked_examples':[x.get('id') for x in section.get('worked_examples',[])]})
    all_sources=[s['path'] for s in sources if Path(s['path']).name!='COURSE_PROJECT.md']
    all_sources+=['Source_Reconciliation.md']
    p={'schema_version':'1.0','content_profile':'unified-visual-v1','meta':{'course_name':'Introduction to Computer Vision','course_code':'DLBAIICV01','course_type':'hybrid','assessment_type':'exam','language':'en','institution':'IU International University of Applied Sciences','source_policy':'Official coursebook hierarchy controls scope. Supplied slides and transcripts support the synthesis. Identified technical errors are explicitly reconciled against independent definitions and primary technical sources. Authored practice is labelled; no exam frequencies or weights are invented.','source_policy_note':'Based on the supplied 2024-10-18 coursebook and accompanying source set. Current administrative exam rules are not independently certified by this guide. Optional extensions are labelled.','generated_from':all_sources,'excluded_sources':['study_outputs','study_pack and all previous generated companions','archive metadata'], 'unresolved_sources':['Official current exam duration, item distribution and marking weights were not supplied as an independently verified assessment brief.','Text transcripts do not preserve every animation or spoken visual reference; source diagrams require direct inspection for disputed visual details.'],'source_reproducibility':'Original uploaded archive was imported and hash-checked locally. All 16 official sections are mapped to coursebook pages. Retained source records permit later reproduction; original copyrighted source files are not redistributed in the code release.'},'how_to_use':'Begin with the glossary as a reference, then follow the five official units. For each section, learn the idea, inspect its visual model, explain a worked example, attempt independent practice and check the separate answer key. Use brief sessions when needed; do not skip a prerequisite merely because an explanation sounds familiar. Review previous units through mixed questions and changed examples.','glossary':[{'term':k,'definition':v} for k,v in sorted(glossary.items())],'units':units,'diagnostic':[{'question':'How many spatial axes does a grayscale image have before flattening?','answer':'Two: height and width. Grayscale removes the need for three color channels, not a spatial axis.'},{'question':'What is the difference between a model prediction and an observed measurement?','answer':'A prediction is an inference under a model; a measurement is acquired evidence. Both have limitations, but they should not be silently conflated.'}],'assessment':{'overview':'Authored rehearsal covering the supplied course scope. The mixture below is a learning design, not a verified reconstruction of an IU exam. Check current official exam instructions separately.','task_types':['Explain and compare concepts','Interpret a diagram, array or image-processing pipeline','Calculate a small filter, geometry or metric example','Diagnose a violated assumption or misleading claim','Choose and justify an approach for a changed case'],'signals':['The supplied course configuration identifies an examination assessment. It does not establish a verified current question distribution or marking scheme.'],'checklist':['State conventions, units and assumptions.','Distinguish data acquisition, preprocessing, local features and semantic prediction.','Show intermediate calculation steps.','Explain why an alternative method or interpretation is unsuitable.','Do not claim that a model score proves identity, intent or deployment safety.'],'confused_pairs':[{'a':'convolution','b':'cross-correlation','difference':'Mathematical convolution reverses kernel offsets; correlation does not.'},{'a':'Hessian','b':'structure tensor','difference':'The Hessian contains second derivatives; the structure tensor contains local products of first derivatives.'},{'a':'semantic segmentation','b':'instance segmentation','difference':'Semantic masks share a class across objects; instance masks also distinguish individual objects.'},{'a':'detection','b':'tracking','difference':'Detection locates objects in an observation; tracking associates states and identities over time.'}],'practice_exam':[]},'reference_sections':[{'id':'CV-SOURCE-CORRECTIONS','title':'Source reconciliation: technical distinctions worth keeping','introduction':'The course hierarchy is preserved, but an erroneous formula or overbroad statement is not repeated merely because it appears in the source. These corrections distinguish the source edition from the verified teaching explanation.','lessons':[{'id':'CV-CORRECTION-'+str(i),'title':title,'explanation':text} for i,(title,text) in enumerate(CORRECTIONS,1)]},{'id':'CV-CARD-PROJECT','title':'Optional integration project: a playing-card vision pipeline','introduction':'This is a learning project, not an asserted official assessment requirement. Use your own non-sensitive images; do not redistribute copyrighted source figures.','lessons':[{'id':'CV-CARD-PIPELINE','title':'Specify before implementing','explanation':'Define whether the output is a whole-image label, a box for each card, a corner quadrilateral, or a rank/suit prediction for each detected card. Capture several scenes with controlled variations in distance, lighting and rotation. Keep an untouched evaluation set from different scenes. First establish a simple baseline, then change one processing decision at a time.','patterns':['Acquisition: retain readable rank and suit marks.','Preprocessing: compare the original with a justified filter.','Localization: use boundaries or candidate points and validate geometry.','Recognition: map each accepted crop to the intended label.','Evaluation: inspect missed cards, duplicates, wrong labels and failure slices.'],'practice':[{'question':'Design one test that distinguishes an acquisition failure from a classification failure.','answer':'Inspect the actual resized crop supplied to the classifier. If the relevant marks are absent or blurred, repair acquisition/preprocessing. If they are visible, compare labels and model behavior on controlled examples.'}],'transfer':'Repeat the test with a new scene and one changed lighting condition. Record which predictions failed and what evidence supports your proposed repair.'}]}]}
    for unit in units:
        for section in unit['sections']:
            q=section['practice_problems'][-1]
            p['assessment']['practice_exam'].append({'id':'CV-MIX-'+section['number'],'question':q['problem'],'answer':q['answer']})
    p['orientation_visual']=visual({'kind':'flow','nodes':['Capture light and represent image arrays','Filter and reason about spatial frequency','Extract local regions, edges and interest points','Predict classes, masks or detections','Add time, motion and persistent tracks']},'CV-COURSE-MAP','The complete course at a glance',[{'file':book,'location':'Official unit hierarchy','role':'primary'}])
    course.mkdir(parents=True,exist_ok=True)
    (course/'study_package.json').write_text(json.dumps(p,indent=2,ensure_ascii=False)+'\n')
    notes=['# Source reconciliation — Introduction to Computer Vision','','Source edition: supplied 2024-10-18 coursebook. Reauthored 2026-09-05.','', '## Authority and scope','Official hierarchy is preserved. Source-edition technical errors are corrected with explicit reasoning and primary references. Practice is authored, not an official exam reconstruction. Original source files remain local.','','## Corrections']
    for title,text in CORRECTIONS:notes.extend(['','### '+title,text])
    notes.extend(['','## Primary technical checks','Accessed 2026-09-05.'])
    notes.extend('- '+title+': '+url for title,url in AUTHORITIES)
    (course/'Source_Reconciliation.md').write_text('\n'.join(notes)+'\n')
    retained={'archive_name':inventory['archive_name'],'archive_sha256':inventory['archive_sha256'],'sources':sources,'exclusions':inventory['exclusions'],'coverage':coverage,'authority_checks':[{'title':t,'url':u,'checked_on':'2026-09-05'} for t,u in AUTHORITIES],'status':'source inventory and section coverage retained; not a claim that every source sentence or figure is independently verified'}
    (course/'source_coverage.json').write_text(json.dumps(retained,indent=2,ensure_ascii=False)+'\n')
    (course/'.gitignore').write_text('sources/\nsource_intake.json\n')
    config=['# Course Project: Introduction to Computer Vision','','Course Code: DLBAIICV01','Course Type: hybrid','Assessment: exam (current administrative details require the official assessment brief)','','## Required structure']
    config.extend('- '+s['number']+' '+s['title'] for u in units for s in u['sections'])
    config.extend(['','## Output contract','One Study_Guide.docx: glossary first, integrated teaching, visuals, worked examples, practice, separated hints and answers, cumulative assessment, revision and tutor grounding. Technical assets remain internal.','','## Source policy','Coursebook hierarchy first; reconcile errors explicitly; never use previous generated study packs as primary evidence.'])
    (course/'COURSE_PROJECT.md').write_text('\n'.join(config)+'\n')
    assets=ROOT/'output'/SLUG/'assets';assets.mkdir(parents=True,exist_ok=True)
    (assets/'example_verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    print(json.dumps({'course':SLUG,'units':len(units),'sections':len(coverage),'glossary_terms':len(glossary),'verified_numeric_examples':len(verification['checks']),'authored_visuals':sum(len(s['visuals']) for u in units for s in u['sections'])+1},indent=2))


if __name__=='__main__':main()
