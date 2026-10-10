"""Audit unified guides and render them without mistaking scans for visual approval.

Inspection receipts are explicit and tied to both DOCX and rendered PDF hashes.
This module never marks learner mastery or fabricates a page-review receipt.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    temporary.replace(path)


def _glossary_order_valid(order: list[str]) -> bool:
    """Unit numbering is source-controlled; the first unit need not be 1."""
    units=[name for name in order if isinstance(name,str) and name.startswith('unit_')]
    if 'glossary' not in order or not units:
        return False
    before=order[:order.index('glossary')]
    return not any(name in before for name in units+['start'])


def _visual_records(path: Path, directory: Path) -> tuple[list[dict], list[str]]:
    from tools.visual_document import asset_record_errors
    errors=[]
    try:
        manifest=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(manifest,dict) or not isinstance(manifest.get('visuals'),list):
            raise ValueError('Visual manifest needs a visuals list')
        records=manifest['visuals']
        if 'count' in manifest and (type(manifest['count']) is not int or manifest['count']!=len(records)):
            errors.append('Visual manifest count differs from its entries')
        identifiers=set()
        for record in records:
            if not isinstance(record,dict):
                errors.append('Visual manifest entry must be an object');continue
            identifier=record.get('id')
            if not isinstance(identifier,str) or not identifier.strip():
                errors.append('Visual manifest entry needs an identifier')
            elif identifier in identifiers:
                errors.append('Duplicate visual manifest identifier: '+identifier)
            else:
                identifiers.add(identifier)
            errors.extend(asset_record_errors(record,directory))
        return records,errors
    except (OSError,UnicodeError,ValueError,TypeError) as exc:
        return [],['Visual manifest could not be verified: '+str(exc)]


def audit(docx: Path, contract: Path | None = None) -> dict:
    docx=Path(docx);assets=docx.parent/'assets';errors=[];warnings=[]
    with zipfile.ZipFile(docx) as archive:
        root=ET.fromstring(archive.read('word/document.xml'))
        texts=[''.join(p.itertext()) for p in root.findall('.//w:p',NS)]
        plain='\n'.join(''.join(t.text or '' for t in p.findall('.//w:t',NS)) for p in root.findall('.//w:p',NS))
        bookmarks=[b.get('{'+NS['w']+'}name') for b in root.findall('.//w:bookmarkStart',NS)]
        duplicates=[x for x,c in collections.Counter(bookmarks).items() if c>1]
        if duplicates:errors.append('Duplicate bookmarks: '+str(duplicates[:12]))
        targets=[h.get('{'+NS['w']+'}anchor') for h in root.findall('.//w:hyperlink',NS) if h.get('{'+NS['w']+'}anchor')]
        missing=sorted(set(targets)-set(bookmarks))
        if missing:errors.append('Dangling internal links: '+str(missing[:12]))
        order=[b.get('{'+NS['w']+'}name') for b in root.findall('.//w:bookmarkStart',NS)]
        if not _glossary_order_valid(order):
            errors.append('The glossary is not before the first teaching unit.')
        drawings=root.findall('.//wp:docPr',NS)
        missing_alt=[d.get('name','image') for d in drawings if not d.get('descr','').strip()]
        if missing_alt:errors.append('Images without alt text: '+str(missing_alt[:10]))
        for name in ('Worked_Examples.docx','Revision_Companion.docx','Assessment_Companion.docx'):
            if name in plain:warnings.append('Legacy companion name remains in text: '+name)
        embedded_hashes=set()
        for name in archive.namelist():
            if name.startswith('word/media/'):
                checksum=hashlib.sha256()
                with archive.open(name) as stream:
                    for block in iter(lambda:stream.read(1024*1024),b''):checksum.update(block)
                embedded_hashes.add(checksum.hexdigest())
    index_path=assets/'tutor_index.json'
    questions=[]
    if index_path.is_file():
        questions=json.loads(index_path.read_text()).get('questions',[])
        ids=[q['id'] for q in questions]
        dup=[x for x,c in collections.Counter(ids).items() if c>1]
        if dup:errors.append('Duplicate question IDs: '+str(dup[:10]))
        blank=[q['id'] for q in questions if not str(q.get('answer','')).strip()]
        if blank:errors.append('Questions missing answers: '+str(blank[:10]))
    else:errors.append('Tutor question index is missing.')
    visual_path=assets/'visual_manifest.json'
    visuals,visual_errors=_visual_records(visual_path,assets/'visuals')
    errors.extend(visual_errors)
    from tools.visual_document import visual_parts
    for record in visuals:
        if not isinstance(record,dict) or 'parts' not in record:
            continue
        try:
            parts=visual_parts(record)
        except ValueError:
            continue  # Already recorded by the complete manifest check.
        for part in parts:
            if part.get('png_sha256') not in embedded_hashes:
                errors.append('Visual panel absent or changed inside the DOCX: '+str(record.get('id'))+' part '+str(part.get('part')))
    contract=Path(contract) if contract else assets/'study_package.json'
    package=json.loads(contract.read_text()) if contract.is_file() else {}
    built_contract=assets/'study_package.json'
    if built_contract.is_file() and contract.is_file() and digest(built_contract)!=digest(contract):
        errors.append('Current contract differs from the contract used for the built guide.')

    if not package:errors.append('Content contract is missing.')
    source_state=package.get('meta',{}).get('source_reproducibility','not classified')
    example_count=sum(len(s.get('worked_examples',[])) for u in package.get('units',[]) for s in u.get('sections',[]))
    from tools.unified_study_guide import anchor
    for unit in package.get('units',[]):
        for section in unit.get('sections',[]):
            for index, ex in enumerate(section.get('worked_examples',[]), 1):
                identifier = str(ex.get('id', str(section['number']) + '-' + str(index)))
                if anchor('example:' + identifier) not in bookmarks:
                    errors.append('Worked example missing from guide: ' + identifier)
                # Native math titles are not all w:t text; use the stable anchor.

    studios=[st for u in package.get('units',[]) for sec in u.get('sections',[]) for st in sec.get('learning_studios',[])]
    for studio in studios:
        if anchor('studio:'+studio['id']) not in bookmarks:
            errors.append('Learning studio missing from guide: '+studio['id'])
        for example in studio.get('worked_examples',[]):
            example_count += 1
            if anchor('example:'+example['id']) not in bookmarks:
                errors.append('Studio model example missing: '+example['id'])
    if package.get('meta',{}).get('reading_design') == 'annotated-reading-v1':
        from tools.annotated_teaching import view_issues
        rr=assets/'readability_report.json'
        if not rr.is_file(): errors.append('Missing readability/source-preservation report')
        else:
            records=json.loads(rr.read_text()).get('fields',[])
            indexed={(r['section'],r['field']):r for r in records}
            for u in package.get('units',[]):
                for sec in u.get('sections',[]):
                    errors.extend(view_issues(sec))
                    for field in ('summary','explanation','deep_dive'):
                        if sec.get(field):
                            row=indexed.get((sec['number'],field),{})
                            expected=hashlib.sha256(str(sec[field]).encode()).hexdigest()
                            if not row.get('source_preserved') or row.get('source_sha256')!=expected:
                                errors.append('Stale or missing reading view: '+sec['number']+' '+field)
        from docx import Document
        emitted={p.text for p in Document(docx).paragraphs}
        for unit in package.get('units',[]):
            for sec in unit.get('sections',[]):
                for sample in sec.get('execution_labs',[])+sec.get('learning_studios',[])+sec.get('implementation_labs',[]):
                    if sample.get('code') and sample['code'] not in emitted:
                        errors.append('Executable code text changed during rendering: '+sample.get('id','unknown'))
    result={'schema_version':'1.0','docx_name':docx.name,'docx_sha256':digest(docx),'contract_sha256':digest(contract) if contract.is_file() else None,'structural_status':'pass' if not errors else 'fail','errors':errors,'warnings':warnings,'source_basis':source_state,'counts':{'questions':len(questions),'visuals':len(visuals),'embedded_images':len(drawings),'worked_examples':example_count,'learning_studios':len(studios),'internal_links':len(targets)},'render_status':'not_checked','visual_review_status':'pending','publication_status':'draft'}
    from tools.claim_evidence import audit as evidence_audit
    grounding=evidence_audit(package,root=contract.parent if contract.is_file() else None)
    result['grounding']=grounding
    from tools.pedagogy_quality import answer_support_report
    result['answer_support'] = answer_support_report(package)
    if result['answer_support']['errors']:
        errors.extend(result['answer_support']['errors']); result['structural_status']='fail'
    from tools.guide_progress import inspect_docx as inspect_progress, make_manifest as progress_manifest
    try:
        progress=inspect_progress(docx)
        if progress['manifest']!=progress_manifest(package):raise ValueError('Progress manifest differs from the course contract')
        result['section_progress']={'summary':progress['summary'],'counter_policy':'refreshable snapshot; actual checkbox state is authoritative','mastery_changed':False}
    except (ValueError,KeyError,OSError) as exc:
        errors.append('Progress integrity: '+str(exc));result['structural_status']='fail'
    from tools.curriculum_coverage import audit as coverage_audit
    result['coverage']=coverage_audit(package)
    if result['coverage'].get('catalogue'):
        from tools.german_catalogue import Catalogue,item_anchor,group,group_anchor,references
        cat=Catalogue(package)
        expected={item_anchor(item) for item in cat.all_by_id.values()}
        emitted={mark for mark in bookmarks if mark.startswith('lex_')}
        if emitted!=expected:
            errors.append('Canonical lexical table anchors differ: missing='+str(len(expected-emitted))+', extra='+str(len(emitted-expected)))
            result['structural_status']='fail'
        for reference in references(package):
            for pos in {group(item) for item in reference.get('lexicon',[])}:
                if group_anchor(reference['id'],pos) not in bookmarks:
                    errors.append('Missing lexical word-class heading');result['structural_status']='fail'
        result['lexical_render']={'expected_entries':len(expected),'emitted_entries':len(emitted),
            'inventory_matches':expected==emitted,'word_class_sections':True}
    if not result['coverage']['valid']:
        errors.extend(result['coverage']['errors']);result['structural_status']='fail'
    if not grounding['valid']:
        errors.extend(grounding['errors']); result['structural_status']='fail'
    render_report=assets/'render'/'render_report.json'
    if render_report.is_file():
        from tools.render_pipeline import evidence_errors
        try:
            r=json.loads(render_report.read_text())
        except (OSError,UnicodeError,ValueError):
            r={}
        if not isinstance(r,dict):r={}
        render_errors=evidence_errors(r,docx_hash=result['docx_sha256'],assets=assets,root=ROOT)
        result['render_errors']=render_errors
        result['render_status']='fail' if render_errors else 'pass'
        result['pages']=r.get('pages',0);result['pdf_sha256']=r.get('pdf_sha256')
    receipt_path=assets/'visual_review.json'
    if receipt_path.is_file():
        try:
            receipt=json.loads(receipt_path.read_text())
        except (OSError,UnicodeError,ValueError):
            receipt={}
        if not isinstance(receipt,dict):receipt={}
        pages=result.get('pages',0)
        expected=list(range(1,pages+1)) if type(pages) is int and 0<pages<100000 else []
        reviewed=receipt.get('reviewed_pages')
        reviewed_valid=isinstance(reviewed,list) and all(type(page) is int for page in reviewed)
        if (result['render_status']=='pass' and receipt.get('docx_sha256')==result['docx_sha256'] and receipt.get('pdf_sha256')==result.get('pdf_sha256') and receipt.get('reviewer') and expected and reviewed_valid and sorted(set(reviewed))==expected and not receipt.get('unresolved_issues') and receipt.get('approved') is True):
            result['visual_review_status']='approved'
        else:result['visual_review_status']='incomplete_or_stale'
    if result['structural_status']=='pass' and result['render_status']=='pass' and result['visual_review_status']=='approved' and grounding['publication_ready'] and result['coverage']['scope_complete']:
        result['publication_status']='ready_with_declared_source_basis'
    write(assets/'unified_quality.json',result)
    return result


def render(docx: Path, *, rasterize=True) -> dict:
    """Use the single hash-bound renderer shared by CLI and release checks."""
    from tools.release_checks import render_course
    docx=Path(docx).resolve()
    office=os.environ.get('LEARNING_OFFICE') or shutil.which('soffice') or shutil.which('libreoffice')
    if not office:
        candidate=Path('/Applications/LibreOffice.app/Contents/MacOS/soffice')
        office=str(candidate) if candidate.is_file() else None
    if not office:raise RuntimeError('Set LEARNING_OFFICE to an authorized headless LibreOffice executable.')
    if docx.name!='Study_Guide.docx' or docx.parent.parent.resolve()!=(ROOT/'output').resolve():
        raise ValueError('The canonical renderer expects output/<course>/Study_Guide.docx')
    render_course(docx.parent.name,office)
    return json.loads((docx.parent/'assets/render/render_report.json').read_text())


def verify_python_labs() -> dict:
    """Execute only the maintained, reviewed enhancement corpus, not source documents.

    This is a bounded test runner, not a security sandbox for hostile code.
    """
    source=ROOT/'knowledge/python-zero-to-ai/unified-enhancement.json'
    data=json.loads(source.read_text());results=[]
    for lab in data['foundation_labs']:
        with tempfile.TemporaryDirectory(prefix='learning-lab-') as temporary:
            path=Path(temporary)/'example.py';path.write_text(lab['code'])
            env={k:v for k,v in os.environ.items() if k in {'PATH','SYSTEMROOT','WINDIR','LANG','LC_ALL'}}
            env.update({'HOME':temporary,'TMPDIR':temporary,'PYTHONIOENCODING':'utf-8','PYTHONUTF8':'1'})
            run=subprocess.run([sys.executable,'-I',str(path)],cwd=temporary,env=env,text=True,capture_output=True,timeout=15)
            passed=run.returncode==0 and run.stdout==lab['expected_stdout']
            results.append({'id':lab['id'],'passed':passed,'returncode':run.returncode,'stdout':run.stdout,'expected_stdout':lab['expected_stdout'],'stderr':run.stderr,'code_sha256':hashlib.sha256(lab['code'].encode()).hexdigest()})
    report={'scope':'Maintained supplemental Python execution labs only; no claim that all legacy examples or production projects were executed.','python':sys.version.split()[0],'corpus_sha256':digest(source),'passed':all(r['passed'] for r in results),'checks':results}
    write(ROOT/'output/python_zero_to_ml_ai/assets/example_verification.json',report)
    return report


def require_publication_ready(slug: str, content: Path | None = None):
    report=audit(ROOT/'output'/slug/'Study_Guide.docx',content)
    if report['publication_status']!='ready_with_declared_source_basis':
        raise SystemExit('Publication blocked: '+report['structural_status']+' structure, '+report['render_status']+' rendering, '+report['visual_review_status']+' visual review, '+report['grounding']['status']+' claim support. The generated guide remains a draft; no learner state was changed.')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('course',nargs='?');parser.add_argument('--render',action='store_true');parser.add_argument('--require-ready',action='store_true');parser.add_argument('--verify-python',action='store_true')
    args=parser.parse_args()
    if args.verify_python:
        r=verify_python_labs();print(json.dumps({'passed':r['passed'],'checks':len(r['checks'])}));return 0 if r['passed'] else 1
    if not args.course:parser.error('course is required')
    if not all(c.isalnum() or c in '_-' for c in args.course):parser.error('invalid course slug')
    docx=ROOT/'output'/args.course/'Study_Guide.docx'
    if args.render:render(docx)
    r=audit(docx,ROOT/'input'/args.course/'study_package.json')
    print(json.dumps(r,indent=2,ensure_ascii=False))
    if args.require_ready and r['publication_status']!='ready_with_declared_source_basis':return 2
    return 0 if r['structural_status']=='pass' and r['render_status'] not in {'fail','stale'} and (not args.render or r['render_status']=='pass') else 1


if __name__=='__main__':raise SystemExit(main())
