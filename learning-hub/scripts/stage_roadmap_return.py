#!/usr/bin/env python3
"""Stage authored roadmap courses for validation in an isolated Learning Protocol root."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / 'learning-protocol'))

from tools.method_cards import discover, overlay
from tools.method_cards.core import tie_problems

FORMAT = 'learning-hub-research-return/1'
SLUG = re.compile(r'[a-z][a-z0-9_]{0,63}')
LEVELS = {'core': 'HIGH', 'optional': 'LOW', 'alternative': 'MEDIUM'}
AUTHORING = Path(__file__).with_name('roadmap-return')


def load(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def normalize_visual(visual: dict) -> None:
    # The return uses labelled conceptual rows for two native diagram kinds.
    # Numeric matrices and already native timelines keep their original specs.
    if visual.get('kind') == 'matrix' and 'panels' not in visual and visual.get('nodes'):
        visual['kind'] = 'contrast'
    elif visual.get('kind') == 'timeline' and 'events' not in visual and visual.get('nodes'):
        visual['events'] = visual.pop('nodes')


def normalize_package(package: dict) -> None:
    # These imported technical curricula mix explanations, tool choices and
    # hands-on applications. The app's procedural type is for drill ladders.
    if package['meta']['course_type'] == 'procedural':
        package['meta']['course_type'] = 'hybrid'
    for unit in package['units']:
        for record, key in [(unit, 'exam_priority'), *((s, 'priority') for s in unit['sections'])]:
            value = record.get(key)
            if value in LEVELS:
                record['roadmap_priority'] = value
                record[key] = LEVELS[value]
            for visual in record.get('visuals', []):
                normalize_visual(visual)
    for topic in package['unit0']['topics']:
        # `visuals` is recognized by the Study guide and the diagram gate.
        spec = topic.pop('visual_spec', None)
        if spec is not None:
            visuals = topic.setdefault('visuals', [])
            spec.setdefault('id', f'foundation-{topic["id"]}')
            visuals.append(spec)
        for visual in topic.get('visuals', []):
            normalize_visual(visual)


def fence(code: str, language: str) -> str:
    return f'```{language}\n{code.rstrip()}\n```'


def repair_pilot_markup(package: dict, slug: str) -> None:
    sections = {section['number']: section for _, section in discover.sections(package)}
    if slug == 'python_developer_roadmap':
        replacements = {
            '2.11': [('`"10`n2.5`nq" | py amounts.py`', '``"10`n2.5`nq" | py amounts.py``')],
            '6.22': [('1*7 + 2*9 + 3*11', '`1*7 + 2*9 + 3*11`'), ('4*8 + 5*10 + 6*12', '`4*8 + 5*10 + 6*12`')],
            '9.5': [('indexes 2*k+1 and 2*k+2', 'indexes `2*k+1` and `2*k+2`')],
            '9.6': [('then 1*1, then 2*1, then 3*2', 'then `1*1`, then `2*1`, then `3*2`')],
            '10.7': [('`ERROR Object of class `NoneType` has no attribute `qty` [missing-attribute]`',
                      '``ERROR Object of class `NoneType` has no attribute `qty` [missing-attribute]``')],
        }
        for number, edits in replacements.items():
            for old, new in edits:
                sections[number]['explanation'] = sections[number]['explanation'].replace(old, new)
        step = sections['10.7']['worked_examples'][1]['steps'][3]
        mark = '`Object of class `NoneType` has no attribute `qty` [missing-attribute]`'
        step['work'] = step['work'].replace(mark, f'`{mark}`')
        example = sections['6.22']['worked_examples'][2]
        example['verification'] = example['verification'].replace('4*10+5*11+6*12', '`4*10+5*11+6*12`')
    if slug == 'postgresql_dba':
        for number, positions in {'3.12': [0], '8.7': [0], '10.5': [0, 4], '10.6': [4],
                                  '11.5': [1], '11.17': [2, 5]}.items():
            for position in positions:
                row = sections[number]['procedure'][position]
                row['write'] = fence(row['write'], 'powershell' if number == '3.12' else 'bash')
        mixed = sections['11.18']['procedure'][3]
        shell, text = mixed['write'].split('\n\nThen,', 1)
        mixed['write'] = fence(shell, 'bash') + '\n\nThen,' + text
        example = sections['10.10']['worked_examples'][1]
        title, shell = example['answer_example'].split('\n', 1)
        example['answer_example'] = title + '\n\n' + fence(shell, 'bash')
        example = sections['12.12']['worked_examples'][0]
        shell, remaining = example['answer_example'].removeprefix('level.sh:\n').split('\n\nfake.sh:\n', 1)
        fake, output = remaining.split('\n\nOutput:\n', 1)
        example['answer_example'] = f'level.sh:\n\n{fence(shell, "sh")}\n\nfake.sh:\n\n{fence(fake, "sh")}\n\nOutput:\n\n{fence(output, "text")}'


def authored_card(item: dict, section: dict) -> dict:
    worked = next((w for w in section['worked_examples'] if w.get('steps') and w.get('answer')), None)
    if item['kind'] != 'procedure' or worked is None:
        raise ValueError(f'No sourced method card for {item["key"]}')
    procedure = section['procedure']
    steps = ['\n'.join(dict.fromkeys(str(s[k]) for k in ('action', 'write') if s.get(k)))
             for s in procedure]
    lines = [str(step['work']) for step in worked['steps'] if step.get('work')]
    if not lines:
        raise ValueError(f'No worked steps for {item["key"]}')
    traps = [t if isinstance(t, str) else f'{t["mistake"]} → {t["avoid"]}'
             for t in section.get('traps', []) if isinstance(t, str) or (t.get('mistake') and t.get('avoid'))]
    if not traps:
        traps = [t if isinstance(t, str) else f'{t["misconception"]} → {t["correction"]}'
                 for t in section.get('misconceptions', [])
                 if isinstance(t, str) or (t.get('misconception') and t.get('correction'))]
    key = item['key']
    return {'id': f'procedure-{section["number"]}', 'section': section['number'],
            'title': section['title'], 'covers': [key], 'when': [section['summary']],
            'steps': steps, 'checks': [worked['answer']], 'pitfalls': traps or [worked['verification']],
            'example': {'task': worked['question'], 'lines': lines, 'answer': worked['answer']}, 'sheet': steps}


def normalize_cards(cards: dict, package: dict) -> dict:
    methods = discover.items(package)
    keys = {item['key'] for item in methods}
    sections = {section['number']: section for _, section in discover.sections(package)}
    checks = cards['checks']
    for check in checks:
        section = sections.get(check['section'])
        if section:
            examples = section.get('worked_examples', [])
            exact = [w for w in examples if w.get('title') == check['example']]
            supported = exact or [w for w in examples if not tie_problems(check, discover.example_text(w))]
            if len(supported) == 1:
                check['section'] = section['title']
                check['example'] = supported[0]['title']
        # The supplied receipts describe runs on the research PC. A native
        # quality run must obtain its own evidence from the reviewed inputs.
        for key in ('status', 'output', 'code_sha256', 'result'):
            check.pop(key, None)
    retained, stale = [], []
    for card in cards['cards']:
        covers = [key for key in card['covers'] if key in keys]
        if covers:
            retained.append({**card, 'covers': covers})
        else:
            stale.append(card['id'])
    covered = {key for card in retained for key in card['covers']}
    added = [authored_card(item, sections[item['number']]) for item in methods if item['key'] not in covered]
    cards.update(label=overlay.LABEL, cards=retained + added, run_labs=False)
    errors = overlay.validate(cards)
    if errors:
        raise ValueError('; '.join(errors))
    return {'reattached_procedures': len(added), 'superseded_card_ids': stale}


def bind_imported_checks(package: dict, cards: dict, slug: str) -> set[str]:
    path = AUTHORING / 'method-bindings' / f'{slug}.json'
    if not path.is_file():
        return set()
    bindings = load(path)
    remaining = set(bindings)
    emitted = set()
    bound_checks = []
    for check in cards['checks']:
        check_id = check['id']
        if check_id not in bindings:
            bound_checks.append(check)
            continue
        remaining.remove(check_id)
        claims = {claim['var']: claim for claim in check['claims']}
        for i, binding in enumerate(bindings[check_id], 1):
            comparison = {key: value for key, value in check.items()
                          if key not in ('status', 'output', 'code_sha256', 'result')}
            comparison.update(id=f'{check_id}-worked-{i}', section=binding['section'],
                              example=binding['example'],
                              claims=[claims[name] for name in binding['variables']])
            worked = discover.find_example(package, binding['section'], binding['example'])
            if worked is None or tie_problems(comparison, discover.example_text(worked)):
                raise ValueError(f'{slug}: {comparison["id"]} no longer matches its example')
            emitted.add(comparison['id'])
            bound_checks.append(comparison)
    if remaining:
        raise ValueError(f'{slug}: missing original checks {sorted(remaining)}')
    cards['checks'] = bound_checks
    return emitted


def add_authored_checks(package: dict, cards: dict, slug: str) -> None:
    path = AUTHORING / 'method-checks' / f'{slug}.json'
    additions = load(path) if path.is_file() else []
    repair_path = AUTHORING / 'method-check-repairs' / f'{slug}.json'
    repairs = load(repair_path) if repair_path.is_file() else {}
    existing = {check['id']: check for check in cards['checks']}
    revised = []
    for check_id, change in repairs.items():
        check = existing[check_id]
        if any(check[key] != value for key, value in change.items()):
            check.update(change)
            for key in ('status', 'output', 'code_sha256', 'result'):
                check.pop(key, None)
        revised.append(check)
    for check in additions + revised:
        example = discover.find_example(package, check['section'], check['example'])
        if example is None or tie_problems(check, discover.example_text(example)):
            raise ValueError(f'{slug}: authored check no longer matches its example: {check["id"]}')
    cards['checks'].extend(check for check in additions if check['id'] not in existing)
    if errors := overlay.validate(cards):
        raise ValueError(f'{slug}: invalid method cards: {errors}')


def apply_render_repairs(package: dict, slug: str, repairs: dict) -> None:
    for pointer, change in repairs.items():
        target = package
        *parents, field = pointer.strip('/').split('/')
        for key in parents:
            target = target[int(key)] if isinstance(target, list) else target[key]
        key = int(field) if isinstance(target, list) else field
        original = target[key]
        if hashlib.sha256(original.encode('utf-8')).hexdigest() != change['sha256']:
            raise ValueError(f'{slug}: upstream text changed at {pointer}')
        target[key] = change['text']


def stage_course(source: Path, course: dict, destination: Path, answer_examples: dict, render_repairs: dict) -> dict:
    slug = course['source_slug']
    if not SLUG.fullmatch(slug):
        raise ValueError(f'Invalid source slug: {slug!r}')
    original = source / 'courses' / slug
    if any(p.is_symlink() for p in (original, *original.rglob('*'))):
        raise ValueError(f'Symbolic link in source course: {slug}')
    package = load(original / 'study_package.json')
    cards = load(original / 'method_cards.json')
    old_type = package['meta']['course_type']
    normalize_package(package)
    repair_pilot_markup(package, slug)
    for pointer, example in answer_examples.items():
        target = package
        for key in pointer.strip('/').split('/'):
            target = target[int(key)] if isinstance(target, list) else target[key]
        target['answer_example'] = example
    apply_render_repairs(package, slug, render_repairs)
    result = normalize_cards(cards, package)
    bound = bind_imported_checks(package, cards, slug)
    add_authored_checks(package, cards, slug)
    if errors := overlay.validate(cards):
        raise ValueError(f'{slug}: invalid bound method cards: {errors}')
    new_type = package['meta']['course_type']
    project = (original / 'COURSE_PROJECT.md').read_text(encoding='utf-8')
    project, replaced = re.subn(rf'(?m)^- Course Type: {old_type}[ \t]*$', f'- Course Type: {new_type}', project)
    if replaced != 1:
        raise ValueError(f'{slug}: cannot identify the course type in the project outline')
    course_dir = destination / 'input' / slug
    course_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(original / 'sources', course_dir / 'sources', dirs_exist_ok=True)
    write(course_dir / 'study_package.json', package)
    write(course_dir / 'method_cards.json', cards)
    (course_dir / 'COURSE_PROJECT.md').write_text(project, encoding='utf-8')
    authoring = destination / 'authoring' / slug
    authoring.mkdir(parents=True, exist_ok=True)
    for name in ('TUTOR.md', 'PROJECTS.md'):
        shutil.copyfile(original / name, authoring / name)
    return {'from_course_type': old_type, 'course_type': new_type,
            'answer_examples_replaced': len(answer_examples), 'rendering_edits': len(render_repairs),
            'worked_checks_bound': len(bound), **result}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='extracted research return folder')
    parser.add_argument('destination', type=Path, help='new scratch Learning Protocol root')
    args = parser.parse_args()
    source, destination = args.source.resolve(), args.destination.resolve()
    if destination == source or source in destination.parents or destination in source.parents:
        parser.error('source and destination must be separate directories')
    if destination.exists():
        parser.error('destination must be a new directory')
    manifest = load(source / 'manifest.json')
    if manifest.get('format') != FORMAT:
        parser.error('unsupported research return format')
    answers = load(AUTHORING / 'answer-examples.json')
    repairs = load(AUTHORING / 'render-repairs.json')
    result = {}
    for row in manifest['courses']:
        slug = row['source_slug']
        result[row['id']] = stage_course(source, row, destination, answers.get(slug, {}), repairs.get(slug, {}))
    write(destination / 'staging.json', result)
    print(f'Staged {len(result)} course contracts in {destination}')


if __name__ == '__main__':
    main()
