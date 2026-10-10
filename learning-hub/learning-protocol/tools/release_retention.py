"""Bounded cache retention after a complete release bundle exists.

Only the selected courses' matching generated render caches are eligible.
Changed files and failed inspections are preserved and reported, never hidden.
"""
from pathlib import Path
import re
from tools.compact_render_evidence import compact_course


def compact_release_caches(root, records):
    root=Path(root).resolve();owner=root/'output';results=[]
    for record in records:
        slug=record.get('course')
        if not isinstance(slug,str) or not re.fullmatch(r'[A-Za-z0-9_-]+',slug):
            raise ValueError('Invalid release course identity')
        assets=owner/slug/'assets'
        if not assets.resolve().is_relative_to(owner):
            raise ValueError('Release cache escapes its owning output folder')
        if not (assets/'render').exists():
            results.append({'course':slug,'skipped':'No render cache exists','files':0,'bytes':0});continue
        try:
            result=compact_course(assets,apply=True,
                expected_docx_sha256=record['docx_sha256'],expected_pdf_sha256=record['pdf_sha256'])
        except (OSError,ValueError,KeyError,TimeoutError) as error:
            result={'files':0,'bytes':0,'warning':'Cache retained: '+str(error)}
        results.append({'course':slug,**result})
    return {'policy':'verified-render-cache-compaction-v1','courses':results,
        'files':sum(r['files'] for r in results),'bytes':sum(r['bytes'] for r in results),
        'warnings_present':any(r.get('warning') or r.get('warnings') for r in results),
        'source_documents_personal_files_and_release_preserved':True}
