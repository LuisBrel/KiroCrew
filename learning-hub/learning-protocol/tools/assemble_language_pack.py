#!/usr/bin/env python3
"""Assemble a language-course study_package.json from authored units + a scaffold.

Given a JSON file holding {"units":[...]} (the output of the level-authoring workflow) and
the course meta, this writes input/<slug>/study_package.json with a complete meta block,
a glossary auto-derived from the vocabulary (if none supplied), and an assessment block.
It is deliberately deterministic so every CEFR level assembles the same way.

Usage:
  py tools/assemble_language_pack.py german_a2 \
    --units path/to/units.json --course-name "German A2 (Elementary German)" \
    --course-code GER-A2 --reference CEFR_A2_German_Reference.md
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
from tools.vocab_ledger import normalize_term


def dedupe_vocabulary(units: list, *, seen: set[str] | None = None) -> tuple[list, int]:
    """Remove duplicate vocabulary entries in-place across the pack, keeping the first
    occurrence. ``seen`` (normalized terms from LOWER levels) lets a higher level also
    drop any word already taught earlier, enforcing no cross-level repeats. Returns
    (units, removed_count)."""
    seen = set(seen or set())
    removed = 0
    for unit in units:
        for section in unit.get("sections", []):
            vocab = section.get("vocabulary")
            if not vocab:
                continue
            kept = []
            for item in vocab:
                term = item.get("term", "") if isinstance(item, dict) else (
                    item[0] if isinstance(item, (list, tuple)) and item else str(item))
                norm = normalize_term(term)
                if not norm or norm in seen:
                    removed += 1
                    continue
                seen.add(norm)
                kept.append(item)
            section["vocabulary"] = kept
    return units, removed


def _derive_glossary(units: list, limit: int = 40) -> list:
    """Build a glossary from the most useful vocabulary if the pack has none: pick the
    first N unique terms with a gender or a definition, as {term, definition}."""
    seen = set()
    glossary = []
    for unit in units:
        for section in unit.get("sections", []):
            for v in section.get("vocabulary", []):
                if not isinstance(v, dict):
                    continue
                term = str(v.get("term", "")).strip()
                key = term.lower()
                if not term or key in seen:
                    continue
                seen.add(key)
                meaning = str(v.get("meaning", "")).strip()
                if meaning:
                    glossary.append({"term": term, "definition": meaning})
                if len(glossary) >= limit:
                    return glossary
    return glossary


def assemble(slug: str, units: list, *, course_name: str, course_code: str,
             reference: str, language: str = "de",
             institution: str = "Independent / CEFR-aligned",
             how_to_use: str = "", glossary: list | None = None,
             assessment: dict | None = None) -> dict:
    glossary = glossary or _derive_glossary(units)
    assessment = assessment or {
        "overview": (
            f"{course_name} follows the standard CEFR examination format (Goethe/telc): four "
            "parts — Hören, Lesen, Schreiben, Sprechen — on level-appropriate topics."
        ),
        "task_types": [
            "Listening: understand level-appropriate spoken exchanges and announcements.",
            "Reading: understand level-appropriate texts and find specific information.",
            "Writing: produce the level-appropriate written forms (messages, letters, essays).",
            "Speaking: introduce, describe, narrate, and discuss at the target level.",
        ],
        "checklist": [
            "Can I use this level's core grammar accurately?",
            "Do I know the level's active vocabulary?",
            "Can I produce the required written and spoken forms?",
        ],
    }
    return {
        "schema_version": "1.0",
        "meta": {
            "course_name": course_name,
            "course_code": course_code,
            "course_type": "language",
            "assessment_type": "exam",
            "language": language,
            "institution": institution,
            "source_policy": "CEFR-standard-first, enriched by any supplied materials",
            "generated_from": [reference, "COURSE_PROJECT.md"],
            "excluded_sources": ["study_outputs/**"],
            "unresolved_sources": [],
        },
        "how_to_use": how_to_use or (
            "Study each unit in order: learn the vocabulary tables and grammar paradigms, "
            "read the dialogues aloud, then do the practice problems in the workbook and "
            "check the answers. Use the revision companion for active recall and the "
            "assessment companion to rehearse the exam format."
        ),
        "units": units,
        "glossary": glossary,
        "assessment": assessment,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug")
    parser.add_argument("--units", type=Path, required=True,
                        help="JSON file with {'units':[...]} or a bare [...] list")
    parser.add_argument("--course-name", required=True)
    parser.add_argument("--course-code", required=True)
    parser.add_argument("--reference", required=True, help="CEFR reference filename")
    parser.add_argument("--language", default="de")
    parser.add_argument("--scaffold", type=Path,
                        help="Optional JSON with how_to_use/glossary/assessment overrides")
    parser.add_argument("--seen", type=Path,
                        help="Optional JSON list of normalized terms from LOWER levels to "
                             "drop, enforcing no cross-level vocabulary repeats")
    args = parser.parse_args()

    data = json.loads(args.units.read_text(encoding="utf-8"))
    units = data.get("units", data) if isinstance(data, dict) else data
    seen = set()
    if args.seen and args.seen.is_file():
        seen = set(json.loads(args.seen.read_text(encoding="utf-8")))
    units, removed = dedupe_vocabulary(units, seen=seen)
    if removed:
        print(f"De-duplicated {removed} repeated vocabulary entries"
              + (" (incl. cross-level)" if seen else ""))
    scaffold = {}
    if args.scaffold and args.scaffold.is_file():
        scaffold = json.loads(args.scaffold.read_text(encoding="utf-8"))

    package = assemble(
        args.course_slug, units,
        course_name=args.course_name, course_code=args.course_code,
        reference=args.reference, language=args.language,
        how_to_use=scaffold.get("how_to_use", ""),
        glossary=scaffold.get("glossary"),
        assessment=scaffold.get("assessment"),
    )
    out = Path(get_course_path(args.course_slug)) / "study_package.json"
    out.write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    nsec = sum(len(u.get("sections", [])) for u in units)
    nvocab = sum(len(s.get("vocabulary", [])) for u in units for s in u.get("sections", []))
    print(f"Wrote {out}")
    print(f"units={len(units)} sections={nsec} vocab={nvocab} glossary={len(package['glossary'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
