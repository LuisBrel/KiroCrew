#!/usr/bin/env python3
"""Validate a model-generated study_package.json before rendering DOCX files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import (
    get_assets_dir,
    get_course_path,
    get_output_dir,
    resolve_asset_path,
)

SCHEMA_PATH = ROOT / "tools" / "schemas" / "study_package.schema.json"
try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover - requirements.txt supplies this dependency
    Draft202012Validator = None


# The section-structure block is normally headed "## Required structure", but
# hand-authored or translated COURSE_PROJECT.md files use variants. Accept any of
# these headings (case-insensitive) so a non-standard file still yields a check.
_STRUCTURE_HEADING_RE = re.compile(
    r"^#{1,6}\s*(?:required\s+structure|course\s+structure|structure|coursebook\s+structure|"
    r"units?\s+and\s+sections?|table\s+of\s+contents|contents|outline|syllabus)\b.*$",
    re.IGNORECASE | re.MULTILINE,
)
# A section line INSIDE a recognized structure block: an optional bullet/number prefix,
# then N.M (or N.M.K) and a title. Accepts "- 1.1 Title", "1.1 Title", "1.1) Title".
_SECTION_LINE_RE = re.compile(r"^[-*\d.\s]*?(\d+\.\d+(?:\.\d+)?)[.)]?\s+(.+)$")
# STRICTER pattern for the no-heading fallback, where we scan the whole file and must not
# mistake prose decimals ("5.0 is the maximum GPA", "2.5 credit points") for sections.
# Requires a bullet marker before the number, so only intentional list entries count.
_FALLBACK_SECTION_RE = re.compile(r"^[-*]\s*(\d+\.\d+(?:\.\d+)?)[.)]?\s+(.+)$")
_UNIT_LINE_RE = re.compile(r"^[-*]?\s*(\d+)[.)]?\s+(.+)$")


def parse_course_structure(path: Path) -> list[tuple[str, str]]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    heading = _STRUCTURE_HEADING_RE.search(text)
    if heading:
        # Take everything from just after the heading to the next markdown heading.
        rest = text[heading.end():]
        next_heading = re.search(r"\n#{1,6}\s+\S", rest)
        block = rest[: next_heading.start()] if next_heading else rest
        pattern = _SECTION_LINE_RE
    else:
        # No recognizable heading: scan the whole file, but only accept clearly-marked
        # bulleted section entries so prose decimals do not become phantom sections.
        block = text
        pattern = _FALLBACK_SECTION_RE
    result = []
    seen = set()
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        section = pattern.match(line)
        if section:
            number = section.group(1)
            if number in seen:
                continue
            seen.add(number)
            # Strip trailing markdown emphasis/backticks from the title.
            title = section.group(2).strip().strip("*_`").strip()
            result.append((number, title))
    return result


def parse_course_units(path: Path) -> list[tuple[str, str]]:
    """Read first-level numbered units from the recognized structure block."""
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    heading = _STRUCTURE_HEADING_RE.search(text)
    if not heading:
        return []
    rest = text[heading.end():]
    next_heading = re.search(r"\n#{1,6}\s+\S", rest)
    block = rest[: next_heading.start()] if next_heading else rest
    result = []
    seen = set()
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = _UNIT_LINE_RE.match(line)
        if not match or match.group(1) in seen:
            continue
        seen.add(match.group(1))
        result.append((match.group(1), match.group(2).strip().strip("*_`").strip()))
    return result


def parse_course_type(path: Path) -> str | None:
    """Read the declared Course Type from COURSE_PROJECT.md, if present."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"Course\s*Type[\s*_`]*[:=][\s*_`]*([A-Za-z]+)", text, re.IGNORECASE)
    if not match:
        return None
    value = match.group(1).strip().lower()
    return value if value in {"conceptual", "procedural", "hybrid", "language"} else None


# Sections that legitimately carry little teaching prose (e.g. outlook/preview).
_LOW_PROSE_SECTION_RE = re.compile(r"\b(outlook|preview|overview|introduction|wrap[- ]?up)\b",
                                   re.IGNORECASE)


def _question_answer(item):
    if isinstance(item, str):
        return item, ""
    return item.get("question", ""), item.get("answer", "")


def _figure_src(fig) -> str:
    if isinstance(fig, str):
        return fig
    if isinstance(fig, dict):
        return str(fig.get("src") or fig.get("file") or fig.get("path") or "")
    return ""


def _collect_figure(bucket: list, sec_no: str, fig) -> None:
    src = _figure_src(fig)
    if src:
        bucket.append((sec_no, src))


def _schema_issues(package: dict) -> list[str]:
    """Return human-readable JSON Schema violations before content-specific gates."""
    if Draft202012Validator is None:
        return ["JSON Schema validation is unavailable; install requirements.txt (jsonschema)."]
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
    except Exception as exc:  # pragma: no cover - exercised only by broken installs/files
        return [f"Could not load the study-package schema: {type(exc).__name__}: {exc}"]
    issues = []
    for issue in sorted(validator.iter_errors(package), key=lambda item: list(item.path)):
        location = ".".join(str(part) for part in issue.path) or "<root>"
        issues.append(f"Schema violation at {location}: {issue.message}")
    return issues


# Weak-verb participles are fully rule-based (machen -> gemacht), so a missing principal_parts
# there is acceptable; strong/irregular/mixed verbs are not predictable and must show their
# Stammformen. This heuristic flags the verbs that genuinely need them by matching the strong
# STEM at the END of the word, so a common prefix (be-, ver-, ent-, er-, ...) on a strong stem
# still triggers (verstehen, beginnen) while a regular verb that merely CONTAINS a strong stem
# as a substring does not (beantragen/beauftragen contain 'tragen' but are weak).
_STRONG_STEMS = (
    "sein", "haben", "werden", "gehen", "kommen", "nehmen", "geben", "sehen", "fahren",
    "laufen", "tragen", "schlafen", "lesen", "essen", "sprechen", "treffen", "finden",
    "bringen", "denken", "kennen", "ziehen", "schließen", "stehen", "bleiben", "heißen",
    "rufen", "schreiben", "steigen", "scheinen", "beginnen", "gewinnen", "schwimmen",
    "singen", "trinken", "helfen", "werfen", "brechen", "stechen", "fallen", "halten",
    "lassen", "raten", "waschen", "wachsen", "fangen", "hängen", "empfehlen", "gelten",
)
# Regular verbs that end in a strong-looking stem but are actually weak — do not flag.
_WEAK_EXCEPTIONS = {
    "beantragen", "beauftragen", "veranstalten", "beabsichtigen",
    "verblassen", "verhängen", "beanstanden", "begegnen",
    "heiraten",  # 'raten' is strong but 'heiraten' is weak
    "veranlassen",  # ends in 'lassen' but is weak (veranlasste/veranlasst)
}
_STRONG_VERB_HINT = re.compile(
    r"(?:" + "|".join(_STRONG_STEMS) + r")$",
    re.IGNORECASE,
)


def _vocab_property_issues(item: dict, sec_no: str, idx: int) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for a vocabulary entry missing the grammatical properties
    its part of speech requires. Language courses only; keyed on the entry's `pos`."""
    errors: list[str] = []
    warnings: list[str] = []
    pos = str(item.get("pos", "")).strip().lower()
    term = str(item.get("term", "")).strip() or f"item {idx}"
    if not pos:
        warnings.append(f"Section {sec_no} vocabulary '{term}' has no pos (part of speech)")
        return errors, warnings
    # Word-class flags. Guard against substring traps: 'adverb' contains 'verb', and
    # 'pronoun' contains 'noun' — neither should trigger the verb/noun property gates.
    is_adverb = "adverb" in pos
    is_pronoun = "pronoun" in pos
    is_verb = ("verb" in pos) and not is_adverb
    is_noun = ("noun" in pos) and not is_pronoun
    is_adj = "adject" in pos

    if is_noun:
        if not str(item.get("gender") or item.get("article") or "").strip():
            errors.append(f"Section {sec_no} noun '{term}' is missing its gender/article (der/die/das)")
        plural_only = "plural" in pos or "pl." in pos
        if not str(item.get("plural") or "").strip() and not plural_only:
            warnings.append(f"Section {sec_no} noun '{term}' is missing its plural form")
    elif is_verb:
        has_parts = bool(str(item.get("principal_parts") or item.get("forms") or "").strip())
        term_l = term.strip().lower()
        irregular = (
            (bool(_STRONG_VERB_HINT.search(term_l)) and term_l not in _WEAK_EXCEPTIONS)
            or "irregular" in pos or "strong" in pos
            or bool(item.get("separable")) or "separable" in pos
        )
        if irregular and not has_parts:
            errors.append(
                f"Section {sec_no} irregular/strong/separable verb '{term}' is missing its "
                "principal_parts (Präteritum – Partizip II)"
            )
        elif not has_parts:
            warnings.append(f"Section {sec_no} verb '{term}' has no principal_parts recorded")
        if not str(item.get("auxiliary") or "").strip() and not has_parts:
            warnings.append(f"Section {sec_no} verb '{term}' does not state its auxiliary (haben/sein)")
    elif "prepos" in pos:
        if not str(item.get("case") or item.get("forms") or "").strip():
            warnings.append(f"Section {sec_no} preposition '{term}' does not state the case it governs")
    return errors, warnings


def validate(package: dict, *, course_dir: Path | None = None,
             manifest_path: Path | None = None,
             figure_base_dirs: list[Path] | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    stats = {
        "units": 0,
        "sections": 0,
        "questions": 0,
        "source_refs": 0,
        "worked_examples": 0,
        "easy_examples": 0,
        "medium_examples": 0,
        "hard_examples": 0,
        "manifest_sources": 0,
        "sources_accounted": 0,
    }
    collected_refs: list[tuple[str, object]] = []
    collected_figures: list[tuple[str, str]] = []
    seen_example_ids: dict[str, str] = {}

    errors.extend(_schema_issues(package))

    if package.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    meta = package.get("meta")
    if not isinstance(meta, dict):
        errors.append("meta must be an object")
        meta = {}
    for key in (
        "course_name", "course_code", "course_type", "assessment_type", "language",
        "source_policy",
    ):
        if not str(meta.get(key, "")).strip():
            errors.append(f"meta.{key} is required")
    if meta.get("course_type") not in {"conceptual", "procedural", "hybrid", "language"}:
        errors.append("meta.course_type must be conceptual, procedural, hybrid, or language")

    units = package.get("units")
    if not isinstance(units, list) or not units:
        errors.append("units must be a non-empty list")
        units = []
    stats["units"] = len(units)
    seen_units, seen_sections = set(), set()
    ordered_sections: list[str] = []
    for ui, unit in enumerate(units):
        number = str(unit.get("number", "")).strip()
        title = str(unit.get("title", "")).strip()
        if not number or not title:
            errors.append(f"units[{ui}] requires number and title")
        if number in seen_units:
            errors.append(f"Duplicate unit number: {number}")
        seen_units.add(number)
        if unit.get("exam_priority") and not str(unit.get("priority_rationale", "")).strip():
            errors.append(f"Unit {number or ui + 1} has priority without priority_rationale")
        # Objectives are schema-required and agents.md-required; enforce non-empty.
        objectives = unit.get("objectives")
        if not objectives or not any(str(o).strip() for o in objectives):
            errors.append(f"Unit {number or ui + 1} has no learning objectives")
        sections = unit.get("sections", [])
        if not sections:
            errors.append(f"Unit {number or ui + 1} has no sections")
        for si, section in enumerate(sections):
            sec_no = str(section.get("number", "")).strip()
            sec_title = str(section.get("title", "")).strip()
            if not sec_no or not sec_title:
                errors.append(f"Unit {number} section {si} requires number and title")
            if sec_no in seen_sections:
                errors.append(f"Duplicate section number: {sec_no}")
            seen_sections.add(sec_no)
            if sec_no:
                ordered_sections.append(sec_no)
            stats["sections"] += 1
            summary_text = str(section.get("summary", "")).strip()
            if not summary_text:
                errors.append(f"Section {sec_no} has no summary")
            # Teaching-depth floor: a substantive section must teach, not just label.
            # Prose can live in summary/explanation/deep_dive/intuition/why_it_matters.
            teaching_chars = sum(
                len(str(section.get(field, "")).strip())
                for field in ("summary", "explanation", "deep_dive", "intuition", "why_it_matters")
            )
            is_low_prose = bool(_LOW_PROSE_SECTION_RE.search(sec_title))
            # Language sections teach through vocabulary tables, paradigms, and dialogues
            # rather than long prose, so they are exempt from the prose floor when they
            # carry that structured content (a language gate checks it below instead).
            has_language_content = bool(
                section.get("vocabulary") or section.get("vocab")
                or section.get("dialogues") or section.get("paradigms")
                or section.get("grammar_paradigms")
            )
            if not is_low_prose and not has_language_content and teaching_chars < 240:
                warnings.append(
                    f"Section {sec_no} has thin teaching prose ({teaching_chars} chars); "
                    "add intuition / why_it_matters / explanation so it teaches rather than lists"
                )
            if meta.get("course_type") == "language" and not (
                has_language_content or section.get("cando") or section.get("can_do")
            ) and not is_low_prose:
                warnings.append(
                    f"Section {sec_no} is in a language course but carries no vocabulary, "
                    "dialogue, grammar paradigm, or can-do goals; add structured language content"
                )
            # Word-type property gate: each vocabulary entry must carry the grammatical
            # properties its part of speech needs (nouns: gender+plural; irregular verbs:
            # principal parts; prepositions: case). Errors are hard for the required core
            # (noun gender), warnings for the strongly-recommended rest so a pack is not
            # blocked on a single missing plural.
            for vi, vitem in enumerate(section.get("vocabulary", []) or section.get("vocab", []), start=1):
                if not isinstance(vitem, dict):
                    continue
                err, warn = _vocab_property_issues(vitem, sec_no, vi)
                errors.extend(err)
                warnings.extend(warn)
            # Figures referenced by a section/example must resolve on disk (checked after
            # base dirs are known); collect them here.
            for fig in section.get("figures", []) or []:
                _collect_figure(collected_figures, sec_no, fig)
            if section.get("priority") and not str(section.get("priority_rationale", "")).strip():
                errors.append(f"Section {sec_no} has priority without priority_rationale")
            refs = section.get("source_refs", [])
            stats["source_refs"] += len(refs)
            if not refs:
                errors.append(f"Section {sec_no} has no source_refs")
            for ref in refs:
                source = ref if isinstance(ref, str) else ref.get("file", "")
                if not str(source).strip():
                    errors.append(f"Section {sec_no} contains a source reference without a file")
                collected_refs.append((sec_no, ref))
            questions = section.get("recall_questions", [])
            stats["questions"] += len(questions)
            for qi, question in enumerate(questions):
                q, a = _question_answer(question)
                if not q.strip() or not a.strip():
                    errors.append(f"Section {sec_no} recall question {qi + 1} needs question and answer")
            # Every practice problem must carry a model answer (same gate as recall Qs).
            for pi, problem in enumerate(section.get("practice_problems", []), start=1):
                if isinstance(problem, str):
                    errors.append(
                        f"Section {sec_no} practice problem {pi} needs a problem and an answer"
                    )
                    continue
                if not str(problem.get("problem", "")).strip():
                    errors.append(f"Section {sec_no} practice problem {pi} has no problem text")
                if not str(problem.get("answer", "")).strip():
                    errors.append(f"Section {sec_no} practice problem {pi} has no answer")
            for fi, formula in enumerate(section.get("formulas", [])):
                if not formula.get("expression") or not formula.get("meaning"):
                    errors.append(f"Section {sec_no} formula {fi + 1} needs expression and meaning")
                expression = re.sub(r"\\text\{.*?\}", "", str(formula.get("expression", "")))
                if re.search(
                    r"\b(for|there|such|where|every|when|implies|defined|approaches)\b",
                    expression,
                    re.IGNORECASE,
                ):
                    errors.append(
                        f"Section {sec_no} formula {fi + 1} contains prose in expression; "
                        "use symbolic LaTeX and move explanation to meaning"
                    )
                if meta.get("course_type") in {"procedural", "hybrid"}:
                    if not formula.get("symbols"):
                        errors.append(f"Section {sec_no} formula {fi + 1} has no symbol definitions")
                    if not formula.get("verified_with"):
                        errors.append(f"Section {sec_no} formula {fi + 1} lacks verified_with")
            formulas = section.get("formulas", [])
            procedure = section.get("procedure", [])
            examples = section.get("worked_examples", [])
            # The full procedural treatment - scaffold (recognition/method_selection/
            # considerations/exam_notes/procedure) plus the 1-easy/2-medium/3-hard ladder
            # - is a PROCEDURAL-course mandate. Math and statistics drill every method, so
            # any formula/procedure/example marks a section for the full ladder. HYBRID
            # courses (e.g. AI) teach concepts and may show one or two illustrative
            # examples without being a drill catalogue; forcing 6 hard examples per
            # section there would degrade the gold-standard teaching-first style. Examples
            # that ARE present still get per-example checks below regardless of course type.
            course_type = meta.get("course_type")
            procedural_section = course_type == "procedural"
            if procedural_section:
                for field in ("recognition", "method_selection", "considerations", "exam_notes"):
                    if not section.get(field):
                        errors.append(f"Section {sec_no} procedural teaching needs {field}")
                if not procedure:
                    errors.append(f"Section {sec_no} procedural teaching needs an exam-sheet procedure")
                difficulty_counts = {"easy": 0, "medium": 0, "hard": 0}
                for ex_i, example in enumerate(examples, start=1):
                    difficulty = str(example.get("difficulty", "")).strip().lower()
                    if difficulty.startswith("easy"):
                        difficulty_counts["easy"] += 1
                    elif difficulty.startswith("medium") or "intermediate" in difficulty:
                        difficulty_counts["medium"] += 1
                    elif difficulty.startswith("hard"):
                        difficulty_counts["hard"] += 1
                    else:
                        warnings.append(
                            f"Section {sec_no} worked example {ex_i} has an unrecognized "
                            f"difficulty '{example.get('difficulty', '')}'; use easy, medium, "
                            "or hard so it counts toward the ladder"
                        )
                if len(examples) < 6:
                    errors.append(
                        f"Section {sec_no} needs at least 6 worked examples (1 easy, 2 medium, 3 hard)"
                    )
                for label, minimum in (("easy", 1), ("medium", 2), ("hard", 3)):
                    if difficulty_counts[label] < minimum:
                        errors.append(
                            f"Section {sec_no} needs at least {minimum} {label} worked example(s)"
                        )
                    stats[f"{label}_examples"] += difficulty_counts[label]

            for ei, example in enumerate(examples):
                stats["worked_examples"] += 1
                for fig in example.get("figures", []) or []:
                    _collect_figure(collected_figures, sec_no, fig)
                if example.get("figure"):
                    _collect_figure(collected_figures, sec_no, example["figure"])
                example_id = str(example.get("id", "")).strip()
                if example_id:
                    if example_id in seen_example_ids:
                        errors.append(
                            f"Duplicate worked-example id '{example_id}' in sections "
                            f"{seen_example_ids[example_id]} and {sec_no}"
                        )
                    seen_example_ids[example_id] = sec_no
                if not example.get("question") or not example.get("answer"):
                    errors.append(f"Section {sec_no} worked example {ei + 1} needs question and answer")
                if not example.get("steps"):
                    errors.append(f"Section {sec_no} worked example {ei + 1} has no steps")
                # Full per-example rigor (knowns, verification, exam plan/tip, hidden cues,
                # granular reasons) is required for PROCEDURAL courses. Hybrid courses may
                # include a lighter illustrative example; it still needs question/answer/
                # steps (checked above) but is not forced to carry every drill field.
                if meta.get("course_type") == "procedural":
                    if not example.get("knowns"):
                        errors.append(f"Section {sec_no} worked example {ei + 1} has no knowns")
                    if not example.get("verification"):
                        errors.append(f"Section {sec_no} worked example {ei + 1} lacks verification")
                    if not example.get("exam_plan"):
                        errors.append(f"Section {sec_no} worked example {ei + 1} lacks exam_plan")
                    if not example.get("exam_tip"):
                        errors.append(f"Section {sec_no} worked example {ei + 1} lacks exam_tip")
                    difficulty = str(example.get("difficulty", "")).strip().lower()
                    if difficulty.startswith("hard"):
                        if not (example.get("revealing_phrases") or example.get("hidden_cues")):
                            errors.append(
                                f"Section {sec_no} hard example {ei + 1} lacks hidden-wording cues"
                            )
                        if len(example.get("steps", [])) < 3:
                            errors.append(
                                f"Section {sec_no} hard example {ei + 1} needs at least 3 granular steps"
                            )
                    for step_no, step in enumerate(example.get("steps", []), start=1):
                        if isinstance(step, dict) and not str(step.get("reason", "")).strip():
                            errors.append(
                                f"Section {sec_no} worked example {ei + 1} step {step_no} lacks a reason"
                            )
        for question in unit.get("unit_self_test", []):
            q, a = _question_answer(question)
            stats["questions"] += 1
            if not q.strip() or not a.strip():
                errors.append(f"Unit {number} self-test item needs question and answer")

    if course_dir:
        course_project = course_dir / "COURSE_PROJECT.md"
        if not course_project.is_file():
            errors.append(
                f"COURSE_PROJECT.md is missing for this course ({course_project}); the "
                "official coursebook structure cannot be verified. Create it from "
                "tools/prompts/course_project_config_template.md before building."
            )
        else:
            expected = parse_course_structure(course_project)
            expected_units = parse_course_units(course_project)
            actual_units = [(str(unit.get("number", "")).strip(),
                             str(unit.get("title", "")).strip())
                            for unit in units]
            if expected_units:
                expected_unit_numbers = [number for number, _ in expected_units]
                actual_unit_numbers = [number for number, _ in actual_units]
                if actual_unit_numbers != expected_unit_numbers:
                    errors.append(
                        "Unit order differs from COURSE_PROJECT.md: contract has "
                        f"{actual_unit_numbers}; coursebook has {expected_unit_numbers}"
                    )
            missing = [f"{n} {t}" for n, t in expected if n not in seen_sections]
            extra = [n for n in seen_sections if expected and n not in {x[0] for x in expected}]
            if missing:
                errors.append("Missing official sections: " + "; ".join(missing))
            if extra:
                warnings.append("Sections not listed in COURSE_PROJECT.md: " + ", ".join(sorted(extra)))
            # Order check: the sections the contract shares with the coursebook must appear
            # in the coursebook's order, not just be present as a set.
            expected_order = [n for n, _ in expected]
            contract_order = [n for n in ordered_sections if n in set(expected_order)]
            coursebook_shared = [n for n in expected_order if n in set(contract_order)]
            if contract_order != coursebook_shared:
                errors.append(
                    "Section order differs from COURSE_PROJECT.md: contract has "
                    f"{contract_order}; coursebook has {coursebook_shared}"
                )
            declared_type = parse_course_type(course_project)
            actual_type = meta.get("course_type")
            if declared_type and actual_type and declared_type != actual_type:
                errors.append(
                    f"meta.course_type '{actual_type}' does not match COURSE_PROJECT.md "
                    f"Course Type '{declared_type}'; procedural rigor is gated on this value"
                )
            if declared_type is None:
                warnings.append(
                    "COURSE_PROJECT.md does not declare a Course Type; add "
                    "'Course Type: conceptual|procedural|hybrid' so procedural checks are reliable"
                )

    manifest_sources: dict[str, dict] = {}
    if manifest_path and manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_sources = {s["path"]: s for s in manifest.get("sources", [])}
        stats["manifest_sources"] = len(manifest_sources)
        unresolved = [str(item) for item in meta.get("unresolved_sources", [])]
        if manifest.get("summary", {}).get("needs_transcription"):
            warnings.append("One or more media sources still need transcription")
            for source, info in manifest_sources.items():
                if info.get("status") != "needs_transcription":
                    continue
                if not any(source in item for item in unresolved):
                    errors.append(
                        f"Media source '{source}' still needs transcription; record it in "
                        "meta.unresolved_sources or provide a transcript sidecar"
                    )
        if manifest.get("summary", {}).get("errors"):
            errors.append("The intake manifest contains extraction errors")
    if manifest_sources:
        for sec_no, ref in collected_refs:
            source = ref if isinstance(ref, str) else ref.get("file", "")
            if source and source not in manifest_sources:
                errors.append(f"Unknown source reference in section {sec_no}: {source}")
                continue
            if source and manifest_sources[source].get("type") in {"pdf", "pptx"}:
                location = "" if isinstance(ref, str) else (ref.get("pages") or ref.get("location") or "")
                if not str(location).strip():
                    errors.append(f"Section {sec_no} source {source} lacks a verified page/slide location")

    generated = meta.get("generated_from", [])
    if not generated:
        errors.append("meta.generated_from is empty; source coverage is not auditable")
    if manifest_sources:
        generated_set = {str(item) for item in generated}
        missing_coverage = []
        for source, info in manifest_sources.items():
            # COURSE_PROJECT.md is the course configuration, not synthesized content, so
            # it need not appear in generated_from.
            if source == "COURSE_PROJECT.md" or info.get("role") in {"course_config", "archive_container"}:
                continue
            if source in generated_set or any(source in item for item in unresolved):
                stats["sources_accounted"] += 1
            else:
                missing_coverage.append(source)
        if missing_coverage:
            errors.append("Manifest sources not accounted for: " + "; ".join(missing_coverage))
    excluded_sources = [str(x) for x in meta.get("excluded_sources", [])]
    if not any(token in value for value in excluded_sources
               for token in ("study_outputs", "study_pack", "output/")):
        errors.append(
            "meta.excluded_sources does not record prior-output exclusion "
            "(study_outputs/**, study_pack/**, or output/**)"
        )
    if not str(package.get("how_to_use", "")).strip():
        errors.append("how_to_use is required")
    if not package.get("glossary"):
        errors.append("Glossary is empty")
    assessment = package.get("assessment")
    if not isinstance(assessment, dict):
        errors.append("assessment must be an object")
    else:
        if not str(assessment.get("overview", "")).strip():
            errors.append("assessment.overview is required")
        if not assessment.get("task_types"):
            errors.append("assessment.task_types must describe what to practise")

    # Figures named in the contract must resolve on disk when we know where to look,
    # so a build never silently drops a diagram or embeds a broken-image placeholder.
    stats["figures"] = len(collected_figures)
    if collected_figures and figure_base_dirs:
        bases = [Path(b) for b in figure_base_dirs]
        for sec_no, src in collected_figures:
            candidate = Path(src).expanduser()
            found = False if candidate.is_absolute() else resolve_asset_path(src, bases) is not None
            if not found:
                errors.append(
                    f"Section {sec_no} references a figure that was not found or escapes the "
                    f"approved roots: {src}"
                )

    return {"valid": not errors, "errors": errors, "warnings": warnings, "stats": stats}


_validate_path_first_base = validate


def validate(package, *args, portable_visuals=False, **kwargs):
    from tools.visual_assets import derive_section_visual, visual_issues
    report = _validate_path_first_base(package, *args, **kwargs)
    if package.get('content_profile') == 'unified-visual-v1':
        meta = package.get('meta', {})
        course_type = meta.get('course_type', 'conceptual')
        if meta.get('document_layout') != 'comprehensive-unified':
            report['errors'].append('Unified guide requires meta.document_layout = comprehensive-unified')
        if meta.get('document_theme') != 'learning-protocol-terracotta':
            report['errors'].append('Unified guide requires meta.document_theme = learning-protocol-terracotta')
        required = ('key_points','voice_activity') if meta.get('teaching_design') == 'concept-specific-v2' else ('intuition','why_it_matters','connections','recognition','method_selection','considerations','key_points','voice_activity')
        for unit in package.get('units', []):
            if not str(unit.get('tutor_prompt','')).strip():
                report['errors'].append('Unified guide unit needs tutor_prompt: ' + str(unit.get('number','')))
            for section in unit.get('sections', []):
                if meta.get('teaching_design') == 'concept-specific-v2':
                    from tools.pedagogy_quality import issues as teaching_issues
                    report['errors'].extend(teaching_issues(section))
                number = str(section.get('number',''))
                for field in required:
                    value = section.get(field)
                    if not value or (isinstance(value, str) and not value.strip()):
                        report['errors'].append('Unified guide section ' + number + ' needs ' + field)
                if not section.get('visuals') and derive_section_visual(section, course_type) is None:
                    report['errors'].append('Unified guide section ' + number + ' has no authored or derivable teaching visual')
    visuals = []
    if package.get('orientation_visual'):
        visuals.append(package['orientation_visual'])
    for unit in package.get('units', []):
        visuals.extend(unit.get('visuals', []))
        for section in unit.get('sections', []):
            visuals.extend(section.get('visuals', []))
    for reference in package.get('reference_sections', []):
        for lesson in reference.get('lessons', []):
            visuals.extend(lesson.get('visuals', []))
    ids = set()
    for visual in visuals:
        report['errors'].extend(visual_issues(visual, portable=portable_visuals))
        if visual.get('id') in ids:
            report['errors'].append('Duplicate visual id: ' + str(visual.get('id')))
        ids.add(visual.get('id'))
    from tools.annotated_teaching import view_issues
    for unit in package.get('units', []):
        for section in unit.get('sections', []):
            report['errors'].extend(view_issues(section))
            for studio in section.get('learning_studios', []):
                report['errors'].extend(view_issues(studio))
                for visual in studio.get('visuals', []): report['errors'].extend(visual_issues(visual, portable=portable_visuals))
    from tools.visual_content_checks import checks as all_visual_checks
    report['errors'].extend(all_visual_checks(package, kwargs.get('figure_base_dirs'), portable=portable_visuals))
    from tools.claim_evidence import audit as evidence_audit
    source_root = kwargs.get('course_dir') or (Path(args[0]) if args else None)
    grounding = evidence_audit(package, root=source_root)
    report['errors'].extend(grounding['errors'])
    report['grounding'] = grounding
    if package.get('meta', {}).get('grounding_required') and 'grounding' not in package:
        report['errors'].append('Required claim-evidence ledger is missing')
    from tools.curriculum_coverage import audit as coverage_audit, implementation_issues
    coverage=coverage_audit(package)
    report['coverage']=coverage
    report['errors'].extend(coverage['errors'])
    for unit in package.get('units',[]):
        for section in unit.get('sections',[]):
            for lab in section.get('implementation_labs',[]):report['errors'].extend(implementation_issues(lab))
    from tools.pedagogy_quality import answer_support_report
    report['answer_support']=answer_support_report(package)
    report['errors'].extend(report['answer_support']['errors'])
    report['valid'] = not report['errors']
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--course-slug")
    parser.add_argument("--course-dir", "--input-dir", dest="course_dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if not args.package.is_file():
        print(
            f"study_package.json not found: {args.package}. Author it from "
            "tools/study_package_template.json (or run intake first), then validate.",
            file=sys.stderr,
        )
        return 2
    try:
        package = json.loads(args.package.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON in {args.package}: {exc}", file=sys.stderr)
        return 2
    course_dir = args.course_dir.expanduser().resolve() if args.course_dir else None
    if args.course_slug and course_dir is None:
        course_dir = Path(get_course_path(args.course_slug)).resolve()
    figure_base_dirs = None
    if course_dir:
        if args.output_dir:
            output_dir = args.output_dir.expanduser().resolve()
        elif args.course_slug:
            output_dir = Path(get_output_dir(args.course_slug))
        else:
            output_dir = course_dir / "study_pack"
        assets = output_dir / "assets"
        # Mirror build_docs.main()'s search order (incl. the output root) so a figure the
        # build would accept is not falsely reported missing by the standalone validator.
        figure_base_dirs = [course_dir, output_dir, assets, assets / "figures",
                            course_dir / "figures"]
    report = validate(package, course_dir=course_dir, manifest_path=args.manifest,
                      figure_base_dirs=figure_base_dirs)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["valid"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
