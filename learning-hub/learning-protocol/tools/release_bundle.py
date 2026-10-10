"""Build one versioned, complete review bundle without partial-folder collisions.

Does not browse, publish or overwrite personal copies. DOCX plus optional complete
HTML alternatives enter the SAME final manifest and ZIP, after all checks pass.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from filelock import FileLock
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.export_guides import export
from tools.guide_progress_reader import inspect_html
from tools.local_artifacts import export_destination
from tools.reproducible_build import digest
from tools.release_retention import compact_release_caches


def interactive_record(html:Path,receipt:Path,docx_record:dict):
    """Inspect saved data, never execute an uploaded HTML file."""
    html=Path(html);receipt=Path(receipt)
    if html.is_symlink() or receipt.is_symlink():raise ValueError('Symlinked release input')
    if html.suffix!='.html':raise ValueError('Interactive alternative must be HTML')
    record=inspect_html(html)
    state=record['state']
    if record['snapshot_stale'] or any(state['checked'].values()) or state['needs_review'] or state['archived']:
        raise ValueError('Only pristine, current progress templates may be released')
    source=html.read_text(encoding='utf-8')
    from tools.listening_practice import release_safe
    release_safe(source)
    matches=re.findall(r'<script id="learning-progress-data" type="application/json">(.*?)</script>',source,re.S)
    data=json.loads(matches[0]);check=json.loads(receipt.read_text())
    file_hash=digest(html)
    if data.get('source_docx_sha256')!=docx_record['docx_sha256'] or data.get('pdf_sha256')!=docx_record['pdf_sha256']:
        raise ValueError('Interactive edition is bound to a different Word/PDF build')
    required=('passed','actual_download_reopened','checked_state_persisted',
              'live_unit_and_overall_percent','all_pages_and_text_preserved',
              'json_export_import','wrong_course_rejected','no_external_requests')
    if data.get('reader_profile')=='offline-links-v2':
        required+=('internal_answer_return_round_trip','link_overlay_alignment','links_survive_saved_copy','keyboard_link_activation','safe_external_link_policy')
    if any(check.get(k) is not True for k in required) or check.get('runtime_errors'):
        raise ValueError('Complete saved-copy browser acceptance did not pass')
    if check.get('source_sha256')!=file_hash or check.get('sections')!=len(record['manifest']['items']) or check.get('rendered_pages')!=docx_record['pages']:
        raise ValueError('Browser receipt is stale or belongs to a different guide')
    return {'filename':html.name,'sha256':file_hash,'bytes':html.stat().st_size,
        'course':docx_record['course'],'pages':check['rendered_pages'],'sections':check['sections'],
        'source_docx_sha256':data['source_docx_sha256'],'pdf_sha256':data['pdf_sha256'],
        'browser_receipt_sha256':digest(receipt),'browser_version':check.get('browser_version'),
        'actual_download_reopened':True,'requires_network':False,'save_required':True,
        'completion_is_not_mastery':True,'reader_profile':data.get('reader_profile'),
        'navigation_checked':check.get('internal_answer_return_round_trip',False),'link_inventory':record.get('links')}


def checked_revision():
    result=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True,check=True)
    state=subprocess.run(['git','status','--porcelain=v1','--untracked-files=all'],cwd=ROOT,text=True,capture_output=True,check=True)
    if state.stdout.strip():raise ValueError('Commit and review source changes before release packaging')
    return result.stdout.strip()


def bundle(destination,*,slugs=None,interactive=None,keep_render_cache=False):
    revision=checked_revision()
    destination=export_destination(destination,root=ROOT)
    archive=destination.with_name(destination.name+'.zip')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with FileLock(str(destination.parent/'.release-bundle.lock'),timeout=20):
        if destination.exists() or archive.exists():raise FileExistsError('Select a fresh release version; nothing overwritten')
        with tempfile.TemporaryDirectory(prefix='.bundle-stage-',dir=destination.parent) as temp:
            stage=Path(temp)/'bundle'
            base=export(stage,slugs)
            by_course={r['course']:r for r in base['manifest']['files']}
            html_records=[];seen=set()
            for addition in interactive or []:
                if set(addition)!={'course','html','browser_receipt'}:raise ValueError('Unexpected interactive specification')
                course=addition['course']
                if course not in by_course or course in seen:raise ValueError('Unknown or duplicated interactive course')
                seen.add(course)
                source=Path(addition['html']);receipt=Path(addition['browser_receipt'])
                info=interactive_record(source,receipt,by_course[course])
                if (stage/source.name).exists():raise ValueError('Release asset name collision')
                shutil.copy2(source,stage/source.name)
                if digest(stage/source.name)!=info['sha256']:raise IOError('Interactive copy mismatch')
                evidence_name=course+'_browser_acceptance.json'
                shutil.copy2(receipt,stage/evidence_name)
                html_records.append(info)
            manifest=base['manifest']
            if manifest['source_commit']!=revision:raise ValueError('Source revision changed during export')
            manifest.update(edition='unified learning review edition',bundle_schema='learning-review-bundle-v1',
                interactive_alternatives=html_records,release_ready=True,
                review_status='partial factual/pedagogical review; not fully certified',
                cache_policy='manual-retention' if keep_render_cache else 'compact-verified-render-caches-after-packaging')
            (stage/'RELEASE_MANIFEST.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
            readme=stage/'READ_ME.md'
            readme.write_text(readme.read_text()+'\n## Choose one format per course\n\nWord is editable and compact; its checkbox percentages are refreshable snapshots. HTML is a complete offline alternative with immediate unit/overall progress. Use Save my copy before closing or uploading it. Checkmarks record self-reported section completion, not mastery. No four companion documents are required. The large German HTML embeds every rendered page.\n')
            checks=stage/'CHECKSUMS.sha256'
            checks.write_text(''.join(digest(p)+'  '+p.name+'\n' for p in sorted(stage.iterdir()) if p.is_file() and p!=checks))
            full=Path(temp)/'complete.zip'
            with zipfile.ZipFile(full,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as zipped:
                for path in sorted(stage.iterdir()):
                    if not path.is_file() or path.suffix not in {'.docx','.html','.json','.md','.sha256'}:
                        raise ValueError('Unexpected release asset type')
                    zipped.write(path,path.name)
            with zipfile.ZipFile(full) as zipped:
                if zipped.testzip() is not None:raise IOError('ZIP integrity failed')
                if set(zipped.namelist())!={p.name for p in stage.iterdir()}:raise IOError('ZIP omitted an asset')
            if destination.exists() or archive.exists():raise FileExistsError('Destination appeared during preparation')
            if checked_revision()!=revision:raise ValueError('Source changed while packaging')
            stage.rename(destination)
            try:full.rename(archive)
            except Exception:
                # Keep the validated directory for recovery; never delete completed deliverables.
                raise RuntimeError('Verified folder retained, ZIP move failed: '+str(destination))
    retention=({'policy':'manual-retention','files':0,'bytes':0,'warnings_present':False}
        if keep_render_cache else compact_release_caches(ROOT,manifest['files']))
    from tools.render_pipeline import store
    store(ROOT/'output/_checks/latest-release-retention.json',retention)
    return {'retention':retention,'directory':str(destination),'zip':str(archive),'zip_sha256':digest(archive),
            'manifest':manifest,'all_assets_in_zip':True}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path);parser.add_argument('courses',nargs='*')
    parser.add_argument('--interactive-spec',type=Path)
    parser.add_argument('--keep-render-cache',action='store_true',help='Keep generated page rasters for a continuing explicit visual review')
    args=parser.parse_args()
    spec=json.loads(args.interactive_spec.read_text()) if args.interactive_spec else []
    print(json.dumps(bundle(args.destination,slugs=args.courses,interactive=spec,keep_render_cache=args.keep_render_cache),indent=2,ensure_ascii=False))
