#!/usr/bin/env python3
"""Bind returned roadmap and career references to canonical Study addresses."""

from __future__ import annotations

import argparse
from functools import cached_property, lru_cache
from pathlib import Path
import re
from urllib.parse import urlsplit

from stage_roadmap_return import AUTHORING, load, write
from tools.guide_html.learner_view import foundation_section_ids

PRIVATE_POSTING = re.compile(r'https?://atoz\.amazon\.work(?:/[^\s<>\])\"]*)?', re.IGNORECASE)
FOUNDATIONS = 'unit-0-foundations'


def clean_text(value):
    if isinstance(value, dict):
        return {key: clean_text(child) for key, child in value.items()}
    if isinstance(value, list):
        return [clean_text(child) for child in value]
    if isinstance(value, str):
        return PRIVATE_POSTING.sub('[internal posting snapshot]', value)
    return value


def address(course_id: str, unit: str, section: str, title: str) -> dict:
    return {'course_id': course_id, 'unit_id': unit, 'section_id': section, 'title': title}


def package_sections(course: str, package: dict) -> dict:
    """Use the authored syllabus order and the guide renderer's stable section numbers."""
    out = {}
    for i, unit in enumerate(package['units'], 1):
        for section in unit['sections']:
            number = section['number']
            if not re.fullmatch(r'\d+(?:\.\d+)+', number) or number in out:
                raise ValueError(f'{course}: invalid or duplicate Study section number {number}')
            out[number] = address(course, f'u{i}', 's-' + number.replace('.', '-'), section['title'])
    return out


def foundations(course: str, topics: list) -> dict:
    return {topic['id']: address(course, FOUNDATIONS, sid, topic['title'])
            for topic, sid in zip(topics, foundation_section_ids(topics), strict=True)}


class Compiler:
    def __init__(self, source: Path, staged: Path, merged: Path, app: Path):
        self.source = source
        self.staged = staged
        self.merged = merged
        self.app = app
        self.manifest = load(source / 'manifest.json')
        self.by_course = {row['id']: row['source_slug'] for row in self.manifest['courses']}
        self.merges = load(merged / 'merge-map.json')
        self.plans = load(AUTHORING / 'merges.json')
        self.catalog_anchors = load(AUTHORING / 'catalog-anchors.json')
        self.display_titles = load(AUTHORING / 'display-titles.json')
        self.sources = {v['id']: v for v in load(source / 'sources.json')}

    @cached_property
    def catalog(self):
        root = self.app / 'learning-protocol' / 'knowledge' / 'learning-hub'
        courses = load(root / 'catalog.json')['courses'] + load(root / 'curriculum-families.v1.json')['courses']
        return {course['id']: {t['id']: t for t in course['topics']} for course in courses}

    @cached_property
    def existing_foundations(self):
        return {doc['course_id']: doc['topics'] for path in (self.app / 'setup').glob('unit0-*.json')
                if 'course_id' in (doc := load(path))}

    @lru_cache(maxsize=None)
    def published(self, course):
        view = load(self.app / 'data/guides' / course / 'learner_view.json')
        return {s['id']: address(course, u['id'], s['id'], s['title']) for u in view['units'] for s in u['sections']}

    @lru_cache(maxsize=None)
    def course_targets(self, incoming):
        slug = self.by_course[incoming]
        if plan := self.plans.get(slug):
            canonical = plan['course_id']
            package = load(self.merged / 'input' / plan['source_slug'] / 'study_package.json')
            topics = load(self.merged / 'setup' / plan['foundation_file'])['topics']
            locations = package_sections(canonical, package)
            unit0 = foundations(canonical, topics)
            mapping = self.merges[slug]
            return ({old: locations[new] for old, new in mapping['section_numbers'].items()},
                    {old: unit0[new] for old, new in mapping['foundation_ids'].items()})
        package = load(self.staged / 'input' / slug / 'study_package.json')
        return package_sections(incoming, package), foundations(incoming, package['unit0']['topics'])

    def lesson(self, ref):
        course, kind, topic = ref['course_id'], ref['kind'], ref['topic_id']
        if kind == 'new':
            return self.course_targets(course)[0][topic.removeprefix('section-')]
        if kind == 'new-foundation':
            return self.course_targets(course)[1][topic]
        if kind == 'foundation':
            return foundations(course, self.existing_foundations[course])[topic]
        sections = self.published(course)
        if kind == 'guide':
            return sections[topic]
        if kind != 'catalog':
            raise ValueError(f'Unsupported lesson kind: {kind}')
        record = self.catalog[course][topic]
        if anchor := self.catalog_anchors.get(course, {}).get(topic):
            return sections[anchor]
        if topic.startswith('section-'):
            return sections['s-' + topic.removeprefix('section-').replace('.', '-')]
        matching = [section for section in sections.values() if section['title'].casefold() == record['title'].casefold()]
        if len(matching) != 1:
            raise ValueError(f'{course}/{topic}: expected one Study match for {record["title"]!r}')
        return matching[0]

    def lessons(self, row):
        found = {}
        for ref in row['lessons']:
            lesson = self.lesson(ref)
            found[(lesson['course_id'], lesson['section_id'])] = lesson
        return list(found.values())

    def evidence(self, ids):
        public, restricted = [], 0
        for key in dict.fromkeys(ids):
            source = self.sources[key]
            if urlsplit(source['url']).hostname == 'atoz.amazon.work':
                restricted += 1
            else:
                public.append({name: source[name] for name in ('id', 'title', 'url', 'status', 'accessed_on')})
        return {'public': public, 'internal_snapshot_count': restricted}

    def roadmap(self, slug):
        record = load(self.source / 'roadmaps' / f'{slug}.json')
        coverage = {row['node_id']: row for row in record['coverage']}
        record['title'] = self.display_titles.get('roadmaps', {}).get(slug, slug.replace('-', ' ').title())
        record['nodes'] = [{**node, 'status': coverage[node['id']]['status'],
                            'reason': coverage[node['id']]['reason'], 'lessons': self.lessons(coverage[node['id']]),
                            'evidence': self.evidence(coverage[node['id']]['source_ids'])} for node in record['nodes']]
        record['evidence'] = self.evidence(record.pop('source_ids'))
        record.pop('coverage')
        return clean_text(record)

    def career(self, slug):
        record = load(self.source / 'careers' / f'{slug}.json')
        for row in [record, *record['requirements']]:
            row['sources'] = self.evidence(row.pop('source_ids'))
        for stage in record['stages']:
            for group in stage['groups']:
                for step in group['steps']:
                    step['lessons'] = self.lessons(step)
        return clean_text(record)

    def compile(self, destination: Path):
        roadmaps = {slug: self.roadmap(slug) for slug in self.manifest['roadmaps']}
        careers = {slug: self.career(slug) for slug in self.manifest['roles']}
        summary = {'version': 1, 'roadmaps': [], 'careers': []}
        for slug, record in roadmaps.items():
            summary['roadmaps'].append({
                'id': slug,
                'title': record['title'],
                'url': record['url'],
                'nodes': len(record['nodes']),
            })
            write(destination / 'roadmaps' / f'{slug}.json', record)
        for slug, record in careers.items():
            summary['careers'].append({'id': slug, 'title': record['title'], 'stages': len(record['stages'])})
            write(destination / 'careers' / f'{slug}.json', record)
        write(destination / 'index.json', summary)
        print(f'Compiled {len(roadmaps)} roadmap paths and {len(careers)} career paths')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ('source', 'staged', 'merged', 'app', 'destination'):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    if args.destination.exists():
        parser.error('destination must be a new directory')
    Compiler(args.source, args.staged, args.merged, args.app).compile(args.destination)


if __name__ == '__main__':
    main()
