#!/usr/bin/env python3
"""Merge staged roadmaps into existing courses while retaining learner-facing IDs."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import shutil
import sys

from stage_roadmap_return import APP, AUTHORING, add_authored_checks, discover, load, write
from tools.claim_evidence import audit, content_hash

sys.path.insert(0, str(APP))
from register_course import topics as catalog_topics

COLLECTIONS = ('definitions', 'key_points', 'comparisons', 'worked_examples',
               'practice_problems', 'recall_questions', 'misconceptions', 'traps',
               'source_refs', 'execution_labs', 'projects', 'visuals')


def extend_unique(record: dict, key: str, additions: list) -> None:
    if additions:
        previous = record.setdefault(key, [])
        previous.extend(value for value in additions if value not in previous)


def source_namespace(value, namespace: str) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key == 'file' and isinstance(child, str) and child.startswith('sources/'):
                value[key] = namespace + child.removeprefix('sources/')
            else:
                source_namespace(child, namespace)
    elif isinstance(value, list):
        for child in value:
            source_namespace(child, namespace)


def merge_lesson(target: dict, incoming: dict, track: str) -> None:
    # The canonical lesson owns the outcome and completion. Imported examples,
    # exercises and platform steps deepen that outcome at the same address.
    for key in COLLECTIONS:
        value = incoming.get(key)
        if isinstance(value, list):
            extend_unique(target, key, value)
    extension = {key: incoming[key] for key in ('title', 'explanation', 'procedure', 'explanation_provenance')
                 if incoming.get(key)}
    extension['track'] = track
    extend_unique(target, 'guided_extensions', [extension])


def foundation_merge(base: dict, incoming: dict, plan: dict) -> dict:
    topics = base['topics']
    by_id = {topic['id']: topic for topic in topics}
    resolution = {}
    added = []
    prefix = plan['foundation_prefix']
    counter = max(int(topic['id'].removeprefix(prefix)) for topic in topics)
    layers = {'L0': 'true_zero', 'L1': 'foundations', 'L2': 'prerequisite_bridge'}
    for topic in incoming['topics']:
        old_id = topic['id']
        target_id = plan['foundation_topics'].get(old_id)
        if target_id:
            target = by_id[target_id]
            for key in ('worked_examples', 'watch_out', 'exercises'):
                extend_unique(target, key, topic.get(key, []))
        else:
            counter += 1
            target_id = f'{prefix}{counter}'
            prereqs = list(dict.fromkeys(resolution[ref] for ref in topic['prereq_ids']))
            layer = max([topic['layer'], *(by_id[ref]['layer'] for ref in prereqs)])
            topic.update(id=target_id, prereq_ids=prereqs, layer=layer, stage=layers[layer])
            if topic.get('visuals'):
                topic['visual_spec'] = topic.pop('visuals')[0]
            by_id[target_id] = topic
            added.append(topic)
        resolution[old_id] = target_id
    topics.extend(added)
    topics.sort(key=lambda topic: topic['layer'])
    return resolution


def merge_sections(base: dict, incoming: dict, plan: dict) -> tuple[dict, list]:
    sections = {section['number']: section for _, section in discover.sections(base)}
    resolve = {}
    appended = []
    for unit in incoming['units']:
        original = unit['sections']
        new_sections = []
        next_unit = len(base['units']) + 1
        for section in original:
            source = section['number']
            target = plan['sections'].get(source)
            if target is not None:
                merge_lesson(sections[target], section, plan['track'])
            else:
                target = f'{next_unit}.{len(new_sections) + 1}'
                section['roadmap_lesson_number'] = source
                section['number'] = target
                if base.get('content_profile') == 'unified-visual-v1' and not section.get('voice_activity'):
                    recall = section['recall_questions'][0]['question']
                    practice = section['practice_problems'][0]['problem']
                    section['voice_activity'] = (f'Answer aloud before reading the model answer: {recall}\n\n'
                                                 f'Then explain your reasoning while you try: {practice}')
                new_sections.append(section)
            resolve[source] = target
        if new_sections:
            unit.update(number=str(next_unit), sections=new_sections, track=plan['track'])
            base['units'].append(unit)
            appended.append(unit)
        else:
            # Keep review material when all teaching already has canonical homes.
            owner = sections[resolve[original[0]['number']]]
            extend_unique(owner, 'practice_problems', [
                {**q, 'problem': q['question']} for q in unit['unit_self_test']
            ])
    return resolve, appended


def merge_cards(base: dict, incoming: dict, base_cards: dict, incoming_cards: dict, sections: dict, aliases: dict) -> None:
    target_keys = {item['key'] for item in discover.items(base)}
    for card in incoming_cards['cards']:
        number = card['section']
        if number in aliases:
            continue
        covers = [key for key in card['covers'] if key in target_keys]
        if covers:
            extend_unique(base_cards, 'cards', [{**card, 'section': sections.get(number, number), 'covers': covers}])
    titles = {section['title']: section['number'] for _, section in discover.sections(incoming)}
    target_titles = {section['number']: section['title'] for _, section in discover.sections(base)}
    for check in incoming_cards['checks']:
        old_number = titles.get(check['section'], check['section'])
        target = sections.get(old_number)
        if target:
            extend_unique(base_cards, 'checks', [{**check, 'section': target_titles[target]}])


def replace_outline(path: Path, units: list) -> None:
    project = path.read_text(encoding='utf-8')
    lines = ['## Required structure', '']
    for unit in units:
        lines.append(f'{unit["number"]}. {unit["title"]}')
        lines.extend(f'   - {section["number"]} {section["title"]}' for section in unit['sections'])
    project, count = re.subn(r'(?ms)^## Required structure\s*\n.*?(?=^## |\Z)',
                             lambda _: '\n'.join(lines) + '\n\n', project)
    if count != 1:
        raise ValueError(f'Could not update the course outline in {path.name}')
    path.write_text(project, encoding='utf-8')


def merge_course(slug: str, plan: dict, staged: Path, baseline: Path, output: Path) -> dict:
    local = baseline / 'input' / plan['source_slug']
    source = staged / 'input' / slug
    destination = output / 'input' / plan['source_slug']
    # Private Syntea supplements are managed independently of these authored
    # guides. Keep them out of the scratch source corpus for the merge.
    shutil.copytree(local, destination, ignore=shutil.ignore_patterns('.DS_Store', 'syntea'))
    main = load(destination / 'study_package.json')
    incoming = load(source / 'study_package.json')
    if any(row['title'] == plan['track'] for row in main.get('roadmap_tracks', [])):
        raise ValueError(f'{slug}: use the unchanged course baseline for restaging')
    main_cards = load(destination / 'method_cards.json')
    incoming_cards = load(source / 'method_cards.json')
    # Resolve incoming section numbers before renumbering units in place.
    card_source = {'units': [{'sections': [{'number': s['number'], 'title': s['title']} for s in u['sections']]}
                             for u in incoming['units']]}
    namespace = f'sources/roadmaps/{slug}/'
    shutil.copytree(source / 'sources', destination / namespace)
    source_namespace(incoming, namespace)
    extend_unique(main['meta'], 'generated_from', [namespace + value.removeprefix('sources/')
                                                  for value in incoming['meta']['generated_from']])
    extend_unique(main['meta'], 'unresolved_sources', incoming['meta'].get('unresolved_sources', []))
    section_map, units = merge_sections(main, incoming, plan)
    merge_cards(main, card_source, main_cards, incoming_cards, section_map, plan['sections'])
    add_authored_checks(main, main_cards, plan['source_slug'])
    extend_unique(main, 'glossary', [entry for entry in incoming['glossary']
                                     if entry['term'].casefold() not in {v['term'].casefold() for v in main['glossary']}])
    extend_unique(main, 'roadmap_tracks', [{'title': plan['track'], 'units': [unit['number'] for unit in units],
                                           'assessment': incoming['assessment']}])
    foundation = load(baseline.parent / 'setup' / plan['foundation_file'])
    foundation_map = foundation_merge(foundation, incoming['unit0'], plan)
    replace_outline(destination / 'COURSE_PROJECT.md', main['units'])
    if main.get('grounding'):
        # Retain the support records for unchanged teaching atoms. New
        # material has source notes and remains outside claim-level review.
        main['grounding']['content_sha256'] = content_hash(main)
        errors = audit(main, root=destination)['errors']
        if errors:
            raise ValueError(f'{slug}: existing evidence changed: ' + '; '.join(errors))
    write(destination / 'study_package.json', main)
    write(destination / 'method_cards.json', main_cards)
    write(output / 'setup' / plan['foundation_file'], foundation)
    shutil.copytree(staged / 'authoring' / slug, output / 'authoring' / plan['course_id'])
    return {'course_id': plan['course_id'], 'source_slug': plan['source_slug'],
            'section_numbers': section_map, 'foundation_ids': foundation_map,
            'new_units': [u['number'] for u in units], 'reused_sections': len(plan['sections']),
            'reused_foundations': len(plan['foundation_topics'])}


def build_catalog(baseline: Path, merged: Path, maps: dict) -> None:
    original = baseline / 'knowledge/learning-hub/catalog.json'
    catalog = load(original)
    by_id = {entry['id']: entry for entry in catalog['courses']}
    for row in maps.values():
        entry = by_id[row['course_id']]
        package = load(merged / 'input' / row['source_slug'] / 'study_package.json')
        registered = {topic['id'] for topic in entry['topics']}
        extend_unique(entry, 'topics', [topic for topic in catalog_topics(package) if topic['id'] not in registered])
    write(merged / 'catalog.json', catalog)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('staged', type=Path, help='normalized research courses')
    parser.add_argument('baseline', type=Path, help='existing Learning Protocol source root')
    parser.add_argument('output', type=Path, help='new scratch directory for the merged inputs')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output must be a new directory')
    plans = load(AUTHORING / 'merges.json')
    result = {slug: merge_course(slug, plan, args.staged, args.baseline, args.output) for slug, plan in plans.items()}
    write(args.output / 'merge-map.json', result)
    build_catalog(args.baseline, args.output, result)
    for row in result.values():
        print(f'{row["course_id"]}: {len(row["section_numbers"])} incoming lessons, '
              f'{row["reused_sections"]} merged into existing lessons, {len(row["new_units"])} new units')


if __name__ == '__main__':
    main()
