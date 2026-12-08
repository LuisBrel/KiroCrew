#!/usr/bin/env python3
"""Prepare course-specific tutor definitions for an offline integration candidate."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
import sys

from stage_roadmap_return import APP, FORMAT, load, write
from compile_roadmap_paths import clean_text

sys.path.insert(0, str(APP))
import register_course

FOUNDATION_BEGIN = '<!-- foundational-pedagogy:v1 -->'
FOUNDATION_END = '<!-- /foundational-pedagogy:v1 -->'
WORKING_MODES = '# Shared specialist-team working modes'
PLACEHOLDER = re.compile(r'\{[A-Z][A-Z0-9_]*\}')


def authored_parts(markdown: str) -> tuple[str, str, str]:
    found = re.findall(r'(?ms)^## ([^\n]+)\n(.*?)(?=^## |\Z)', markdown)
    pedagogy, traps, examples = [], [], []
    for heading, content in found:
        name = heading.casefold()
        part = f'### {heading}\n{content.strip()}'
        if 'trap' in name:
            traps.append(part)
        elif any(value in name for value in ('diagnostic', 'phase ', 'teaching behavio')):
            pedagogy.append(part)
        elif any(value in name for value in ('example', 'transfer', 'rubric')):
            examples.append(part)
    if not pedagogy or not traps:
        raise ValueError('The teaching brief needs authored phases and beginner traps')
    return '\n\n'.join(pedagogy), '\n\n'.join(traps), '\n\n'.join(examples)


def draft(course: dict, titles: dict, markdown: str) -> dict:
    course_id = course['id']
    template = course['tutor_template']
    base = load(APP / 'agents' / f'{template}.json')
    tutor = register_course.tutor(base, template, titles[template], course_id, course['title'])
    host, _, _ = tutor['prompt'].partition(FOUNDATION_BEGIN)
    # The template's generic lifecycle and tool permissions survive. Discard its
    # subject-specific section before adding the reviewed course authoring brief.
    host = host.split('\n\n', 1)[0].replace(f'@learning-hub:{template}', f'@learning-hub:{course_id}') \
        .replace(f'tutor for {template}.', f'tutor for {course_id}.') + '\n\n' + host.split('\n\n', 1)[1]
    host = re.split(r'(?m)^##? (?:Python|SQL|Study)', host, maxsplit=1)[0].strip()
    plan, traps, examples = authored_parts(clean_text(markdown))
    mode = tutor['prompt'].split(WORKING_MODES, 1)[1]
    custom = (f'{FOUNDATION_BEGIN}\n\n'
              f'## Course Roadmap & Diagnostic Ladder (`{course_id}`)\n\n{plan}\n\n'
              f'## High-Yield Foundational Traps & Progressive Guard (`{course_id}`)\n\n{traps}\n\n'
              f'{examples}\n\n{FOUNDATION_END}')
    custom = PLACEHOLDER.sub(lambda match: f'`{match[0][1:-1]}`', custom)
    tutor['prompt'] = f'{host}\n\n{custom}\n\n{WORKING_MODES}{mode}'
    return tutor


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ('source', 'staged', 'destination'):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    if args.destination.exists():
        parser.error('destination must be a new directory')
    manifest = load(args.source / 'manifest.json')
    if manifest.get('format') != FORMAT:
        parser.error('unsupported research return format')
    titles, _ = register_course.catalog(APP)
    merged_slugs = set(load(Path(__file__).with_name('roadmap-return') / 'merges.json'))
    definitions = {}
    for course in manifest['courses']:
        slug = course['source_slug']
        if slug not in merged_slugs:
            brief = (args.staged / 'authoring' / slug / 'TUTOR.md').read_text(encoding='utf-8')
            definitions[course['id']] = draft(course, titles, brief)
    for slug, spec in definitions.items():
        write(args.destination / f'{slug}.json', spec)
    print(f'Prepared {len(definitions)} course-bound tutor drafts')


if __name__ == '__main__':
    main()
