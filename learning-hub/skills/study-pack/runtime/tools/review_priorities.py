"""Deterministic review triage, not a truth score or an automatic web query."""
from __future__ import annotations
import re
from tools.claim_evidence import field_inventory, stable_hash, audit


def priority_targets(package: dict, *, limit: int = 100, report: dict | None = None) -> dict:
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError('Review limit must be an integer from 1 to 1000')
    report = report or audit(package)
    unresolved = set(report.get('unresolved_claims',[]))
    reviews = {r['pointer']: r for r in package.get('grounding', {}).get('field_reviews', [])}
    entries = []
    for pointer, text in field_inventory(package).items():
        current = reviews.get(pointer)
        if report['valid'] and current and current.get('text_sha256') == stable_hash(text) and not (set(current.get('claim_ids',[])) & unresolved):
            continue
        score, reasons = 10, []
        if '/formulas/' in pointer or pointer.endswith('/expression'):
            score = max(score, 100); reasons.append('Formula, symbols or stated assumptions')
        if '/paradigms/' in pointer or '/grammar/' in pointer:
            score = max(score, 95); reasons.append('Grammar rule or paradigm cell')
        if pointer.endswith(('/answer', '/expected_stdout')) or '/worked_examples/' in pointer:
            score = max(score, 90); reasons.append('An answer or worked step can teach an error directly')
        if '/assessment/' in pointer or re.search(r'\b(official|Goethe|CEFR|exam weight|marks|pass mark)\b', text, re.I):
            score = max(score, 85); reasons.append('Separate official requirements from authored practice')
        if re.search(r'\b(always|never|every|only|latest|current|guarantee)\b|\d+(?:\.\d+)?\s*%', text, re.I):
            score = max(score, 80); reasons.append('Check the scope of an absolute, current or numerical assertion')
        if '/code' in pointer or '/verification' in pointer:
            score = max(score, 80); reasons.append('Match verification to this exact executable example')
        if not reasons: reasons.append('Remaining teaching text, not yet completely reviewed')
        entries.append({'pointer': pointer, 'field_sha256': stable_hash(text), 'characters': len(text),
                        'priority': score, 'reasons': reasons})
    entries.sort(key=lambda item: (-item['priority'], item['pointer']))
    return {'version': 'review-priorities-v1', 'pending_fields': len(entries),
            'returned': min(limit, len(entries)), 'targets': entries[:limit],
            'network_performed': False, 'content_transmitted': False,
            'meaning': 'Heuristic review order, not factual correctness or exhaustive claim detection.'}
