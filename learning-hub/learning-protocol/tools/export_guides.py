"""Export selected verified review artifacts with hashes; never publish learner state."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.reproducible_build import digest
from tools.unified_quality import audit
from tools.local_artifacts import export_destination
NAMES={'introduction_to_computer_vision':'Computer_Vision_Illustrated_Study_Guide.docx',
       'python_zero_to_ml_ai':'Python_Illustrated_Study_Guide.docx',
       'german_a1_b2_researched':'German_A1_B2_Illustrated_Study_Guide.docx'}


def export(destination:Path | None = None,slugs=None, *, allow_external=False):
    destination=export_destination(destination,root=ROOT,allow_external=allow_external)
    archive_path=destination.with_name(destination.name+".zip")
    if archive_path.exists():raise FileExistsError("Release ZIP already exists; select a new version.")
    if destination.exists():raise FileExistsError('Use a new versioned export directory; prior deliverables are retained.')
    slugs=slugs or list(NAMES);records=[];prepared=[]
    # Validate every requested artifact before creating a partially trusted export.
    for slug in slugs:
        if not slug or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789_-' for c in slug):raise ValueError('Invalid course slug')
        doc=ROOT/'output'/slug/'Study_Guide.docx';contract=ROOT/'input'/slug/'study_package.json'
        report=audit(doc,contract)
        if report['structural_status']!='pass' or report['render_status']!='pass':
            raise ValueError('Build/render checks did not pass for '+slug+': '+str(report.get('errors',[]))+str(report.get('render_errors',[])))
        from tools.guide_progress import inspect_docx as inspect_progress
        progress=inspect_progress(doc)
        if any(progress['state']['checked'].values()) or progress['state']['needs_review'] or progress['state']['archived']:
            raise ValueError('Release export must not include personal completion records: '+slug)
        package=json.loads(contract.read_text());name=NAMES.get(slug,slug+'_Study_Guide.docx')
        prepared.append((doc,name))
        records.append({'course':slug,'filename':name,'docx_sha256':report['docx_sha256'],
            'pdf_sha256':report['pdf_sha256'],'pages':report['pages'],'counts':report['counts'],
            'units':len(package['units']),'sections':sum(len(u['sections']) for u in package['units']),
            'source_basis':report['source_basis'],'visual_review_status':report['visual_review_status'],
            'claim_evidence_status':report['grounding']['status'],
            'claim_evidence_coverage':report['grounding']['coverage'],
            'claim_review_complete':report['grounding']['publication_ready'],
            'scope_complete':report['coverage']['scope_complete'],
            'coverage_gap_count':len(report['coverage']['gaps']),
            'lexical_metadata_complete':report['coverage']['lexical']['metadata_complete'] if report['coverage'].get('lexical') else None})
    result=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True)
    commit=result.stdout.strip() if result.returncode==0 else 'unversioned'
    manifest={'edition':'3.0.0 illustrated review guides','source_commit':commit,
       'exported_at':datetime.now(timezone.utc).isoformat(),'files':records,
       'single_file_policy':'One complete DOCX per course/program; no required companion files.',
       'learner_state_changed':False,'full_manual_proofreading':'Not claimed; see the exact reviewed-page report.',
       'source_limit':'Rebuilding retained content is not fresh line-by-line source verification. Claim-support coverage is disclosed per guide; a partial ledger is not full factual approval.'}
    destination.mkdir(parents=True)
    for source,name in prepared:
        target=destination/name;shutil.copy2(source,target)
        if digest(source)!=digest(target):raise IOError('Export hash mismatch: '+name)
    (destination/'RELEASE_MANIFEST.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    (destination/'READ_ME.md').write_text('# Illustrated Learning Guides\n\nOpen the single Word guide for the course. The full German A1–B2 program is one file.\n\nThe terracotta design, front glossary, unit tutor prompts, objectives, teaching, images, worked examples, practice, linked answers and revision are integrated. These are review downloads, not certifications of learner mastery or full human proofreading. The manifest records the exact source commit, file hashes and source limitations.\n')
    checks=''.join(digest(p)+'  '+p.name+'\n' for p in sorted(destination.iterdir()) if p.is_file())
    (destination/'CHECKSUMS.sha256').write_text(checks)
    if archive_path.exists():raise FileExistsError('Release ZIP already exists')
    with zipfile.ZipFile(archive_path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for path in sorted(destination.iterdir()):
            if path.suffix.lower() in {'.ttf','.otf','.ttc','.woff','.woff2'}:raise ValueError('Fonts must not be exported')
            archive.write(path,path.name)
    return {'directory':str(destination),'zip':str(archive_path),'zip_sha256':digest(archive_path),'manifest':manifest}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path,nargs='?',help='Default: timestamped output/exports folder; relative paths are rooted in learning-protocol.')
    p.add_argument('courses',nargs='*')
    p.add_argument('--allow-external-output',action='store_true',help='Use only when the user explicitly requested an outside destination.')
    a=p.parse_args()
    print(json.dumps(export(a.destination,a.courses,allow_external=a.allow_external_output),indent=2,ensure_ascii=False))
