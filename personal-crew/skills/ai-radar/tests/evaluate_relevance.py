#!/usr/bin/env python3
"""Optional local-model smoke check; uses only the local model service; no browser or model tools."""
from pathlib import Path
import json
import sys

APP = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(APP / 'skills/personal-crew/scripts'))
from laya_vision import assess


def main():
    cases = json.loads((Path(__file__).parent / 'fixtures/relevance_smoke.json').read_text())
    relevance_matches = category_matches = category_cases = failures = 0
    for case in cases:
        try:
            result = assess(case['text'])
            relevance_ok = result['relevance'] == case['expected_relevance']
            relevance_matches += relevance_ok
            if case['expected_category'] is not None:
                category_cases += 1
                category_matches += result['category'] == case['expected_category']
            print(json.dumps({'case': case['id'], 'relevance': result['relevance'],
                              'category': result['category'], 'relevance_match': relevance_ok}), flush=True)
        except Exception as error:
            failures += 1
            print(json.dumps({'case': case['id'], 'error_type': type(error).__name__}), flush=True)
    print(json.dumps({'cases': len(cases), 'relevance_matches': relevance_matches,
                      'category_matches': category_matches, 'category_cases': category_cases,
                      'failures': failures}), flush=True)
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
