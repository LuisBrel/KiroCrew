"""Read-only layout/repetition audit of every available authored course contract.

This audits the current input contracts; it does not run historical course
assemblers, rewrite lessons, render DOCX, certify evidence, or change learner
records. Full schema, evidence, render and release gates remain separate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.annotated_teaching import VERSION, reading_metrics
from tools.reading_layout import guidance_values, repetition_report


SCOPE = ('Source-preserving reading layout and repetition candidates only; '
         'not a full schema, factual, rendered-page, accessibility or release approval.')


def audit_package(package: dict) -> dict:
    """Validate every rendered prose surface without changing its source data."""
    errors: list[str] = []
    fields: list[dict] = []
    if not isinstance(package, dict):
        raise ValueError('Course contract must be a JSON object')
    meta = package.get('meta', {})
    if not isinstance(meta, dict):
        raise ValueError('meta must be an object')
    units = package.get('units')
    if not isinstance(units, list) or not units:
        raise ValueError('No authored units to audit')
    section_ids: set[str] = set()
    unit_ids: set[str] = set()

    def prose(item, locator, parent=None):
        if not isinstance(item, dict):
            errors.append(locator + ': expected an object')
            return
        for field in ('summary', 'explanation', 'deep_dive'):
            if field not in item or item[field] in (None, ''):
                continue
            if not isinstance(item[field], str):
                errors.append(locator + '/' + field + ': expected text')
                continue
            try:
                metrics = reading_metrics(item, field, parent=parent,
                                          course_type=meta.get('course_type'))
            except (ValueError, TypeError, AttributeError) as exc:
                errors.append(locator + '/' + field + ': ' + str(exc))
                continue
            fields.append({'locator': locator, **metrics})
        for field in ('method_selection', 'considerations'):
            try:
                guidance_values(item.get(field))
            except ValueError as exc:
                errors.append(locator + '/' + field + ': ' + str(exc))

    for ui, unit in enumerate(units):
        ul = f'units/{ui}'
        if not isinstance(unit, dict):
            errors.append(ul + ': expected an object')
            continue
        number = str(unit.get('number', '')).strip()
        if not number or number in unit_ids:
            errors.append(ul + ': missing or duplicate unit number')
        unit_ids.add(number)
        sections = unit.get('sections')
        if not isinstance(sections, list) or not sections:
            errors.append(ul + ': no authored sections to audit')
            continue
        for si, section in enumerate(sections):
            sl = f'{ul}/sections/{si}'
            if not isinstance(section, dict):
                errors.append(sl + ': expected an object')
                continue
            number = str(section.get('number', '')).strip()
            if not number or number in section_ids:
                errors.append(sl + ': missing or duplicate section number')
            section_ids.add(number)
            prose(section, sl)
            for kind in ('execution_labs', 'learning_studios', 'implementation_labs'):
                children = section.get(kind, [])
                if not isinstance(children, list):
                    errors.append(sl + '/' + kind + ': expected a list')
                    continue
                for ci, child in enumerate(children):
                    prose(child, f'{sl}/{kind}/{ci}', parent=section)

    references = package.get('reference_sections', [])
    if not isinstance(references, list):
        errors.append('reference_sections: expected a list')
    else:
        for ri, reference in enumerate(references):
            if not isinstance(reference, dict) or not isinstance(reference.get('lessons', []), list):
                errors.append(f'reference_sections/{ri}: expected an object with a lessons list')
                continue
            for li, lesson in enumerate(reference.get('lessons', [])):
                prose(lesson, f'reference_sections/{ri}/lessons/{li}')
    if not fields:
        errors.append('No nonempty authored reading fields were audited')
    repetition = None
    if not errors:
        repetition = repetition_report(package)
    return {'version': VERSION, 'scope': SCOPE, 'valid': not errors,
            'errors': errors, 'fields': fields, 'repetition': repetition,
            'counts': {'units': len(units), 'sections': len(section_ids),
                       'reading_fields': len(fields),
                       'paragraphs': sum(x['paragraphs'] for x in fields),
                       'annotations': sum(x['annotations'] for x in fields)},
            'source_modified': False, 'learner_state_changed': False,
            'rendered_pages_checked': 0}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contracts', nargs='*', type=Path,
                        help='Default: every input/*/study_package.json in this checkout')
    parser.add_argument('--report', type=Path,
                        help='Optional new report file; existing files are never overwritten')
    args = parser.parse_args(argv)
    contracts = args.contracts or sorted((ROOT / 'input').glob('*/study_package.json'))
    if not contracts:
        parser.error('No authored course contracts found; no courses were audited')
    results = []
    for path in contracts:
        row = {'course': path.parent.name, 'file': path.name}
        try:
            raw = path.read_bytes()
            row['contract_sha256'] = hashlib.sha256(raw).hexdigest()
            row.update(audit_package(json.loads(raw)))
        except (OSError, UnicodeError, ValueError, TypeError, AttributeError) as exc:
            row.update(valid=False, errors=[str(exc)])
        results.append(row)
    report = {'scope': SCOPE, 'courses': results, 'courses_audited': len(results),
              'valid': all(row['valid'] for row in results),
              'source_modified': False, 'learner_state_changed': False,
              'rendered_pages_checked': 0}
    serialized = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if args.report:
        try:
            # Exclusive creation prevents clobbering a source, prior report,
            # or a learner file even if the caller selects an existing path.
            args.report.parent.mkdir(parents=True, exist_ok=True)
            with args.report.open('x', encoding='utf-8') as stream:
                stream.write(serialized)
        except OSError as exc:
            parser.error('Report was not written: ' + str(exc))
    print(serialized, end='')
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
