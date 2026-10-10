#!/usr/bin/env python3
"""Run environment, compiler, Agent Skills, and workspace health checks for KopfSprung."""
from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import sys
from pathlib import Path

from _common import expand, load_json


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workspace')
    ap.add_argument('--skills-root', default='~/.agents/skills')
    args = ap.parse_args()
    package = Path(__file__).resolve().parents[1]
    checks = []

    def add(name, ok, detail, optional=False):
        checks.append({'check': name, 'ok': bool(ok), 'optional': optional, 'detail': str(detail)})

    add('python-version', sys.version_info >= (3, 10), platform.python_version())
    add('package-version', (package/'VERSION').exists(), (package/'VERSION').read_text().strip() if (package/'VERSION').exists() else 'missing')
    add('unified-cli', (package/'aion.py').is_file(), package/'aion.py')
    add('course-compiler', (package/'tools/course_intake.py').is_file(), package/'tools')

    root = expand(args.skills_root)
    expected = [p.name for p in (package/'skills').iterdir() if p.is_dir() and (p/'SKILL.md').exists()]
    found = [x for x in expected if (root/x/'SKILL.md').exists()]
    add('skills-root', root.exists(), root)
    add('forge-skills-installed', len(found) == len(expected), f'{len(found)}/{len(expected)}')
    add('book-to-skill-installed', (root/'book-to-skill'/'SKILL.md').exists(), 'optional reference compiler', optional=True)

    for module, purpose in [
        ('docx', 'DOCX build'), ('pptx', 'PowerPoint extraction'), ('fitz', 'PDF/render'),
        ('pypdf', 'PDF extraction fallback'), ('lxml', 'OOXML'), ('sympy', 'symbolic verification')
    ]:
        add(f'python-module-{module}', importlib.util.find_spec(module) is not None, purpose, optional=False)

    for command, optional in [('git', False), ('pdftotext', True), ('soffice', True), ('libreoffice', True), ('pdftoppm', True)]:
        found_path = shutil.which(command)
        add(command, found_path is not None, found_path or 'not found', optional=optional)

    if args.workspace:
        ws = expand(args.workspace)
        req = [
            'configuration.json', 'profile/learner-profile.json', 'progress/progress.json',
            'reviews/review-queue.json', 'misconceptions/misconception-log.json',
            'sources/source-manifest.json', 'courses/README.md', 'artifacts/README.md',
            'skills/README.md', 'curricula/README.md'
        ]
        missing = [x for x in req if not (ws/x).exists()]
        add('workspace-state', not missing, ('missing: ' + ', '.join(missing)) if missing else ws)
        if not missing:
            try:
                for x in req[:6]:
                    load_json(ws/x)
                add('workspace-json', True, 'all required JSON parsed')
            except SystemExit as exc:
                add('workspace-json', False, exc)

    hard_failures = [c for c in checks if not c['ok'] and not c['optional']]
    print(json.dumps({'platform': platform.platform(), 'checks': checks, 'hard_failures': len(hard_failures)}, indent=2))
    return 1 if hard_failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
