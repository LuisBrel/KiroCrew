"""Read authored study paths and project the learner's canonical section progress."""

from __future__ import annotations

import json
from pathlib import Path
import re

from course_catalog import COURSES
import study_done
import study_timer

KINDS = {'roadmaps', 'careers'}
_PATH_ID = re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
_MAX_DOCUMENT_BYTES = 16 * 1024 * 1024


def _read(path: Path) -> dict:
    with path.open('rb') as stream:
        raw = stream.read(_MAX_DOCUMENT_BYTES + 1)
    if len(raw) > _MAX_DOCUMENT_BYTES:
        raise ValueError('Learning path document is too large')
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError('Invalid learning path document')
    return value


def index() -> dict:
    directory = study_timer._app_data() / 'learning-paths'
    try:
        snapshot = _read(directory / 'index.json')
    except FileNotFoundError:
        return {'version': 1, 'roadmaps': [], 'careers': []}
    if snapshot.get('version') != 1 or any(not isinstance(snapshot.get(kind), list) for kind in KINDS):
        raise ValueError('Unsupported learning path index')
    return snapshot


def _rows(kind: str, document: dict):
    if kind == 'roadmaps':
        yield from document['nodes']
    else:
        for stage in document['stages']:
            for group in stage['groups']:
                yield from group['steps']


def detail(kind: str, slug: str) -> dict:
    if kind not in KINDS or len(slug) > 64 or not _PATH_ID.fullmatch(slug):
        raise KeyError('Unknown learning path')
    directory = study_timer._app_data() / 'learning-paths'
    if slug not in {entry['id'] for entry in index()[kind]}:
        raise KeyError('Unknown learning path')
    document = _read(directory / kind / f'{slug}.json')
    if document.get('id') != slug:
        raise ValueError('Learning path identifier does not match the index')
    rows = list(_rows(kind, document))
    courses = {lesson['course_id'] for row in rows for lesson in row['lessons']} & set(COURSES)
    completed = study_done.read_courses(courses)
    for row in rows:
        for lesson in row['lessons']:
            course = lesson['course_id']
            lesson['available'] = course in courses
            lesson['completed'] = lesson['section_id'] in completed.get(course, ())
    return document
