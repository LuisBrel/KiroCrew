#!/usr/bin/env python3
"""Turn authored course milestones into course-scoped Project Studio briefs."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from compile_roadmap_paths import clean_text
from stage_roadmap_return import AUTHORING, FORMAT, load, write

PROJECT = re.compile(r'^(?:unit\s+\d+|project\s+\d+|milestone\s+\d+|p\d+\s*\(|capstone)\b', re.I)
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
AI_SECURITY_BRIEF = """**Goal.** Audit a local RAG demo with synthetic records. Show that each tool has
only the permissions it needs, that retrieved text stays data, and that logs omit synthetic secrets.

**Starting state.** Use a fixed test fixture with ordinary requests, malformed inputs,
missing permissions and a fake secret marker. Define the expected allow or reject decision
for every row before running the checks.

**Deliverables.** A control matrix, test results for the same fixture before and after a
defensive change, and a privacy note describing what data each component receives.

**Acceptance criteria.** Ordinary requests still work. Malformed input and unauthorized
actions are rejected. The fake secret marker appears in neither responses nor recorded logs.
Document any unresolved outcome and reproduce the run using the checked-in fixture.

**Transfer.** Apply the permission and logging checks to a second read-only tool."""


def headings(markdown: str):
    """Split level-two headers, ignoring headings that are code samples."""
    header = ''
    lines = []
    fence = ''
    for line in markdown.splitlines():
        if match := FENCE.fullmatch(line):
            marker, tail = match.groups()
            if not fence:
                fence = marker
            elif marker.startswith(fence) and not tail.strip():
                fence = ''
        if not fence and line.startswith('## '):
            yield header, '\n'.join(lines).strip()
            header, lines = line[3:].strip(), []
        else:
            lines.append(line)
    yield header, '\n'.join(lines).strip()


def briefs(slug: str, markdown: str) -> list[dict]:
    shared = []
    projects = []
    seen = set()
    for title, body in headings(clean_text(markdown)):
        if not PROJECT.match(title):
            shared.append(f'## {title}\n\n{body}' if title else body)
            continue
        if slug == 'ai_engineer' and title == 'Unit 13: Safety, security and ethics':
            body = AI_SECURITY_BRIEF
        pid = 'roadmap-' + re.sub(r'[^a-z0-9]+', '-', title.casefold()).strip('-')[:54].rstrip('-')
        if pid in seen or not body:
            raise ValueError(f'{slug}: duplicate or empty project {title!r}')
        seen.add(pid)
        spec = '\n\n'.join([f'# {title}', body, *filter(None, shared)]) + '\n'
        if len(spec.encode('utf-8')) > 64 * 1024:
            raise ValueError(f'{slug}: oversized project {title!r}')
        projects.append({'id': pid, 'title': title[:120], 'spec': spec})
    if not 1 <= len(projects) <= 64:
        raise ValueError(f'{slug}: unsupported project count {len(projects)}')
    return projects


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'staged', 'destination'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.destination.exists():
        parser.error('destination must be a new directory')
    manifest = load(args.source / 'manifest.json')
    if manifest.get('format') != FORMAT:
        parser.error('unsupported research return format')
    canonical = load(AUTHORING / 'merges.json')
    documents = {}
    for course in manifest['courses']:
        slug = course['source_slug']
        course_id = canonical.get(slug, {}).get('course_id', course['id'])
        text = (args.staged / 'authoring' / slug / 'PROJECTS.md').read_text(encoding='utf-8')
        projects = briefs(slug, text)
        documents[course_id] = {'version': 1, 'course_id': course_id, 'projects': projects}
    for course_id, document in documents.items():
        write(args.destination / f'{course_id}.json', document)
    print(f'Compiled {sum(len(doc["projects"]) for doc in documents.values())} project briefs for {len(documents)} courses')


if __name__ == '__main__':
    main()
