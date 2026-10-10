#!/usr/bin/env python3
"""Deterministically render library/docs/sources/source-index.yaml.

The skill cards in library/agent-system/skills/ each cite
``docs/sources/source-index.yaml`` for official-source provenance and
verification dates. That file is generated from the canonical inventory
(``library/agent-system/registries/source-catalog.json``), never hand-maintained, so
this script is the only writer.

Deterministic: sources are sorted by id and the output carries no timestamp of
its own; re-running on an unchanged catalogue produces byte-identical output.

Exit codes
  0  index written (or --check and already current)
  1  --check and the committed index differs from the generated one
  2  the catalogue is missing or unreadable
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'library/agent-system/registries/source-catalog.json'
OUTPUT = ROOT / 'library/docs/sources/source-index.yaml'

# Preferred view order. The catalogue carries two historical view shapes; an
# entry is rendered from the first view it actually has, verbatim.
VIEW_PREFERENCE = ('legacy', 'app_kit')
FIELD_ORDER = ('id', 'title', 'canonical_location', 'url', 'access_date', 'accessed',
               'status', 'verification', 'stability', 'kind', 'observed', 'note',
               'areas', 'recheck_days', 'review_interval_days', 'critical')


def render(catalog: dict) -> str:
    try:
        import yaml
    except ImportError:  # pragma: no cover
        raise SystemExit('pyyaml is required to render the source index')

    legacy_meta = (catalog.get('metadata') or {}).get('legacy') or {}
    derived = (catalog.get('metadata') or {}).get('derived') or {}

    sources = []
    for entry in sorted(catalog.get('sources') or [], key=lambda s: s.get('id', '')):
        views = entry.get('views') or {}
        name = next((v for v in VIEW_PREFERENCE if isinstance(views.get(v), dict)), None)
        if name is None:
            raise ValueError(f'source {entry.get("id")!r} has no renderable view '
                             f'(expected one of {VIEW_PREFERENCE})')
        view = views[name]
        ordered = {'view': name}
        for key in FIELD_ORDER:
            if key in view:
                ordered[key] = view[key]
        for key in sorted(set(view) - set(ordered)):
            ordered[key] = view[key]
        sources.append(ordered)

    document = {
        'generated_at': legacy_meta.get('generated_at', ''),
        'policy': legacy_meta.get('policy', {}),
        'inherited_registry_date': legacy_meta.get('generated_at', ''),
        'generation_semantics': ('Deterministic view of the canonical inventory; '
                                 'individual source-review dates are authoritative.'),
        'generated_from': 'agent-system/registries/source-catalog.json',
        'derived': derived,
        'sources': sources,
    }
    return yaml.safe_dump(document, sort_keys=False, allow_unicode=True,
                          default_flow_style=False, width=100)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true',
                    help='fail if the committed index differs from the generated one')
    args = ap.parse_args()

    if not CATALOG.is_file():
        print(f'ERROR catalogue not found: {CATALOG}')
        return 2
    try:
        catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
        rendered = render(catalog)
    except (OSError, ValueError) as exc:
        print(f'ERROR catalogue unreadable: {exc}')
        return 2

    if args.check:
        current = OUTPUT.read_bytes() if OUTPUT.is_file() else b''
        if current != rendered.encode('utf-8'):
            print(f'DRIFT {OUTPUT.relative_to(ROOT)} differs from the generated index')
            return 1
        print(f'OK {OUTPUT.relative_to(ROOT)} is current')
        return 0

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(rendered.encode('utf-8'))  # LF on every OS
    print(f'wrote {OUTPUT.relative_to(ROOT)} sources={len(catalog.get("sources") or [])}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
