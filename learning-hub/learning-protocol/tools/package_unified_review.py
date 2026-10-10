"""Package generated guides as an explicitly labelled review edition, not publication.

Only DOCX files and the review manifest enter the ZIP. No source originals,
fonts, learner records, credentials, or internal rendered pages are included.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import zipfile
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from tools.unified_quality import audit
from tools.local_artifacts import export_destination

TITLES = {
    'introduction_to_computer_vision': 'Computer Vision',
    'python_zero_to_ml_ai': 'Python - From Foundations to Production AI',
    'german_a1_b2_researched': 'German A1-B2',
    'math_analysis': 'Mathematics - Analysis',
    'statistics': 'Statistics', 'cloud_computing': 'Cloud Computing',
    'german_a1': 'German A1', 'german_a2': 'German A2',
    'german_b1': 'German B1', 'german_b2': 'German B2',
}


def package_review(destination: Path, *, allow_external=False) -> dict:
    destination=export_destination(destination,root=ROOT,allow_external=allow_external)
    if destination.suffix.lower()!=".zip":raise ValueError("Choose a .zip output")
    if destination.exists():
        raise FileExistsError('Refusing to replace an existing review ZIP')
    destination.parent.mkdir(parents=True, exist_ok=True)
    records, files = [], []
    for slug, title in TITLES.items():
        contract = ROOT/'input'/slug/'study_package.json'
        document = ROOT/'output'/slug/'Study_Guide.docx'
        quality = audit(document, contract)
        if quality['structural_status'] != 'pass' or quality['render_status'] != 'pass':
            raise ValueError('Build/render integrity must pass before review export: ' + slug)
        package = json.loads(contract.read_text())
        folder = ('Optional German Levels/' if slug in {'german_a1','german_a2','german_b1','german_b2'} else '') + title
        path = folder + '/Study_Guide.docx'
        files.append((document, path))
        records.append({'course': slug, 'title': title, 'file': path,
            'docx_sha256': quality['docx_sha256'], 'pdf_sha256': quality['pdf_sha256'],
            'pages_in_review_renderer': quality['pages'], 'counts': quality['counts'],
            'units': len(package['units']), 'sections': sum(len(u['sections']) for u in package['units']),
            'source_basis': quality['source_basis'], 'structural_status': 'pass',
            'render_status': 'pass', 'visual_review_status': quality['visual_review_status']})
    manifest = {'edition': 'generated review edition', 'created_at': datetime.now(timezone.utc).isoformat(),
        'guides': records, 'default': 'One complete guide per course/program; level-specific German guides are optional alternatives.',
        'published_to_learner_runtime': False, 'learner_state_changed': False,
        'pending_courses': ['artificial_intelligence: no authored contract in the available source set'],
        'review_limit': 'All pages rendered and geometry checked; complete page-by-page visual and pedagogical approval is not claimed.'}
    readme = '''# Unified Learning Guides — generated review edition

Start with the single Study_Guide.docx in the course or program folder.
The complete German A1-B2 guide is the default; Optional German Levels contains
alternative level-specific guides, not extra required companion documents.

Each guide includes its front glossary, lessons, visuals, worked/model examples,
practice, internal answer links, assessment/revision material and tutor guidance.
Source originals, developer files, fonts and learner state are not included.

All documents were generated, structurally checked and rendered. Selected pages
were visually inspected; complete page-by-page visual/pedagogical approval remains
pending and is not implied by this review export. No learner mastery is recorded.
Mathematics, Statistics and Cloud Computing retain an explicit
contract-only source basis where their original university materials were absent.
Artificial Intelligence remains pending its authored course contract.

REVIEW_MANIFEST.json records exact artifact hashes, counts and source limitations.
'''
    with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED) as archive:
        for source, name in files: archive.write(source, name)
        archive.writestr('START_HERE.md', readme)
        archive.writestr('REVIEW_MANIFEST.json', json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, nargs='?')
    parser.add_argument('--allow-external-output',action='store_true')
    args = parser.parse_args()
    args.destination=export_destination(args.destination,root=ROOT,allow_external=args.allow_external_output,suffix=".zip")
    report = package_review(args.destination,allow_external=args.allow_external_output)
    print(json.dumps({'zip': str(args.destination), 'guides': len(report['guides']),
        'bytes': args.destination.stat().st_size,
        'sha256': hashlib.sha256(args.destination.read_bytes()).hexdigest()}, indent=2))
    return 0


if __name__ == '__main__': raise SystemExit(main())
