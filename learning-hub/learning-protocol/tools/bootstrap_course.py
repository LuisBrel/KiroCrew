#!/usr/bin/env python3
"""Bootstrap a starter COURSE_PROJECT.md from a one-line subject description.

Goal: the human only points at a folder and says what the course is ("statistics",
"German A1", "intro to python", "business ethics"). This infers the course_type (the
conceptual/procedural/hybrid/language router) from the subject and writes a starter
COURSE_PROJECT.md that a synthesis agent then fills against the actual sources.

The type inference is a transparent keyword heuristic; `--type` overrides it. It is a
starting point — the structure-authority agent still verifies the structure against the
official coursebook and corrects the type if the sources disagree.

Usage:
  python aion.py course bootstrap german_a1 --name "German A1"
  python aion.py course bootstrap statistics --name "Statistics" --code DLBDSSPDS01
  python aion.py course bootstrap intro_python --name "Introduction to Python" --type procedural
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import get_course_path

# Keyword -> course_type. Order matters: language and procedural are checked before the
# broader hybrid/conceptual buckets. Keep these lowercase; matched as word-ish substrings.
_LANGUAGE_HINTS = (
    "german", "deutsch", "spanish", "español", "espanol", "french", "français", "francais",
    "italian", "italiano", "portuguese", "português", "dutch", "russian", "japanese",
    "chinese", "mandarin", "korean", "arabic", "language a1", "language a2", "language b1",
    "language b2", " a1", " a2", " b1", " b2", " c1", " c2", "cefr",
)
_PROCEDURAL_HINTS = (
    "math", "mathematic", "calculus", "algebra", "analysis", "statistic", "probability",
    "geometry", "trigonometry", "physics", "chemistry", "quantitative", "econometric",
    "accounting", "finance math", "linear algebra", "discrete math", "numerical",
    "python", "java", "javascript", "programming", "coding", "sql", "data structures",
    "algorithms", "c++", "rust",
)
_HYBRID_HINTS = (
    "artificial intelligence", " ai", "machine learning", "data science", "cloud",
    "computer science", "engineering", "quantitative methods", "data analytics",
    "software", "networking", "cybersecurity", "databases",
)
_CONCEPTUAL_HINTS = (
    "ethics", "philosophy", "history", "law", "management", "marketing", "psychology",
    "sociology", "business", "economics theory", "literature", "politics", "culture",
    "communication", "leadership", "strategy", "intercultural",
)


def infer_course_type(subject: str) -> tuple[str, str]:
    """Return (course_type, reason) inferred from a subject description."""
    s = " " + subject.lower().strip() + " "
    for kw in _LANGUAGE_HINTS:
        if kw in s:
            return "language", f"matched language hint '{kw.strip()}'"
    for kw in _PROCEDURAL_HINTS:
        if kw in s:
            return "procedural", f"matched procedural/STEM hint '{kw.strip()}'"
    for kw in _HYBRID_HINTS:
        if kw in s:
            return "hybrid", f"matched hybrid (concept + technique) hint '{kw.strip()}'"
    for kw in _CONCEPTUAL_HINTS:
        if kw in s:
            return "conceptual", f"matched conceptual hint '{kw.strip()}'"
    return "conceptual", "no keyword matched; defaulting to conceptual (verify against sources)"


def _cefr_level(subject: str) -> str | None:
    m = re.search(r"\b([abc][12])\b", subject.lower())
    return m.group(1).upper() if m else None


def render_course_project(name: str, code: str, course_type: str, language: str, *,
                          institution: str = "IU International University of Applied Sciences",
                          assessment_type: str = "exam") -> str:
    is_language = course_type == "language"
    is_procedural = course_type in ("procedural", "hybrid")
    lang_line = f"\n- **Language:** {language}" if is_language else ""
    if is_language:
        structure_hint = (
            "1. Erste Einheit / First unit theme\n"
            "   - 1.1 Section theme (grammar point or vocabulary theme)\n"
            "   - 1.2 Section theme\n"
            "(Mirror the CEFR level's themes; each section becomes vocabulary + grammar +\n"
            "dialogue content. The structure-authority agent fills this from the sources /\n"
            "CEFR reference.)"
        )
    else:
        structure_hint = (
            "1. Official Unit Title\n"
            "   - 1.1 Official Section Title\n"
            "   - 1.2 Official Section Title\n"
            "(Mirror the official coursebook table of contents exactly, in order.)"
        )
    proc = ""
    if is_procedural:
        proc = (
            "\n## Procedural-mode requirements\n\n"
            "Each method needs formulas with symbol definitions, a step-by-step "
            "`Step | action | write` procedure, recognition cues, method-selection guidance, "
            "and a fully solved ladder of 1 easy + 2 medium + 3 hard examples per section. "
            "Math in LaTeX (`$...$` inline), programming steps as `format: code`. Python/SymPy "
            "verify every calculation.\n"
        )
    lang_req = ""
    if is_language:
        lang_req = (
            "\n## Language-mode requirements\n\n"
            "Target the public CEFR spec for the level (can-do descriptors, grammar inventory, "
            "active-vocabulary count). Each section carries `cando` goals, a `vocabulary[]` table "
            "(every entry with its word-type properties: nouns need gender + plural; verbs need "
            "auxiliary + principal parts for irregulars; prepositions need case), grammar "
            "`paradigms[]`, `dialogues[]` with translations, and `practice_problems[]`. Set "
            "`meta.language` to the target language. For a multi-level family, keep vocabulary "
            "net-new per level (verify with `python aion.py course vocab-ledger`).\n"
        )
    return f"""# University Course Project - {name}

## Course Info

- **Course Name:** {name}
- **Course Code:** {code}
- **Institution:** {institution}
- **Course Type:** {course_type}
- **Assessment Type:** {assessment_type}{lang_line}

<!-- Course Type is the ROUTER (conceptual | procedural | hybrid | language). It was
     inferred from the subject you gave; the structure-authority agent verifies it against
     the actual sources and corrects it if needed. -->

## Purpose

Create source-grounded study materials. The official assessment instructions and coursebook
remain authoritative.

## Source priority

1. Official assessment task, guidelines, rubric, and current university instructions
2. Official coursebook (or the CEFR reference for a language course)
3. Official slides and unit materials
4. Official transcripts
5. Personal notes and prep questions
6. External sources, clearly identified

## Required structure

{structure_hint}

## Assessment evidence

- Official format:
- Official rubric or weights:
- Practice/prep-question signals:
- Unsupported predictions to avoid:
{proc}{lang_req}
## Deliverables and navigation

Four documents from one validated study_package.json: Study Guide, Worked Examples workbook
(procedural/hybrid/language with drills), Revision Companion, Assessment Companion. Course
Type above must match `meta.course_type` (a mismatch, or a missing COURSE_PROJECT.md, fails
validation).
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug")
    parser.add_argument("--name", help="Human course name (defaults from the slug)")
    parser.add_argument("--code", default="", help="Official course code, if known")
    parser.add_argument("--type", dest="course_type",
                        choices=["auto", "conceptual", "procedural", "hybrid", "language"],
                        default="auto", help="Course type; 'auto' infers from name/subject")
    parser.add_argument("--language", default="de",
                        help="Target language tag for language courses (de, es, fr, ...)")
    parser.add_argument("--force", action="store_true",
                        help="Overwrite an existing COURSE_PROJECT.md")
    parser.add_argument("--institution", default="IU International University of Applied Sciences",
                        help="Institution line; say 'none' for a self-study course")
    parser.add_argument("--assessment-type", default="exam",
                        help="exam, case_study, project, 'no formal assessment', ...")
    args = parser.parse_args()

    course_dir = Path(get_course_path(args.course_slug))
    course_dir.mkdir(parents=True, exist_ok=True)
    name = args.name or args.course_slug.replace("_", " ").title()
    if args.course_type == "auto":
        course_type, reason = infer_course_type(name)
    else:
        course_type, reason = args.course_type, "explicitly specified"
    dest = course_dir / "COURSE_PROJECT.md"
    if dest.is_file() and not args.force:
        print(f"COURSE_PROJECT.md already exists at {dest}; use --force to overwrite.",
              file=sys.stderr)
        return 2
    dest.write_text(
        render_course_project(name, args.code, course_type, args.language,
                              institution=args.institution, assessment_type=args.assessment_type),
        encoding="utf-8",
    )
    level = _cefr_level(name)
    print(f"Wrote {dest}")
    print(f"  course_type = {course_type}  ({reason})")
    if course_type == "language":
        print(f"  language = {args.language}" + (f"  | CEFR level detected: {level}" if level else ""))
    print("  Next: drop the sources in the folder, then run intake + synthesis "
          "(or `/goal " + args.course_slug + "`). The structure-authority agent will verify "
          "the structure and type against the sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
