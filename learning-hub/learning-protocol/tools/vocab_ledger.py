#!/usr/bin/env python3
"""Cross-level vocabulary ledger for CEFR language-course families (e.g. German A1-B2).

A language course reaches its internal curriculum target only if it introduces enough NET-NEW vocabulary
and does not merely repeat earlier levels. This tool reads the study_package.json of one or
more course slugs (in CEFR order), normalizes every vocabulary term, and reports:

  - the unique-term count per level and cumulative,
  - duplicates WITHIN a level,
  - duplicates ACROSS levels (a term that already appeared at a lower level),
  - whether each level meets the project's planning target.

It also emits the accumulated "seen" term list so the next level's author can avoid repeats.
Terms are normalized by lowercasing, stripping articles (der/die/das/ein/eine) and trailing
gloss/parentheses, so "die Mutter" and "Mutter" count as the same word.

Usage:
  py tools/vocab_ledger.py german_a1 german_a2 german_b1 german_b2
  py tools/vocab_ledger.py german_a1 --seen-out output/german_a2/assets/seen_terms.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import get_assets_dir, get_course_path

# Internal planning targets, not official CEFR thresholds. CEFR defines performance
# descriptors and does not prescribe one universal vocabulary count. Keep this alias for
# compatibility with existing callers and reports.
CEFR_NEW_TARGETS = {"a1": 500, "a2": 500, "b1": 1000, "b2": 1400}

_ARTICLE_RE = re.compile(r"^(?:der|die|das|den|dem|des|ein|eine|einen|einem|einer|eines)\s+",
                         re.IGNORECASE)


def normalize_term(term: str) -> str:
    """Normalize a vocabulary term for dedup: lowercase, drop article, drop parentheticals
    and gloss after a slash/semicolon, collapse whitespace."""
    text = str(term).strip().lower()
    text = re.sub(r"\([^)]*\)", "", text)          # drop "(informal)" etc.
    text = re.split(r"[/;,]", text)[0]              # keep the head word of "a / b"
    text = _ARTICLE_RE.sub("", text.strip())        # drop leading article
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _level_of(slug: str) -> str:
    m = re.search(r"(a1|a2|b1|b2|c1|c2)$", slug.lower())
    return m.group(1) if m else slug.lower()


def _load_contract(slug: str) -> dict | None:
    for candidate in (
        Path(get_course_path(slug)) / "study_package.json",
        Path(get_assets_dir(slug, create=False)) / "study_package.json",
    ):
        if candidate.is_file():
            return json.loads(candidate.read_text(encoding="utf-8"))
    return None


def _terms(package: dict) -> list[str]:
    terms = []
    for unit in package.get("units", []):
        for section in unit.get("sections", []):
            for item in section.get("vocabulary", []) or section.get("vocab", []):
                if isinstance(item, dict):
                    term = item.get("term") or item.get("word") or item.get("source") or ""
                elif isinstance(item, (list, tuple)) and item:
                    term = item[0]
                else:
                    term = str(item)
                if str(term).strip():
                    terms.append(str(term).strip())
    return terms


def audit(slugs: list[str]) -> dict:
    """Audit vocabulary across the given slugs, processed in CEFR order."""
    seen: dict[str, str] = {}          # normalized term -> first level that introduced it
    levels = []
    for slug in slugs:
        package = _load_contract(slug)
        level = _level_of(slug)
        if package is None:
            levels.append({"slug": slug, "level": level, "present": False})
            continue
        raw = _terms(package)
        within_dupes: list[str] = []
        cross_dupes: list[dict] = []
        local_seen: set[str] = set()
        net_new = 0
        for term in raw:
            norm = normalize_term(term)
            if not norm:
                continue
            if norm in local_seen:
                within_dupes.append(term)
                continue
            local_seen.add(norm)
            if norm in seen:
                cross_dupes.append({"term": term, "first_seen": seen[norm]})
            else:
                seen[norm] = level
                net_new += 1
        target = CEFR_NEW_TARGETS.get(level)
        levels.append({
            "slug": slug,
            "level": level,
            "present": True,
            "raw_terms": len(raw),
            "unique_terms": len(local_seen),
            "net_new_terms": net_new,
            "within_level_duplicates": within_dupes,
            "cross_level_duplicates": cross_dupes,
            "cefr_new_target": target,
            "target_basis": "internal Learning Protocol planning target; not an official CEFR count",
            "meets_target": (target is None or net_new >= target),
        })
    return {
        "cumulative_unique_terms": len(seen),
        "levels": levels,
        "ok": all(
            lvl.get("present", False)
            and not lvl.get("within_level_duplicates")
            and not lvl.get("cross_level_duplicates")
            and lvl.get("meets_target", True)
            for lvl in levels
        ),
    }


def seen_terms(slugs: list[str]) -> list[str]:
    """Return the sorted set of normalized terms already used by the given slugs."""
    seen: set[str] = set()
    for slug in slugs:
        package = _load_contract(slug)
        if package is None:
            continue
        for term in _terms(package):
            norm = normalize_term(term)
            if norm:
                seen.add(norm)
    return sorted(seen)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slugs", nargs="+", help="Course slugs in CEFR order")
    parser.add_argument("--seen-out", type=Path,
                        help="Write the accumulated normalized seen-term list here (JSON)")
    parser.add_argument("--report", type=Path, help="Write the full audit report here (JSON)")
    args = parser.parse_args()

    report = audit(args.slugs)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    if args.seen_out:
        args.seen_out.parent.mkdir(parents=True, exist_ok=True)
        args.seen_out.write_text(json.dumps(seen_terms(args.slugs), ensure_ascii=False,
                                            indent=2) + "\n", encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
