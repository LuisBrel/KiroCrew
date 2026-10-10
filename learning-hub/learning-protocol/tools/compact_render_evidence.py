"""Evict reconstructable page rasters while retaining exact PDFs and QA records.

Read-only by default. Superseded hash-matching generated PDFs may be removed only
when the current checked PDF is intact. Never touches DOCX, source originals,
personal copies, annotations, figure assets or releases. A changed PDF/raster is not assumed disposable.
"""
from __future__ import annotations
import argparse,hashlib,json,re,sys
from pathlib import Path
from filelock import FileLock
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.reproducible_build import digest
from tools.render_pipeline import store


def compact_course(assets, *, apply=False, expected_docx_sha256=None, expected_pdf_sha256=None):
    assets=Path(assets)
    if assets.is_symlink() or (assets/'render').is_symlink():raise ValueError('Symlinked render cache')
    with FileLock(str(assets/'render.lock'),timeout=10):
        return _compact_locked(assets,apply=apply,expected_docx_sha256=expected_docx_sha256,
            expected_pdf_sha256=expected_pdf_sha256)


def _compact_locked(assets, *, apply=False, expected_docx_sha256=None, expected_pdf_sha256=None):
    removed=0;size=0;warnings=[]
    pointer_file=assets/'render/render_report.json'
    if pointer_file.is_symlink():raise ValueError('Symlinked render pointer')
    current=json.loads(pointer_file.read_text()) if pointer_file.is_file() else {}
    relative=current.get('pdf_name','')
    current_pdf=assets/'render'/relative
    relative_safe=bool(relative and not Path(relative).is_absolute() and '..' not in Path(relative).parts and len(Path(relative).parts)==2 and Path(relative).name=='Study_Guide.pdf')
    can_prune_old=bool(relative_safe and current_pdf.is_file() and not current_pdf.is_symlink() and not current_pdf.parent.is_symlink() and current.get('structure_pass') is True and current.get('geometry_issue_pages')==0 and digest(current_pdf)==current.get('pdf_sha256'))
    if expected_docx_sha256 is not None or expected_pdf_sha256 is not None:
        docx=assets.parent/'Study_Guide.docx'
        if (not expected_docx_sha256 or not expected_pdf_sha256 or not can_prune_old
            or not docx.is_file() or docx.is_symlink()
            or digest(docx)!=expected_docx_sha256
            or current.get('docx_sha256')!=expected_docx_sha256
            or current.get('pdf_sha256')!=expected_pdf_sha256):
            raise ValueError('Release source or current checked PDF changed; cache retained')
    for directory in sorted((assets/'render').iterdir()):
        if not directory.is_dir() or directory.is_symlink():continue
        source=directory/'render-report.json';pdf=directory/'Study_Guide.pdf'
        if not source.is_file() or source.is_symlink() or not pdf.is_file() or pdf.is_symlink():continue
        report=json.loads(source.read_text())
        if digest(pdf)!=report.get('pdf_sha256'):
            warnings.append('Changed PDF retained: '+directory.name);continue
        candidates=[]
        for name,expected in report.get('page_sha256',{}).items():
            if not re.fullmatch(r'page-\d{1,6}\.png',name):raise ValueError('Invalid recorded raster name')
            path=directory/name
            if not path.exists():continue
            if path.is_symlink() or digest(path)!=expected:
                warnings.append('Changed raster retained: '+name);continue
            candidates.append(path)
        for name in report.get('contact_sheets',[]):
            if not re.fullmatch(r'overview-\d{1,6}-\d{1,6}\.png',name):raise ValueError('Invalid contact-sheet name')
            path=directory/name
            if not path.is_file() or path.is_symlink():continue
            with path.open('rb') as file:magic=file.read(8)
            recorded=report.get('contact_sheet_sha256',{}).get(name)
            if magic==b'\x89PNG\r\n\x1a\n' and recorded and digest(path)==recorded:candidates.append(path)
        old_pdf=can_prune_old and pdf.resolve()!=current_pdf.resolve()
        if old_pdf:candidates.append(pdf)
        if not candidates:continue
        count=len(candidates);bytes_=sum(path.stat().st_size for path in candidates)
        if apply:
            for path in candidates:path.unlink()
            report['raster_cache_retained']=False
            if old_pdf:report['pdf_cache_retained']=False;report['pdf_eviction']='Superseded hash-verified generated PDF; the current checked PDF remains.'
            report['raster_eviction']={'files':count,'bytes':bytes_,'basis':'Disposable rendered views; hash-matching PDF and all recorded page hashes remain. Re-render to recreate.'}
            store(source,report)
            pointer=assets/'render/render_report.json'
            if pointer.is_file():
                current=json.loads(pointer.read_text())
                if current.get('cache_key')==report.get('cache_key'):
                    current['raster_cache_retained']=False;current['raster_eviction']=report['raster_eviction'];store(pointer,current)
        removed+=count;size+=bytes_
    return {'files':removed,'bytes':size,'applied':apply,'warnings':warnings,'current_pdf_reports_originals_and_personal_files_preserved':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('courses',nargs='*')
    a=p.parse_args();courses=a.courses or sorted(path.parent.parent.name for path in (ROOT/'output').glob('*/assets/render'))
    results=[]
    for slug in courses:
        if not re.fullmatch('[A-Za-z0-9_-]+',slug):raise ValueError('Invalid course')
        assets=ROOT/'output'/slug/'assets'
        if (assets/'render').is_dir():results.append({'course':slug,**compact_course(assets,apply=a.apply)})
    report={'applied':a.apply,'courses':results,'bytes':sum(r['bytes'] for r in results),'files':sum(r['files'] for r in results)}
    destination=ROOT/'output/_checks/render-compaction.json';destination.parent.mkdir(exist_ok=True,parents=True);store(destination,report)
    print(json.dumps(report,indent=2))
