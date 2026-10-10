#!/usr/bin/env python3
"""Extract vocabulary entries needing word-type properties, and merge enrichment back.

Enrichment needs inspected lexical evidence and explicit sense boundaries; model
knowledge may propose candidates but is not a morphology oracle. It is supplied as a compact {term -> properties} mapping rather than by rewriting the
whole (large) study_package.json. This tool provides the two deterministic halves:

  extract:  py tools/enrich_vocab.py extract <slug> --out <needs.json>
            -> writes a list of {term, pos, have:[fields present]} for entries missing a
               word-type-required property, so an agent can fill only the gaps.

  merge:    py tools/enrich_vocab.py merge <slug> --map <enrichment.json>
            -> merges {term: {plural, principal_parts, auxiliary, separable, reflexive,
               comparative, superlative, case, forms}} into input/<slug>/study_package.json
               by exact term match, only filling EMPTY fields (never overwrites authored data).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import get_course_path
from tools.validate_study_package import _vocab_property_issues

MERGEABLE = ("gender", "plural", "principal_parts", "auxiliary", "separable",
             "reflexive", "comparative", "superlative", "comparison_scope", "case", "forms", "lexical_details", "lexical_review")


def _contract_path(slug: str) -> Path:
    p = Path(get_course_path(slug)) / "study_package.json"
    if not p.is_file():
        raise SystemExit(f"No contract at {p}")
    return p


def _iter_vocab(package: dict):
    for unit in package.get("units", []):
        for section in unit.get("sections", []):
            for item in section.get("vocabulary", []) or section.get("vocab", []):
                if isinstance(item, dict):
                    yield section.get("number", ""), item


def extract(slug: str, out: Path) -> int:
    package = json.loads(_contract_path(slug).read_text(encoding="utf-8"))
    needs = []
    from tools.german_lexical import is_german, entries, project
    if is_german(package.get('meta',{})):
        for pointer,item in entries(package):
            if not isinstance(item,dict):continue
            info=project(item)
            if info['missing'] or info['withheld_inferred_forms'] or info['errors']:
                needs.append({'pointer':pointer,'term':info['term'],'pos':info['pos'],
                    'meaning':item.get('meaning',''),'have':info['values'],
                    'missing':info['missing'],'errors':info['errors'],
                    'policy':'Resolve this sense with inspected evidence; unknown is not false.'})
    else:
        for sec_no,item in _iter_vocab(package):
            err,warn=_vocab_property_issues(item,sec_no,0)
            if err or warn:needs.append({'term':item.get('term',''),'pos':item.get('pos',''),
                                       'have':sorted(k for k in MERGEABLE if item.get(k) is not None),
                                       'issues':err+warn})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(needs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{slug}: {len(needs)} entries need enrichment -> {out}")
    return 0


def merge(slug: str, mapping_paths: list[Path]) -> int:
    path = _contract_path(slug)
    package = json.loads(path.read_text(encoding="utf-8"))
    # Accept one or more map files; later files fill gaps left by earlier ones.
    mapping: dict = {}
    for mp in mapping_paths:
        data = json.loads(mp.read_text(encoding="utf-8"))
        if isinstance(data, list):
            data = {str(m.get("term", "")): m for m in data if isinstance(m, dict)}
        for term, props in data.items():
            mapping.setdefault(term, {}).update(props if isinstance(props, dict) else {})
    from tools.claim_evidence import audit as evidence_audit, content_hash
    from tools.german_lexical import is_german, entries
    old=evidence_audit(package,root=path.parent)
    if not old['valid']:raise ValueError('Resolve stale evidence before enrichment')
    targets=list(entries(package)) if is_german(package.get('meta',{})) else list(_iter_vocab(package))
    senses={}
    for pointer,item in targets:
        if isinstance(item,dict):senses.setdefault(item.get('term',''),set()).add((item.get('pos',''),item.get('meaning','')))
    for term,props in mapping.items():
        if len(senses.get(term,[]))>1 and not props.get('pointer'):
            raise ValueError('Ambiguous term: supply the exact pointer for '+term)
    filled = 0
    touched = 0
    for _sec, item in targets:
        if not isinstance(item,dict):continue
        term = str(item.get("term", ""))
        props = mapping.get(term)
        if not isinstance(props, dict) or (props.get("pointer") and props["pointer"] != _sec):
            continue
        changed = False
        for key in MERGEABLE:
            val = props.get(key)
            if val in (None, ""):
                continue
            if item.get(key) is None or item.get(key) == "" or item.get(key) == {}:  # keep explicit False
                item[key] = val
                filled += 1
                changed = True
        if changed:
            touched += 1
    if 'grounding' in package:package['grounding']['content_sha256']=content_hash(package)
    current=evidence_audit(package,root=path.parent)
    if not current['valid']:raise ValueError('Existing review context changed: '+str(current['errors']))
    from tools.grounding_cli import atomic_write
    atomic_write(path,package)
    print(f"{slug}: filled {filled} properties across {touched} entries -> {path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("extract")
    ex.add_argument("slug")
    ex.add_argument("--out", type=Path, required=True)
    mg = sub.add_parser("merge")
    mg.add_argument("slug")
    mg.add_argument("--map", type=Path, required=True, nargs="+", dest="mapping",
                    help="One or more term->properties JSON maps (merged in order)")
    args = parser.parse_args()
    if args.cmd == "extract":
        return extract(args.slug, args.out)
    return merge(args.slug, args.mapping)


if __name__ == "__main__":
    raise SystemExit(main())
