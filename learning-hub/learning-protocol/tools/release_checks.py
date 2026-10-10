"""Reproducible checks for unified learning artifacts.

Curated execution examples run in temporary working directories with a minimal
environment and a timeout. This is isolation for reproducibility, not an OS
security sandbox. Render evidence never impersonates human visual approval.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def store(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def verify_examples():
    source=ROOT/'knowledge/python-zero-to-ai/unified-enhancement.json'
    data=json.loads(source.read_text());results=[]
    allowed={'json','argparse','bisect','numpy','sqlite3'}
    for lab in data['foundation_labs']:
        code=lab['code'];tree=ast.parse(code)
        imports=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):imports.extend(x.name.split('.')[0] for x in node.names)
            elif isinstance(node,ast.ImportFrom):imports.append((node.module or '').split('.')[0])
        if set(imports)-allowed:raise ValueError('Unreviewed import in curated lab '+lab['id'])
        with tempfile.TemporaryDirectory(prefix='learning-lab-') as raw:
            script=Path(raw)/'example.py';script.write_text(code,encoding='utf-8')
            env={'PATH':os.environ.get('PATH',''),'HOME':raw,'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8','PYTHONDONTWRITEBYTECODE':'1','MPLBACKEND':'Agg'}
            try:
                run=subprocess.run([sys.executable,'-I','-B',str(script)],cwd=raw,env=env,text=True,capture_output=True,timeout=15)
                actual=run.stdout.replace('\r\n','\n')
                ok=run.returncode==0 and actual==lab['expected_stdout']
                results.append({'id':lab['id'],'pass':ok,'code_sha256':hashlib.sha256(code.encode()).hexdigest(),'expected_stdout':lab['expected_stdout'],'actual_stdout':actual[:20000],'stderr':run.stderr[:4000],'returncode':run.returncode})
            except subprocess.TimeoutExpired:
                results.append({'id':lab['id'],'pass':False,'error':'timeout'})
    cv=[]
    def check(identifier,value,expected,tolerance=1e-9):
        ok=len(value)==len(expected) and all(math.isclose(a,b,rel_tol=tolerance,abs_tol=tolerance) for a,b in zip(value,expected)) if isinstance(value,(list,tuple)) else math.isclose(value,expected,rel_tol=tolerance,abs_tol=tolerance)
        cv.append({'id':identifier,'actual':value,'expected':expected,'pass':ok})
    check('CV-OPTICAL-POWER',1/(50/1000),20)
    check('CV-PROJECTION',-50*100/1000,-5)
    check('CV-APERTURE',[50/4,50/8,(4/8)**2],[12.5,6.25,.25])
    check('CV-THIN-LENS',50*1000/(1000-50),1000/19)
    check('CV-IMAGE-STORAGE',[640*480,640*480*3],[307200,921600])
    check('CV-FILTER-PATCH',[(8*2+6)/9,(4*1*2+4*2*2+4*6)/16,5*6-4*2],[22/9,3,22])
    import numpy as np
    check('CV-DFT-DC',float(np.fft.fft([2,2,2,2])[0].real),8)
    values=[0]+[10]*7+[255]
    check('CV-MEDIAN-MODE',[sum(values)/len(values),float(np.median(values)),Counter(values).most_common(1)[0][0]],[325/9,10,10])
    check('CV-HESSIAN',[3*2-1**2,3+2],[5,5])
    check('CV-DERIVATIVES',[8-5,8-2*5+2,7-2*7+7],[3,0,0])
    check('CV-GRADIENT',math.hypot(3,4),5)
    check('CV-HOUGH',3*math.cos(0)+9*math.sin(0),3)
    check('CV-HARRIS',[4*3-.04*(4+3)**2,min(4,3)],[10.04,3])
    image=np.zeros((5,5),dtype=int);image[2,2]=1;pad=np.pad(image,1)
    dil=np.array([[int(pad[r:r+3,c:c+3].any()) for c in range(5)] for r in range(5)])
    ero=np.array([[int(pad[r:r+3,c:c+3].all()) for c in range(5)] for r in range(5)])
    check('CV-MORPHOLOGY',[int(dil.sum()),int(ero.sum())],[9,0])
    z=.5*2+1*(-1)+1
    check('CV-NEURON',[z,max(0,z),(max(0,z)-3)**2],[1,1,4])
    check('CV-POOLING',[max(1,0,4,6),min(1,0,4,6),sum([1,0,4,6])/4,sum([1,0,4,6])],[6,0,2.75,11])
    check('CV-CLASS-METRICS',[8/(8+2),8/(8+4)],[.8,2/3])
    check('CV-SEGMENT-IOU',5/(6+8-5),5/9)
    check('CV-DILATION',2*(3-1)+1,5)
    area=(min(4,6)-max(0,2))*(min(3,4)-max(0,1))
    check('CV-BOX-IOU',area/(12+12-area),.2)
    check('CV-VIDEO-RATE',[1920*1080*3,1920*1080*3*30],[6220800,186624000])
    solution=np.linalg.solve(np.array([[2,0],[0,2]]),np.array([6,4]))
    check('CV-FLOW',solution.tolist(),[3,2])
    check('CV-TRACK-PREDICT',[4/.2,14+(4/.2)*.2],[20,18])
    check('CV-ASSOCIATION',[1+2,4+3],[3,7])
    check('CV-TEMPORAL-IOU',(6-4)/((6-2)+(8-4)-(6-4)),1/3)
    report={'python_version':sys.version,'numpy_version':np.__version__,'curated_source_sha256':digest(source),'python_labs':results,'cv_reference_checks':cv,'passed':all(x['pass'] for x in results+cv),'boundary':'Only the listed curated examples and reference calculations were executed. Legacy open-ended projects and every external model/library example are not thereby certified.'}
    store(ROOT/'output/release-assets/example-verification.json',report)
    print(json.dumps({'python_labs':len(results),'cv_checks':len(cv),'pass':report['passed']},indent=2))
    return report


def inspect_docx(path):
    path=Path(path);ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
    with zipfile.ZipFile(path) as archive:
        root=ET.fromstring(archive.read('word/document.xml'))
    attr=lambda name:'{'+ns['w']+'}'+name
    marks=[e.get(attr('name')) for e in root.findall('.//w:bookmarkStart',ns)]
    links=[e.get(attr('anchor')) for e in root.findall('.//w:hyperlink',ns) if e.get(attr('anchor'))]
    headings=[]
    for p in root.findall('.//w:body/w:p',ns):
        style=p.find('w:pPr/w:pStyle',ns)
        if style is not None and style.get(attr('val'),'').startswith('Heading'):
            headings.append(''.join(t.text or '' for t in p.findall('.//w:t',ns)))
    issues=[]
    duplicates=[m for m,c in Counter(marks).items() if c>1]
    if duplicates:issues.append({'duplicate_bookmarks':duplicates})
    missing=sorted(set(links)-set(marks))
    if missing:issues.append({'missing_internal_link_targets':missing})
    # Semantic anchors survive localized contents labels; title strings do not.
    units = [m for m in marks if m and m.startswith('unit_')]
    if 'glossary' not in marks or not units:
        issues.append({'glossary_order': 'Required glossary or unit anchors missing'})
    elif any(m in marks[:marks.index('glossary')] for m in units + ['start']):
        issues.append({'glossary_order': 'Teaching or orientation precedes the glossary'})
    images=root.findall('.//wp:docPr',ns)
    no_alt=[e.get('id') for e in images if not e.get('descr')]
    if no_alt:issues.append({'images_without_alt_text':no_alt})
    text=' '.join(t.text or '' for t in root.findall('.//w:t',ns))
    if 'AUTHORING PLACEHOLDER' in text:
        issues.append({'unresolved_authoring_template': True})
    for name in ('Worked_Examples.docx','Revision_Companion.docx','Assessment_Companion.docx'):
        if name in text:issues.append({'external_companion_reference':name})
    return {'docx':path.name,'sha256':digest(path),'bytes':path.stat().st_size,'bookmarks':len(marks),'internal_links':len(links),'images':len(images),'issues':issues,'pass':not issues}


def render_course(slug, office, dpi=110):
    from tools.render_pipeline import render_course as render_checked
    return render_checked(slug, office, dpi, root=ROOT)



def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('examples')
    p=sub.add_parser('audit');p.add_argument('course')
    p=sub.add_parser('render');p.add_argument('courses',nargs='+');p.add_argument('--office',default=shutil.which('soffice') or shutil.which('libreoffice'));p.add_argument('--dpi',type=int,default=110)
    args=parser.parse_args()
    if args.command=='examples':return 0 if verify_examples()['passed'] else 1
    if args.command=='audit':
        report=inspect_docx(ROOT/'output'/args.course/'Study_Guide.docx');print(json.dumps(report,indent=2));return 0 if report['pass'] else 1
    if not args.office:raise SystemExit('Provide --office with the authorized LibreOffice executable.')
    failed = False
    for slug in args.courses:
        if '/' in slug or '\\' in slug or slug in {'.','..'}:raise SystemExit('Invalid course slug')
        report = render_course(slug,args.office,args.dpi)
        failed |= not report['document_structure']['pass'] or bool(report['page_geometry_issues'])
    return 1 if failed else 0


if __name__=='__main__':raise SystemExit(main())
