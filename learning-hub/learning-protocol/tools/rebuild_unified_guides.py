"""Rebuild available reviewed contracts; never publish or alter learner state.

``--format html`` builds each offline Study_Guide.html (build_docs.py --format html) and then re-runs
the coverage gate CLI (guide_coverage.py) on the written file, and on every CEFR level file of a
split language programme.  ``--format docx`` (the default here, for check_build.py) builds the
Word guide and can render-check it with ``--render``.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import get_course_path, get_output_dir, list_available_courses


def _level_stages(folder: Path) -> list:
    """Coverage-gate stages for the level files a split programme build wrote."""
    manifest = folder/'levels'/'levels.json'
    if not manifest.is_file():
        return []
    stages = []
    for row in json.loads(manifest.read_text(encoding='utf-8')).get('files', []):
        name = row['name']
        html = folder/'levels'/('index.html' if name == 'index' else name + '.html')
        contract = folder/'levels'/(name + '.study_package.json')
        stages.append(('coverage-' + name, [sys.executable, str(ROOT/'tools/guide_coverage.py'), str(contract), str(html),
                                            '--out', str(folder/'levels'/(name + '.coverage.json'))]))
    return stages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('courses', nargs='*', help='Default: every authored course contract')
    parser.add_argument('--all', action='store_true', help='Every authored course contract (same as naming none)')
    parser.add_argument('--format', choices=('docx', 'html'), default='docx',
                        help='html: offline Study_Guide.html + coverage gate; docx: Word guide (default here)')
    parser.add_argument('--out', type=Path, help='Output root, one <out>/<slug>/ per course (default: output/)')
    parser.add_argument('--render', action='store_true', help='Render and check geometry; not visual approval')
    parser.add_argument('--office', default=os.environ.get('LEARNING_OFFICE') or shutil.which('soffice') or shutil.which('libreoffice'))
    args = parser.parse_args()
    if args.all and args.courses:
        parser.error('--all builds every contract; do not also name courses')
    if args.render and args.format == 'html':
        parser.error('--render checks DOCX page geometry; it does not apply to --format html')
    if args.render and args.out:
        parser.error('--render reads output/<slug>; it cannot be combined with --out')
    if args.render and not args.office:
        parser.error('--render requires --office or LEARNING_OFFICE')
    available = [slug for slug in list_available_courses()
                 if (Path(get_course_path(slug)) / 'study_package.json').is_file()]
    courses = list(dict.fromkeys(args.courses or available))
    if not courses:
        parser.error('No authored course contracts found; no courses were built')
    if any(not re.fullmatch(r'[A-Za-z0-9_-]+', slug) for slug in courses):
        parser.error('Course names must be simple repository slugs')
    missing = [slug for slug in courses if not (Path(get_course_path(slug)) / 'study_package.json').is_file()]
    if missing:
        parser.error('Missing authored course contracts: ' + ', '.join(missing))
    out_root = args.out.resolve() if args.out else Path(get_output_dir('batch', create=False)).parent
    results = []
    for slug in courses:
        folder = out_root/slug
        assets = folder/'assets'; assets.mkdir(parents=True, exist_ok=True)
        if args.format == 'html':
            stages = [('build', [sys.executable, str(ROOT/'tools/build_docs.py'), slug, '--format', 'html',
                                 '--output-dir', str(folder)]),
                      ('coverage', [sys.executable, str(ROOT/'tools/guide_coverage.py'),
                                    str(Path(get_course_path(slug))/'study_package.json'), str(folder/'Study_Guide.html'),
                                    '--out', str(assets/'coverage.json')])]
        else:
            build = [sys.executable, str(ROOT/'tools/build_docs.py'), slug]
            stages = [('build', build + (['--output-dir', str(folder)] if args.out else []))]
            if args.render:
                stages.append(('render', [sys.executable, str(ROOT/'tools/release_checks.py'), 'render', slug, '--office', args.office]))
        entry = {'course': slug, 'format': args.format, 'stages': [], 'status': 'pass'}
        index = 0
        while index < len(stages):
            label, command = stages[index]
            index += 1
            try:
                with (assets/('batch-'+label+'.log')).open('w', encoding='utf-8') as log:
                    run = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=1200)
                code = run.returncode
            except subprocess.TimeoutExpired:
                code = 124
                with (assets/('batch-'+label+'.log')).open('a', encoding='utf-8') as log:
                    log.write('\nStage exceeded its timeout.\n')
            except OSError as exc:
                code = 127
                with (assets/('batch-'+label+'.log')).open('a', encoding='utf-8') as log:
                    log.write('\nStage could not start: ' + str(exc) + '\n')
            entry['stages'].append({'stage': label, 'returncode': code})
            if code:
                entry['status'] = 'fail'
                break
            if args.format == 'html' and label == 'coverage':
                stages.extend(_level_stages(folder))
        results.append(entry)
        print(json.dumps(entry), flush=True)
    pending = sorted(set(list_available_courses()) - set(available))
    report = {'generated_at': datetime.now(timezone.utc).isoformat(), 'format': args.format, 'courses': results,
              'pending_authored_contracts': pending, 'courses_attempted': len(results),
              'courses_succeeded': sum(x['status'] == 'pass' for x in results),
              'render_requested': args.render, 'learner_state_changed': False,
              'published': False, 'visual_approval': 'separate reviewer receipt required'}
    target = out_root/'_batch/assets/rebuild_report.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='rebuild-', suffix='.json', dir=target.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(json.dumps(report, indent=2)+'\n')
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return 1 if any(x['status'] != 'pass' for x in results) else 0


if __name__ == '__main__':
    raise SystemExit(main())
