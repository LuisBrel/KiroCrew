"""Compatibility entry for the canonical unified-course assembler.

Dry-run by default. --apply retains the old contract before invoking maintained
German/Python enrichment. Other authored courses are preserved, not re-synthesized.
--build builds the selected guides without publishing or altering learner evidence.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('courses', nargs='*')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    if args.build and not args.apply: parser.error('--build requires --apply')
    slugs = args.courses or sorted(p.parent.name for p in (ROOT/'input').glob('*/study_package.json'))
    if any(not slug or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789_-' for c in slug) for slug in slugs):
        parser.error('Invalid course slug')
    report = {'applied': args.apply, 'courses': [], 'failures': [], 'learner_state_changed': False}
    for slug in slugs:
        path = ROOT/'input'/slug/'study_package.json'
        if not path.is_file():
            report['failures'].append({'course': slug, 'error': 'Missing authored contract; no substitute generated.'})
            continue
        original = path.read_bytes()
        package = json.loads(original)
        if args.apply:
            backup = ROOT/'output'/slug/'assets/contract_backups'/(hashlib.sha256(original).hexdigest()+'.json')
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists(): backup.write_bytes(original)
            from tools.enrich_unified_courses import enrich_german, enrich_python, save
            if slug in {'german_a1','german_a2','german_b1','german_b2','german_a1_b2_researched'}:
                path, package = enrich_german(slug)
                save(path, package)
            elif slug == 'python_zero_to_ml_ai':
                path, package = enrich_python()
                save(path, package)
        entry = {'course': slug, 'units': len(package['units']),
                 'sections': sum(len(u['sections']) for u in package['units'])}
        if args.build:
            assets = ROOT/'output'/slug/'assets'; assets.mkdir(parents=True, exist_ok=True)
            with (assets/'unified_build.log').open('w') as log:
                process = subprocess.run([sys.executable, str(ROOT/'tools/build_docs.py'), slug],
                    cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=1200)
            entry['build_returncode'] = process.returncode
            if process.returncode: report['failures'].append({'course': slug, 'error': 'Build failed.'})
        report['courses'].append(entry)
    if args.apply:
        target = ROOT/'output/_batch/assets/unified_assembly_report.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))
    return 1 if report['failures'] else 0


if __name__ == '__main__': raise SystemExit(main())
