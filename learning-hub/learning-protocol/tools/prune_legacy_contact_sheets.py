"""Remove explicitly approved obsolete diagnostic contact sheets, not source images.

Some old renderers listed sheets without hashes, so conservative compaction kept
them. This separate opt-in checks the exact recorded names, generated dimensions,
current checked PDF, pending-review state and unchanged planning hashes. It never
claims a retrospective hash proves absence of earlier edits. The user's approval
is specifically to remove obsolete generated diagnostic overviews.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import sys
from filelock import FileLock
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.reproducible_build import digest
from tools.render_pipeline import store


def plan(assets):
    assets=Path(assets);base=assets/'render'
    if assets.is_symlink() or base.is_symlink():raise ValueError('Symlinked cache is not eligible')
    pointer=base/'render_report.json'
    if pointer.is_symlink():raise ValueError('Symlinked render receipt')
    current=json.loads(pointer.read_text())
    name=current.get('pdf_name','');relative=Path(name)
    if not name or relative.is_absolute() or '..' in relative.parts or len(relative.parts)!=2:raise ValueError('Unsafe current PDF identity')
    pdf=base/relative;doc=assets.parent/'Study_Guide.docx'
    if pdf.is_symlink() or pdf.parent.is_symlink() or not pdf.is_file() or digest(pdf)!=current.get('pdf_sha256'):
        raise ValueError('Current matching PDF must be preserved')
    if not doc.is_file() or digest(doc)!=current.get('docx_sha256') or current.get('structure_pass') is not True or current.get('geometry_issue_pages')!=0:
        raise ValueError('Current document/render evidence must pass')
    files=[];skipped=[]
    for directory in sorted(base.iterdir()):
        if not directory.is_dir() or directory.is_symlink() or directory==pdf.parent:continue
        report_path=directory/'render-report.json'
        if not report_path.is_file() or report_path.is_symlink():continue
        report=json.loads(report_path.read_text())
        visual=report.get('visual_review',{})
        if visual.get('status') in {'approved','pass','reviewed'} or visual.get('reviewed_pages'):
            skipped.append(directory.name+': has recorded manual review');continue
        for name in report.get('contact_sheets',[]):
            if not re.fullmatch(r'overview-\d{4,6}-\d{4,6}\.png',name):raise ValueError('Unsafe recorded sheet name')
            path=directory/name
            if not path.exists():continue
            if path.is_symlink():skipped.append(str(path)+': symlink');continue
            expected=report.get('contact_sheet_sha256',{}).get(name)
            observed=digest(path)
            if expected and expected!=observed:skipped.append(str(path)+': changed recorded sheet');continue
            with Image.open(path) as image:
                if image.format!='PNG' or image.size!=(1500,2240):
                    skipped.append(str(path)+': unexpected image dimensions');continue
                image.verify()
            files.append({'path':str(path),'sha256':observed,'bytes':path.stat().st_size,
                'basis':'Recorded generated contact sheet; explicit obsolete-diagnostic approval',
                'historical_hash_available':bool(expected)})
    return {'files':files,'bytes':sum(f['bytes'] for f in files),'skipped':skipped,
        'current_pdf_sha256':digest(pdf),'source_docx_sha256':digest(doc)}


def run(assets,*,apply=False,authorize_legacy=False):
    assets=Path(assets)
    with FileLock(str(assets/'render.lock'),timeout=10):
        report=plan(assets)
        if apply:
            if not authorize_legacy:raise ValueError('Explicit approval for legacy diagnostic sheets required')
            for entry in report['files']:
                path=Path(entry['path'])
                if path.is_symlink() or digest(path)!=entry['sha256']:raise ValueError('A sheet changed after planning')
            store(assets/'legacy-contact-sheet-removal.json',report)
            for entry in report['files']:Path(entry['path']).unlink()
    return {'files':len(report['files']),'bytes':report['bytes'],'applied':apply,'skipped':report['skipped'],
        'source_documents_and_current_pdf_unchanged':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true')
    p.add_argument('--authorize-legacy-overviews',action='store_true');a=p.parse_args()
    results=[]
    for assets in sorted((ROOT/'output').glob('*/assets')):
        if (assets/'render/render_report.json').is_file():
            results.append({'course':assets.parent.name,**run(assets,apply=a.apply,authorize_legacy=a.authorize_legacy_overviews)})
    report={'courses':results,'bytes':sum(x['bytes'] for x in results),'files':sum(x['files'] for x in results),'applied':a.apply}
    store(ROOT/'output/_checks/legacy-contact-sheet-removal.json',report)
    print(json.dumps(report,indent=2))
