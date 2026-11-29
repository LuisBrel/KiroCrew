#!/usr/bin/env python3
"""Render validated study_package.json content into polished Word documents.

``--format html`` writes the offline HTML study guide instead (tools/guide_html), gated by the
atom-ID coverage check (tools/guide_coverage.py); ``aion course build`` uses it by default and
keeps DOCX as the ``--format docx`` export.  This script's own default stays DOCX for its
existing callers (assemble_unified_programs.py, verify_rebuild.py)."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from docx import Document
from docx.enum.text import WD_BREAK
from docx.shared import Pt, RGBColor

from tools.gen_utils import (
    add_callout,
    add_back_to_contents,
    add_bookmarked_heading,
    add_code_block,
    add_contents_page,
    add_definition_box,
    add_equation,
    add_example_heading,
    add_figures,
    add_horizontal_line,
    add_image,
    add_label,
    add_prompt_box,
    add_rich_text,
    add_readable_paragraphs,
    add_source_note,
    add_steps_table,
    add_table_with_header,
    add_worked_example_index,
    apply_compact_density,
    get_course_path,
    get_assets_dir,
    get_output_dir,
    list_available_courses,
    style_document,
)
from tools.labels import Labels, labels_for
from tools.validate_study_package import validate

DOC_TYPES = ("study_guide", "workbook", "revision", "assessment")
WORKBOOK_NAME = "Worked_Examples.docx"

DEFAULT_INSTITUTION = "IU International University of Applied Sciences"


class BuildContext:
    """Per-build rendering context: localized labels and figure search paths.

    Threaded through the render helpers so every document in one build shares the
    same language and can resolve figure files against the course's input and
    output-asset folders. Created from ``package['meta']`` in each ``build_*``."""

    def __init__(self, package: dict, base_dirs=None):
        meta = package.get("meta", {})
        self.meta = meta
        self.labels: Labels = labels_for(meta)
        self.institution = str(meta.get("institution", "")).strip() or DEFAULT_INSTITUTION
        self.base_dirs = list(base_dirs or [])
        # Language courses contain no mathematics; disabling the aggressive legacy-math
        # token detection stops German/Spanish tokens like "W-question" or "(aus)" from
        # rendering in math italic. Explicit $...$ still renders as equations everywhere.
        self.auto_math = meta.get("course_type") != "language"

    def L(self, key: str, default: str | None = None) -> str:
        return self.labels.get(key, default)


def _example_difficulty(example: dict) -> str:
    """Normalize a worked example's difficulty label to easy/medium/hard."""
    value = str(example.get("difficulty", "")).strip().lower()
    if value.startswith("easy"):
        return "easy"
    if value.startswith("medium") or "intermediate" in value:
        return "medium"
    if value.startswith("hard"):
        return "hard"
    return value or "worked"


def _example_id(section_number: str, index: int, example: dict) -> str:
    """Stable per-example anchor, honoring an explicit id when supplied."""
    supplied = str(example.get("id", "")).strip()
    if supplied:
        return supplied
    sec = str(section_number).replace(".", "_")
    return f"ex_{sec}_{index}"


def _example_answer_summary(example: dict) -> str:
    """One-line answer text for the Study-Guide index."""
    for key in ("result_summary", "answer"):
        value = str(example.get(key, "")).strip()
        if value:
            return value
    return ""


def _write_generation_report(output_dir: Path, package: dict, report: dict,
                             generated: list[dict]) -> None:
    meta = package.get("meta", {})
    warnings = list(report.get("warnings", []))
    warnings.extend(str(item) for item in meta.get("unresolved_sources", []))
    lines = [
        f"# Generation Report - {meta.get('course_name', 'Course')}",
        "",
        f"- Course code: {meta.get('course_code', '')}",
        f"- Assessment type: {meta.get('assessment_type', '')}",
        f"- Source files reviewed/accounted for: {len(meta.get('generated_from', []))}",
        f"- Validation: {'PASS' if report.get('valid') else 'FAIL'}",
        "- Word-equation format: native editable OMML",
        "- Render QA: PENDING - run the render command and inspect every page",
        "",
        "## User-facing documents",
        "",
    ]
    lines.extend(f"- {Path(item['path']).name}" for item in generated)
    lines.extend([
        "",
        "## Technical assets",
        "",
        "Structured content, manifests, validation evidence, render files, and archived "
        "previous runs are stored under `assets/` so this folder stays study-ready.",
        "",
        "## Limitations and warnings",
        "",
    ])
    if warnings:
        lines.extend(f"- {item}" for item in warnings)
    else:
        lines.append("- None recorded.")
    (output_dir / "assets" / "generation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _term_and_definition(item) -> tuple[str, str]:
    """Extract (term, definition) from a term entry of any authored shape.

    Accepts a dict ({term, definition}), a list/tuple of any length, or a bare string
    (split on the first ' - ' / ':' if present). Model-authored contracts vary, so this
    never raises on a short list or a plain string."""
    if isinstance(item, dict):
        return str(item.get("term", "")), str(item.get("definition", ""))
    if isinstance(item, (list, tuple)):
        term = str(item[0]) if len(item) > 0 else ""
        definition = str(item[1]) if len(item) > 1 else ""
        return term, definition
    text = str(item)
    for sep in (" - ", " – ", ": "):
        if sep in text:
            term, definition = text.split(sep, 1)
            return term.strip(), definition.strip()
    return text, ""


def _as_qa(item) -> tuple[str, str, str]:
    if isinstance(item, str):
        return item, "", "recall"
    return (
        str(item.get("question", "")),
        str(item.get("answer", "")),
        str(item.get("type", "recall")),
    )


def _add_bullets(doc, items: Iterable[str], *, keep_group: bool = False) -> None:
    items = list(items)
    for idx, item in enumerate(items):
        paragraph = doc.add_paragraph(style="List Bullet")
        add_rich_text(paragraph, str(item), auto_math=True)
        if keep_group and idx < len(items) - 1:
            paragraph.paragraph_format.keep_with_next = True


def _apply_companion_compactness(doc) -> None:
    """Keep shorter companion documents dense (shared with the Study Guide preset)."""
    apply_compact_density(doc)


def _table_widths(column_count: int) -> list[int]:
    patterns = {
        1: [9360],
        2: [3000, 6360],
        3: [1900, 3730, 3730],
        4: [1500, 2620, 2620, 2620],
    }
    if column_count in patterns:
        return patterns[column_count]
    base, remainder = divmod(9360, column_count)
    return [base + (1 if i < remainder else 0) for i in range(column_count)]


def _source_note(meta: dict) -> str:
    count = len(meta.get("generated_from", []))
    suffix = "Existing study_outputs excluded from synthesis." if any(
        "study_outputs" in str(item) for item in meta.get("excluded_sources", [])
    ) else "Source coverage recorded in the content contract."
    generated_from = meta.get("generated_from", [])
    research_backed = "research" in str(meta.get("status", "")).lower() or any(
        str(item).startswith(("http://", "https://")) for item in generated_from
    )
    synthesis = "Research-backed" if research_backed else "Coursebook-first"
    return f"{synthesis} synthesis from {count} inventoried sources. {suffix}"


def _unit_anchor(number: str) -> str:
    return "unit_" + str(number).replace(".", "_")


def _section_anchor(number: str) -> str:
    return "section_" + str(number).replace(".", "_")


def _unit_tutor_prompt(meta: dict, unit: dict) -> str:
    """Create a portable prompt even when the model omitted a custom unit prompt."""
    supplied = str(unit.get("tutor_prompt", "")).strip()
    if supplied:
        return supplied
    unit_label = f"Unit {unit.get('number', '')} - {unit.get('title', '')}"
    sections = "; ".join(
        f"{section.get('number', '')} {section.get('title', '')}".strip()
        for section in unit.get("sections", [])
    )
    procedural = meta.get("course_type") in {"procedural", "hybrid"}
    method = (
        "For each procedural concept use three layers: (1) the plain-language idea and "
        "recognition cues, (2) every formula/symbol and the mechanic, and (3) the exact "
        "line-by-line working I should write on an exam sheet. Never skip substitutions, "
        "algebra, units, domain checks, reasons, or final interpretation. Give at least one "
        "fully solved easy example, two different medium examples, and three genuinely "
        "different hard examples using hidden wording, method selection, parameter/domain "
        "conditions, or common traps."
        if procedural else
        "For each concept teach the plain-language idea, recognition cues, mechanism, "
        "application, limitations, comparisons, and an assessment-quality example."
    )
    return (
        f"Act as my source-grounded university tutor for {meta.get('course_name', 'this course')}, "
        f"{unit_label}. Stay inside this unit's official scope and terminology. The sections are: "
        f"{sections}. I may ask you to teach from zero, focus on one section, practise only, test "
        f"the whole unit, or use Socratic mode. First ask which mode I want and what I already know. "
        f"{method} During practice, let me attempt each step before revealing it when I request "
        "Socratic mode; diagnose the exact error, explain why it is wrong, then give a targeted "
        "follow-up. Finish with a mixed test, answer key, mastery diagnosis, and next-study plan. "
        "Do not invent assessment weights, citations, or requirements."
    )


def _render_formula(doc, formula: dict, ctx: BuildContext) -> None:
    label = formula.get("name") or "Formula"
    add_equation(doc, str(formula.get("expression", "")), label=label)
    if formula.get("meaning"):
        add_callout(
            doc,
            str(formula["meaning"]),
            label=ctx.L("meaning_when_to_use"),
            kind="key",
            auto_math=True,
        )
    symbols = formula.get("symbols", [])
    if symbols:
        rows = []
        for s in symbols:
            if isinstance(s, dict):
                rows.append([f"${s.get('symbol', '')}$", s.get("meaning", "")])
            elif isinstance(s, (list, tuple)):
                sym = f"${s[0]}$" if len(s) > 0 else ""
                rows.append([sym, s[1] if len(s) > 1 else ""])
            else:
                # bare string like "d = common difference": show it in the meaning column
                rows.append(["", str(s)])
        add_table_with_header(
            doc,
            [ctx.L("symbol"), ctx.L("meaning")],
            rows,
            widths_dxa=[1900, 7460],
        )


def _render_worked_example(doc, example: dict, ctx: BuildContext, *,
                           anchor: str | None = None) -> None:
    """Render a complete worked example in the unified guide or legacy workbook."""
    infer_math = ctx.auto_math and not any(isinstance(step, dict) and step.get('format') == 'code' for step in example.get('steps', []))
    difficulty = str(example.get("difficulty", "")).strip()
    title = str(example.get("title", ctx.L("worked_example")))
    heading = add_example_heading(doc, title, difficulty or ctx.L("worked"), level=3,
                                  labels=ctx.labels)
    if anchor:
        from tools.gen_utils import add_bookmark
        add_bookmark(heading, anchor)
    question = str(example.get("question", "")).strip()
    if question:
        question_paragraph = add_callout(doc, question, label=ctx.L("exam_style_question"), kind="info", auto_math=infer_math)
        question_paragraph.paragraph_format.keep_with_next = True
    cues = example.get("revealing_phrases") or example.get("hidden_cues") or []
    if cues:
        if isinstance(cues, str):
            cues = [cues]
        add_callout(
            doc,
            "; ".join(str(item) for item in cues),
            label=ctx.L("clues_in_wording"),
            kind="note",
            auto_math=infer_math,
        )
    if example.get("exam_plan"):
        add_callout(
            doc,
            str(example["exam_plan"]),
            label=ctx.L("plan_before_writing"),
            kind="exam",
            auto_math=infer_math,
        )
    if example.get("execution_scope"):
        add_callout(doc, str(example["execution_scope"]), label="Execution scope", kind="note", auto_math=False)
    if example.get("knowns"):
        add_label(doc, ctx.L("knowns"), size=10, color="17324D")
        _add_bullets(doc, example["knowns"])
    # All derivation steps render as ONE compact [# | Working | Why] table
    # instead of a shaded equation box plus a colored callout per step.
    steps = example.get("steps", [])
    if steps:
        add_label(doc, ctx.L("worked_solution"), size=10, color="0F766E")
        add_steps_table(doc, steps, labels=ctx.labels)
    # A worked example may carry a figure (e.g. a diagram to read the answer from).
    if example.get("figures") or example.get("figure"):
        figs = example.get("figures") or [example.get("figure")]
        add_figures(doc, figs, base_dirs=ctx.base_dirs, labels=ctx.labels)
    if example.get("calculator"):
        add_callout(
            doc,
            str(example["calculator"]),
            label=ctx.L("calculator_computation"),
            kind="info",
            auto_math=infer_math,
        )
    if example.get("answer"):
        add_callout(
            doc,
            str(example["answer"]),
            label=ctx.L("final_answer"),
            kind="success",
            auto_math=infer_math,
        )
    for field, label in (("answer_explanation", "Why"), ("answer_example", "Example")):
        if example.get(field):
            paragraph = doc.add_paragraph()
            paragraph.add_run(label).bold = True
            paragraph.paragraph_format.keep_with_next = True
            add_readable_paragraphs(doc, str(example[field]), max_chars=500, auto_math=False)
    if example.get("common_mistake"):
        add_callout(doc, str(example["common_mistake"]), label="Common mistake", kind="trap", auto_math=False)
    if example.get("verification"):
        add_callout(
            doc,
            str(example["verification"]),
            label=ctx.L("check_evidence", "Check and evidence"),
            kind="key",
            auto_math=False,
        )
    if example.get("exam_tip"):
        add_callout(
            doc,
            str(example["exam_tip"]),
            label=ctx.L("exam_good_practice"),
            kind="exam",
            auto_math=infer_math,
        )


def _vocab_forms(item: dict) -> str:
    """Compose the word-type-specific grammatical forms into one 'Forms' cell:
    nouns -> plural; verbs -> principal parts (+ aux, separable/reflexive markers);
    adjectives/adverbs -> comparative/superlative; prepositions -> governed case; plus any
    explicit `forms`. Empty when the entry carries no such properties."""
    pos = str(item.get("pos", "")).strip().lower()
    parts: list[str] = []
    if "noun" in pos:
        plural = str(item.get("plural") or "").strip()
        if plural:
            parts.append(f"pl. {plural}")
    if "verb" in pos:
        pp = str(item.get("principal_parts") or "").strip()
        if pp:
            parts.append(pp)
        aux = str(item.get("auxiliary") or "").strip()
        if aux:
            parts.append(f"aux. {aux}")
        flags = []
        if item.get("separable"):
            flags.append("sep.")
        if item.get("reflexive"):
            flags.append("refl.")
        if flags:
            parts.append(", ".join(flags))
    if "adject" in pos or "adverb" in pos:
        comp = str(item.get("comparative") or "").strip()
        sup = str(item.get("superlative") or "").strip()
        if comp or sup:
            parts.append(" / ".join(x for x in (comp, sup) if x))
    if "prepos" in pos:
        case = str(item.get("case") or "").strip()
        if case:
            parts.append(f"+ {case}")
    extra = str(item.get("forms") or "").strip()
    if extra:
        parts.append(extra)
    return "; ".join(parts)


def _vocab_rows(items) -> list[list[str]]:
    """Normalize a vocabulary list into
    [term | meaning | type | gender/article | forms | example] rows. The 'forms' column
    carries the word-type-specific grammatical properties (plural, principal parts,
    comparison, governed case) so a learner sees how to inflect each word."""
    rows = []
    for item in items or []:
        if isinstance(item, (list, tuple)):
            padded = list(item) + [""] * (6 - len(item))
            rows.append([str(x) for x in padded[:6]])
        else:
            rows.append([
                str(item.get("term") or item.get("word") or item.get("source") or ""),
                str(item.get("meaning") or item.get("translation") or item.get("target") or ""),
                str(item.get("pos") or item.get("type") or ""),
                str(item.get("gender") or item.get("article") or ""),
                _vocab_forms(item),
                str(item.get("example") or item.get("example_sentence") or ""),
            ])
    return rows


def _render_language_blocks(doc, section: dict, ctx: BuildContext) -> None:
    """Render language-course content: can-do goals, vocabulary, grammar paradigms,
    dialogues, and pronunciation. No-op for sections without these fields, so it is
    safe to call for every course type."""
    cando = section.get("cando") or section.get("can_do")
    if cando:
        doc.add_heading(ctx.L("cando"), level=3)
        _add_bullets(doc, cando if isinstance(cando, list) else [cando])

    vocab = (section.get("vocabulary_core") or section.get("vocabulary")
             or section.get("vocab"))
    if vocab:
        from tools.german_lexical import is_german, render_table
        if is_german(ctx.meta):
            render_table(doc, vocab, title=ctx.L("vocabulary"), catalogue=getattr(ctx,"lexical_catalogue",None))
        else:
            rows = _vocab_rows(vocab)
            doc.add_heading(ctx.L("vocabulary"), level=3)
            add_table_with_header(doc, [ctx.L("term_source"), ctx.L("term_forms")],
                [[r[0] + "\n" + r[1], " · ".join(x for x in (r[2], r[3], r[4], r[5]) if x)] for r in rows],
                widths_dxa=[3000, 6360], auto_math=False)

    for paradigm in section.get("paradigms", []) or section.get("grammar_paradigms", []):
        title = str(paradigm.get("title") or ctx.L("grammar_paradigm"))
        doc.add_heading(title, level=3)
        if paradigm.get("note"):
            add_callout(doc, str(paradigm["note"]), label=ctx.L("grammar_paradigm"),
                        kind="key", auto_math=True)
        headers = [str(h) for h in paradigm.get("headers", [])]
        prows = paradigm.get("rows", [])
        if headers and prows:
            add_table_with_header(doc, headers, prows,
                                  widths_dxa=_table_widths(len(headers)),
                                  auto_math=False)

    for dialogue in section.get("dialogues", []):
        title = str(dialogue.get("title") or ctx.L("dialogues"))
        doc.add_heading(title, level=3)
        if dialogue.get("context"):
            add_callout(doc, str(dialogue["context"]), label=ctx.L("dialogues"), kind="info")
        turns = dialogue.get("turns") or dialogue.get("lines") or []
        drows = []
        for turn in turns:
            if isinstance(turn, (list, tuple)):
                speaker, line, trans = (list(turn) + ["", "", ""])[:3]
            else:
                speaker = turn.get("speaker", "")
                line = turn.get("line") or turn.get("text") or ""
                trans = turn.get("translation") or turn.get("gloss") or ""
            drows.append([str(speaker), str(line), str(trans)])
        if drows:
            add_table_with_header(
                doc,
                ["", ctx.L("dialogues"), ctx.L("dialogue_translation")],
                drows,
                widths_dxa=[1500, 4130, 3730],
                auto_math=False,
            )

    pron = section.get("pronunciation")
    if pron:
        doc.add_heading(ctx.L("pronunciation"), level=3)
        if isinstance(pron, list):
            _add_bullets(doc, pron)
        else:
            add_readable_paragraphs(doc, str(pron), auto_math=False, max_chars=430)


def _render_program_front_matter(doc, package: dict, ctx: BuildContext) -> None:
    roadmap = package.get("program_roadmap", [])
    if roadmap:
        doc.add_heading("Program Roadmap", level=1)
        rows = [
            [
                phase.get("phase", ""),
                phase.get("duration", phase.get("estimate", "")),
                phase.get("focus", phase.get("outcome", "")),
                phase.get("evidence", phase.get("gate", phase.get("evidence_gate", ""))),
            ]
            for phase in roadmap
        ]
        add_table_with_header(
            doc,
            ["Phase", "Indicative pace", "What you learn", "Evidence gate"],
            rows,
            widths_dxa=[1450, 1450, 3350, 3110],
            auto_math=False,
        )

    study_system = package.get("study_system")
    if study_system:
        doc.add_heading("Learning System", level=1)
        if isinstance(study_system, dict):
            if study_system.get("principle"):
                add_callout(doc, str(study_system["principle"]), label="Operating principle")
            for label, key in (
                ("Weekly cadence", "weekly_cadence"),
                ("Session loop", "session_loop"),
                ("Progress rule", "progress_rule"),
                ("Review system", "review_system"),
            ):
                values = study_system.get(key)
                if values:
                    doc.add_heading(label, level=2)
                    _add_bullets(doc, values if isinstance(values, list) else [values])
        elif isinstance(study_system, list):
            _add_bullets(doc, study_system)
        else:
            doc.add_paragraph(str(study_system))

    ai_policy = package.get("ai_use_policy")
    if ai_policy:
        doc.add_heading("Using AI Without Skipping the Learning", level=1)
        if isinstance(ai_policy, dict):
            if ai_policy.get("principle"):
                add_callout(doc, str(ai_policy["principle"]), label="AI learning contract", kind="key")
            for label, key in (
                ("AI may help with", "allowed"),
                ("You must still do", "learner_must"),
                ("Never accept without checking", "verification"),
            ):
                values = ai_policy.get(key)
                if values:
                    doc.add_heading(label, level=2)
                    _add_bullets(doc, values if isinstance(values, list) else [values])
        elif isinstance(ai_policy, list):
            _add_bullets(doc, ai_policy)
        else:
            doc.add_paragraph(str(ai_policy))


def _render_projects(doc, projects: list, *, heading_level: int = 3) -> None:
    for project in projects or []:
        if isinstance(project, str):
            doc.add_heading("Project", level=heading_level)
            doc.add_paragraph(project)
            continue
        title = str(project.get("title") or "Project")
        doc.add_heading(f"Project - {title}", level=heading_level)
        brief = project.get("brief") or project.get("goal")
        if brief:
            add_callout(doc, str(brief), label="Build", kind="key", auto_math=True)
        for label, key in (
            ("Deliverables", "deliverables"),
            ("Acceptance checks", "acceptance_criteria"),
            ("Knowledge check", "knowledge_checks"),
            ("Anti-shortcut checks", "anti_shortcut_checks"),
            ("Stretch goals", "stretch_goals"),
        ):
            values = project.get(key)
            if values:
                doc.add_heading(label, level=min(heading_level + 1, 4))
                _add_bullets(doc, values if isinstance(values, list) else [values])
        if project.get("ai_policy"):
            add_callout(doc, str(project["ai_policy"]), label="AI use", kind="note")


def _render_knowledge_gate(doc, gate, *, heading_level: int = 3) -> None:
    if not gate:
        return
    doc.add_heading("Knowledge Gate", level=heading_level)
    if isinstance(gate, str):
        add_callout(doc, gate, label="Pass condition", kind="exam")
        return
    if gate.get("pass_rule"):
        add_callout(doc, str(gate["pass_rule"]), label="Pass condition", kind="exam")
    for label, key in (
        ("Do independently", "independent_tasks"),
        ("Explain", "explain"),
        ("Debug or correct", "debug"),
        ("Delayed retention check", "retention"),
    ):
        values = gate.get(key)
        if values:
            doc.add_heading(label, level=min(heading_level + 1, 4))
            _add_bullets(doc, values if isinstance(values, list) else [values])


def _render_section(doc, section: dict, ctx: BuildContext, *,
                    include_recall: bool = True, on_visual=None) -> None:
    number = str(section.get("number", "")).strip()
    title = str(section.get("title", "")).strip()
    add_bookmarked_heading(
        doc,
        f"{number} {title}".strip(),
        level=2,
        anchor=_section_anchor(number),
        band="section",
    )
    add_back_to_contents(doc, ctx.labels)
    priority = section.get("priority")
    rationale = section.get("priority_rationale")
    if priority:
        text = str(priority)
        if rationale:
            text += f" - {rationale}"
        add_callout(
            doc,
            text,
            label=ctx.L("assessment_priority"),
            kind="info",
            auto_math=True,
        )
    from tools.annotated_teaching import render_reading
    def inline(field, index, block):
        if on_visual:
            for visual in section.get('visuals', []):
                if visual.get('placement') == {'field': field, 'after_block': index}:
                    on_visual(visual)
    render_reading(doc, section, 'summary', auto_math=ctx.auto_math, on_block=lambda i,b: inline('summary',i,b))

    if section.get("intuition"):
        add_callout(
            doc,
            str(section["intuition"]),
            label=ctx.L("intuition"),
            kind="key",
            auto_math=ctx.auto_math,
        )
    if section.get("why_it_matters"):
        add_callout(
            doc,
            str(section["why_it_matters"]),
            label=ctx.L("why_it_matters"),
            kind="info",
            auto_math=ctx.auto_math,
        )
    for field in ("explanation", "deep_dive"):
        if section.get(field):
            doc.add_heading(ctx.L("in_depth"), level=3)
            render_reading(doc, section, field, auto_math=ctx.auto_math, on_block=lambda i,b: inline(field,i,b))
    # Section-level figures teach where a diagram IS the content.
    if section.get("figures"):
        add_figures(doc, section["figures"], base_dirs=ctx.base_dirs, labels=ctx.labels)
    if section.get("connections"):
        add_callout(
            doc,
            str(section["connections"]),
            label=ctx.L("connections"),
            kind="note",
            auto_math=True,
        )

    if section.get("recognition"):
        add_callout(
            doc,
            str(section["recognition"]),
            label={"concept":"When this concept helps","language":"Communication goal","programming":"When to use this reasoning"}.get(section.get("teaching_mode"),ctx.L("recognition")),
            kind="key",
            auto_math=True,
        )

    if section.get("method_selection"):
        doc.add_heading({"concept":"How to reason about it","language":"Choose the expression","programming":"Implementation choices"}.get(section.get("teaching_mode"),ctx.L("method_selection")), level=3)
        _add_bullets(doc, section["method_selection"])

    if section.get("considerations"):
        doc.add_heading({"concept":"Conditions and limits","language":"Before you respond","programming":"Before implementing"}.get(section.get("teaching_mode"),ctx.L("before_you_calculate")), level=3)
        for consideration in section["considerations"]:
            add_callout(
                doc,
                str(consideration),
                label=ctx.L("check_first"),
                kind="note",
                auto_math=True,
            )

    _render_language_blocks(doc, section, ctx)

    definitions = section.get("definitions", [])
    if definitions:
        doc.add_heading(ctx.L("core_definitions"), level=3)
        for item in definitions:
            term, definition = _term_and_definition(item)
            add_definition_box(doc, str(term), str(definition), auto_math=ctx.auto_math)

    key_points = section.get("key_points", [])
    if key_points:
        doc.add_heading(ctx.L("what_you_need_to_know"), level=3)
        _add_bullets(doc, key_points)

    for comparison in section.get("comparisons", []):
        doc.add_heading(str(comparison.get("title", "Comparison")), level=3)
        headers = [str(x) for x in comparison.get("headers", [])]
        rows = comparison.get("rows", [])
        if headers:
            add_table_with_header(doc, headers, rows, widths_dxa=_table_widths(len(headers)))

    formulas = section.get("formulas", [])
    if formulas:
        doc.add_heading(ctx.L("formula_and_notation"), level=3)
        for formula in formulas:
            _render_formula(doc, formula, ctx)

    procedure = section.get("procedure", [])
    if procedure:
        doc.add_heading(ctx.L("exam_sheet_procedure"), level=3)
        rows = []
        for idx, item in enumerate(procedure, start=1):
            if isinstance(item, str):
                rows.append([idx, item, ""])
            else:
                rows.append([
                    item.get("step", idx),
                    item.get("action", ""),
                    item.get("write", ""),
                ])
        add_table_with_header(
            doc,
            [ctx.L("proc_step"), ctx.L("proc_action"), ctx.L("proc_write")],
            rows,
            widths_dxa=[900, 3500, 4960],
        )

    examples = section.get("worked_examples", [])
    if examples:
        number = str(section.get("number", "")).strip()
        rows = []
        for idx, example in enumerate(examples, start=1):
            title = str(example.get("title", f"{ctx.L('example')} {idx}"))
            level = ctx.L(_example_difficulty(example), _example_difficulty(example).title())
            answer = _example_answer_summary(example)
            rows.append([title, level, answer])
        add_worked_example_index(doc, rows, workbook_name=WORKBOOK_NAME,
                                 section_label=number, labels=ctx.labels)

    _render_projects(doc, section.get("projects", []))
    _render_knowledge_gate(doc, section.get("knowledge_gate"))

    misconceptions = section.get("misconceptions", [])
    if misconceptions:
        doc.add_heading(ctx.L("common_misconceptions"), level=3)
        if isinstance(misconceptions, (str, dict)):
            misconceptions = [misconceptions]
        for item in misconceptions:
            if isinstance(item, str):
                text = item
            else:
                text = str(item.get("misconception") or item.get("mistake", ""))
                correction = item.get("correction") or item.get("reality") or item.get("avoid")
                if correction:
                    text += f" {ctx.L('in_fact')}: {correction}"
            add_callout(doc, text, label=ctx.L("misconception"), kind="note", auto_math=True)

    traps = section.get("traps", [])
    if traps:
        doc.add_heading(ctx.L("lose_marks_alerts"), level=3)
        for trap in traps:
            if isinstance(trap, str):
                text = trap
            else:
                text = str(trap.get("mistake", ""))
                if trap.get("avoid"):
                    text += f" {ctx.L('how_to_avoid')}: {trap['avoid']}"
            add_callout(doc, text, label=ctx.L("watch_out"), kind="trap", auto_math=True)

    if section.get("exam_notes"):
        doc.add_heading(ctx.L("exam_sheet_checklist"), level=3)
        for note in section["exam_notes"]:
            add_callout(
                doc,
                str(note),
                label=ctx.L("good_practice"),
                kind="exam",
                auto_math=True,
            )

    if include_recall and section.get("recall_questions"):
        doc.add_heading(ctx.L("quick_retrieval_check"), level=3)
        for item in section["recall_questions"]:
            question, _, _ = _as_qa(item)
            if question:
                p = doc.add_paragraph(style="List Number")
                add_rich_text(p, question, auto_math=ctx.auto_math)
    add_source_note(doc, section.get("source_refs", []), label=ctx.L("sources"))


def _has_worked_examples(package: dict) -> bool:
    for unit in package.get("units", []):
        for section in unit.get("sections", []):
            if section.get("worked_examples"):
                return True
    return False


def _has_workbook_content(package: dict) -> bool:
    """The workbook is worth emitting when a section has worked examples OR unsolved
    practice problems (the workbook renders both). Used for the auto-skip decision so
    a course with practice drills but no full worked examples still gets its workbook."""
    for unit in package.get("units", []):
        for section in unit.get("sections", []):
            if (section.get("worked_examples") or section.get("practice_problems")
                    or section.get("projects")):
                return True
    return False


def build_legacy_study_guide(package: dict, ctx: BuildContext | None = None) -> Document:
    meta = package["meta"]
    ctx = ctx or BuildContext(package)
    doc = Document()
    has_examples = _has_worked_examples(package)
    whats_inside = (
        meta.get("study_guide_intro")
        or ("Teaching, formulas, and exam-sheet procedures in official coursebook order. "
            f"Full step-by-step worked solutions live in {WORKBOOK_NAME}; each section here "
            "lists its examples and links across."
            if has_examples else
            "Teaching in official coursebook order, definitions, comparisons, exam priorities, "
            "and section self-tests.")
    )
    style_document(
        doc,
        meta["course_name"],
        ctx.L("subtitle_study_guide"),
        course_code=meta["course_code"],
        institution=ctx.institution,
        source_note=_source_note(meta),
        kicker=ctx.L("kicker_study_pack"),
        whats_inside=whats_inside,
        labels=ctx.labels,
    )
    apply_compact_density(doc)
    unit_word = ctx.L("unit")
    add_contents_page(
        doc,
        [
            (
                f"{unit_word} {unit.get('number', '')} - {unit.get('title', '')}",
                _unit_anchor(str(unit.get("number", ""))),
                [
                    (
                        f"{section.get('number', '')} {section.get('title', '')}",
                        _section_anchor(str(section.get("number", ""))),
                    )
                    for section in unit.get("sections", [])
                ],
            )
            for unit in package["units"]
        ],
        labels=ctx.labels,
    )
    doc.add_heading(ctx.L("how_to_use_guide"), level=1)
    doc.add_paragraph(str(package.get("how_to_use", "")))
    add_callout(
        doc,
        meta.get("source_policy_note") or ctx.L("source_policy_body"),
        label=ctx.L("source_policy"),
    )
    _render_program_front_matter(doc, package, ctx)
    add_horizontal_line(doc)

    for unit_index, unit in enumerate(package["units"]):
        number = str(unit.get("number", ""))
        heading = add_bookmarked_heading(
            doc,
            f"{unit_word} {number} - {unit.get('title', '')}",
            level=1,
            anchor=_unit_anchor(number),
            band="unit",
        )
        if unit_index:
            heading.paragraph_format.page_break_before = True
        add_back_to_contents(doc, ctx.labels)
        add_prompt_box(
            doc,
            _unit_tutor_prompt(meta, unit),
            unit_label=f"{unit_word} {number}",
            labels=ctx.labels,
        )
        if unit.get("exam_priority"):
            text = str(unit["exam_priority"])
            if unit.get("priority_rationale"):
                text += f" - {unit['priority_rationale']}"
            add_callout(doc, text, label=ctx.L("unit_priority"), auto_math=True)
        if unit.get("objectives"):
            doc.add_heading(ctx.L("learning_objectives"), level=2)
            _add_bullets(doc, unit["objectives"])
        for section in unit.get("sections", []):
            _render_section(doc, section, ctx)
        if unit.get("unit_self_test"):
            doc.add_heading(f"{unit_word} {number} {ctx.L('self_test_suffix')}", level=2)
            for item in unit["unit_self_test"]:
                question, _, _ = _as_qa(item)
                if question:
                    p = doc.add_paragraph(style="List Number")
                    add_rich_text(p, question, auto_math=True)

    glossary = package.get("glossary", [])
    if glossary:
        heading = doc.add_heading(ctx.L("glossary"), level=1)
        heading.paragraph_format.page_break_before = True
        rows = [list(_term_and_definition(item)) for item in glossary]
        add_table_with_header(doc, [ctx.L("term"), ctx.L("definition")], rows,
                              widths_dxa=[2500, 6860])

    assessment = package.get("assessment", {})
    if assessment.get("where_marks_are") or assessment.get("rapid_recall"):
        heading = doc.add_heading(ctx.L("assessment_focus_recall"), level=1)
        heading.paragraph_format.page_break_before = True
        if assessment.get("where_marks_are"):
            doc.add_heading(ctx.L("evidence_priority_areas"), level=2)
            _add_bullets(doc, assessment["where_marks_are"])
        if assessment.get("rapid_recall"):
            doc.add_heading(ctx.L("rapid_recall"), level=2)
            _add_bullets(doc, assessment["rapid_recall"])
    return doc


def _render_practice_problems(doc, problems: list, section_number: str,
                              ctx: BuildContext) -> None:
    """Unsolved drills for active recall; answers/hints kept collapsed at the end."""
    if not problems:
        return
    doc.add_heading(ctx.L("practice_problems"), level=4)
    answers = []
    for idx, problem in enumerate(problems, start=1):
        if isinstance(problem, str):
            prompt, hint, answer, difficulty = problem, "", "", ""
        else:
            prompt = str(problem.get("problem", ""))
            hint = str(problem.get("hint", ""))
            answer = str(problem.get("answer", ""))
            difficulty = str(problem.get("difficulty", ""))
        label = f"P{section_number}.{idx}"
        if difficulty:
            label += f" ({ctx.L(difficulty.strip().lower(), difficulty.title())})"
        p = doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        run = p.add_run(f"{label}: ")
        run.bold = True
        add_rich_text(p, prompt, auto_math=True)
        if hint:
            add_callout(doc, hint, label=ctx.L("hint"), kind="note", auto_math=True)
        answers.append((label, answer))
    if any(answer for _, answer in answers):
        doc.add_heading(ctx.L("practice_answers"), level=4)
        for label, answer in answers:
            if answer:
                add_callout(doc, answer, label=label, kind="success", auto_math=True)


def build_workbook(package: dict, ctx: BuildContext | None = None) -> Document:
    """Worked Examples workbook: every full step-by-step solution plus practice drills.

    The Study Guide keeps teaching + a compact index; this document is the solution
    catalogue, rendered with the compact marking-scheme step tables."""
    meta = package["meta"]
    ctx = ctx or BuildContext(package)
    doc = Document()
    unit_word = ctx.L("unit")
    style_document(
        doc,
        meta["course_name"],
        ctx.L("subtitle_workbook"),
        course_code=meta["course_code"],
        institution=ctx.institution,
        source_note=_source_note(meta),
        kicker=ctx.L("kicker_workbook"),
        whats_inside=(
            "Every easy, medium, and hard worked example in full, using compact "
            "marking-scheme step tables, plus unsolved practice problems with answers. "
            "Pairs with the Study Guide's teaching in official coursebook order."
        ),
        labels=ctx.labels,
    )
    apply_compact_density(doc)
    add_contents_page(
        doc,
        [
            (
                f"{unit_word} {unit.get('number', '')} - {unit.get('title', '')}",
                _unit_anchor(str(unit.get("number", ""))),
                [
                    (
                        f"{section.get('number', '')} {section.get('title', '')}",
                        _section_anchor(str(section.get("number", ""))),
                    )
                    for section in unit.get("sections", [])
                    if (section.get("worked_examples") or section.get("practice_problems")
                        or section.get("projects"))
                ],
            )
            for unit in package["units"]
            if any(
                s.get("worked_examples") or s.get("practice_problems") or s.get("projects")
                for s in unit.get("sections", [])
            )
        ],
        page_break_after=False,
        labels=ctx.labels,
    )
    doc.add_heading(ctx.L("how_to_use_workbook"), level=1)
    doc.add_paragraph(ctx.L("workbook_how_to_body"))
    add_callout(
        doc,
        ctx.L("workbook_best_use_body"),
        label=ctx.L("best_use"),
        kind="exam",
    )

    difficulty_order = {"easy": 0, "medium": 1, "hard": 2, "worked": 3}
    for unit_index, unit in enumerate(package["units"]):
        number = str(unit.get("number", ""))
        sections_with_content = [
            s for s in unit.get("sections", [])
            if s.get("worked_examples") or s.get("practice_problems") or s.get("projects")
        ]
        if not sections_with_content:
            continue
        heading = add_bookmarked_heading(
            doc,
            f"{unit_word} {number} - {unit.get('title', '')}",
            level=1,
            anchor=_unit_anchor(number),
            band="unit",
        )
        heading.paragraph_format.page_break_before = True
        add_back_to_contents(doc, ctx.labels)
        for section in sections_with_content:
            sec_no = str(section.get("number", "")).strip()
            add_bookmarked_heading(
                doc,
                f"{sec_no} {section.get('title', '')}".strip(),
                level=2,
                anchor=_section_anchor(sec_no),
                band="section",
            )
            add_back_to_contents(doc, ctx.labels)
            examples = list(section.get("worked_examples", []))
            examples_sorted = sorted(
                enumerate(examples, start=1),
                key=lambda pair: difficulty_order.get(_example_difficulty(pair[1]), 3),
            )
            for idx, example in examples_sorted:
                anchor = _example_id(sec_no, idx, example)
                _render_worked_example(doc, example, ctx, anchor=anchor)
            _render_practice_problems(doc, section.get("practice_problems", []), sec_no, ctx)
            _render_projects(doc, section.get("projects", []), heading_level=3)
    return doc


def build_revision_companion(package: dict, ctx: BuildContext | None = None) -> Document:
    meta = package["meta"]
    ctx = ctx or BuildContext(package)
    doc = Document()
    unit_word = ctx.L("unit")
    style_document(
        doc,
        meta["course_name"],
        ctx.L("subtitle_revision"),
        course_code=meta["course_code"],
        institution=ctx.institution,
        source_note=_source_note(meta),
        kicker=ctx.L("kicker_study_pack"),
        labels=ctx.labels,
    )
    _apply_companion_compactness(doc)
    add_contents_page(
        doc,
        [
            (
                f"{unit_word} {unit.get('number', '')} - {unit.get('title', '')}",
                _unit_anchor(str(unit.get("number", ""))),
                [
                    (
                        f"{section.get('number', '')} {section.get('title', '')}",
                        _section_anchor(str(section.get("number", ""))),
                    )
                    for section in unit.get("sections", [])
                ],
            )
            for unit in package["units"]
        ],
        page_break_after=False,
        labels=ctx.labels,
    )
    doc.add_heading(ctx.L("how_to_use_companion"), level=1)
    doc.add_paragraph(ctx.L("revision_how_to_body"))
    add_callout(doc, ctx.L("confidence_scale"), label=ctx.L("confidence_scale_label"))

    for unit in package["units"]:
        number = str(unit.get("number", ""))
        heading = add_bookmarked_heading(
            doc,
            f"{unit_word} {number} - {unit.get('title', '')}",
            level=1,
            anchor=_unit_anchor(number),
            band="unit",
        )
        heading.paragraph_format.page_break_before = True
        add_back_to_contents(doc, ctx.labels)
        for section in unit.get("sections", []):
            add_bookmarked_heading(
                doc,
                f"{section.get('number', '')} {section.get('title', '')}".strip(),
                level=2,
                anchor=_section_anchor(str(section.get("number", ""))),
                band="section",
            )
            add_back_to_contents(doc, ctx.labels)
            questions = list(section.get("recall_questions", []))
            for formula in section.get("formulas", []):
                questions.append({
                    "question": f"{ctx.L('state_formula')}: {formula.get('name', 'formula')}.",
                    "answer": (
                        f"${formula.get('expression', '')}$ - "
                        f"{formula.get('meaning', '')}"
                    ),
                    "type": "formula",
                })
            for idx, item in enumerate(questions, start=1):
                question, answer, qtype = _as_qa(item)
                doc.add_heading(f"Q{idx} - {qtype.replace('_', ' ').title()}", level=3)
                question_p = doc.add_paragraph()
                add_rich_text(question_p, question, auto_math=True)
                question_p.paragraph_format.keep_with_next = True
                if answer:
                    add_callout(doc, answer, label=ctx.L("answer"), auto_math=True)
            for trap in section.get("traps", []):
                text = trap if isinstance(trap, str) else trap.get("mistake", "")
                avoid = "" if isinstance(trap, str) else trap.get("avoid", "")
                if text:
                    if doc.paragraphs:
                        doc.paragraphs[-1].paragraph_format.keep_with_next = True
                    add_callout(
                        doc,
                        f"{text} {avoid}".strip(),
                        label=ctx.L("trap_check"),
                        kind="trap",
                        auto_math=True,
                    )
            _render_knowledge_gate(doc, section.get("knowledge_gate"), heading_level=3)
        if unit.get("unit_self_test"):
            doc.add_heading(ctx.L("mixed_unit_check"), level=2)
            for idx, item in enumerate(unit["unit_self_test"], start=1):
                question, answer, qtype = _as_qa(item)
                doc.add_heading(f"U{number}.{idx} - {qtype.replace('_', ' ').title()}", level=3)
                question_p = doc.add_paragraph()
                add_rich_text(question_p, question, auto_math=True)
                question_p.paragraph_format.keep_with_next = True
                add_callout(doc, answer, label=ctx.L("model_answer"), auto_math=True)
    return doc


def build_assessment_companion(package: dict, ctx: BuildContext | None = None) -> Document:
    meta = package["meta"]
    ctx = ctx or BuildContext(package)
    assessment = package.get("assessment", {})
    doc = Document()
    style_document(
        doc,
        meta["course_name"],
        ctx.L("subtitle_assessment"),
        course_code=meta["course_code"],
        institution=ctx.institution,
        source_note=_source_note(meta),
        kicker=ctx.L("kicker_study_pack"),
        labels=ctx.labels,
    )
    _apply_companion_compactness(doc)
    index_children = []
    if assessment.get("signals"):
        index_children.append((ctx.L("official_signals"), "assessment_signals"))
    if assessment.get("task_types"):
        index_children.append((ctx.L("task_types"), "assessment_task_types"))
    if assessment.get("where_marks_are"):
        index_children.append((ctx.L("where_to_focus"), "assessment_focus"))
    if assessment.get("question_styles"):
        index_children.append((ctx.L("practice_formats"), "assessment_formats"))
    if assessment.get("confused_pairs"):
        index_children.append((ctx.L("commonly_confused"), "assessment_confusions"))
    if assessment.get("checklist"):
        index_children.append((ctx.L("final_checklist"), "assessment_checklist"))
    if assessment.get("rapid_recall"):
        index_children.append((ctx.L("rapid_recall"), "assessment_recall"))
    add_contents_page(
        doc,
        [
            (ctx.L("assessment_preparation"), "assessment_preparation", index_children)
        ],
        page_break_after=False,
        labels=ctx.labels,
    )
    assessment_type = str(meta.get("assessment_type", "assessment")).replace("_", " ").title()
    add_bookmarked_heading(
        doc,
        f"{assessment_type} {ctx.L('assessment_preparation')}",
        level=1,
        anchor="assessment_preparation",
        band="unit",
    )
    add_back_to_contents(doc, ctx.labels)
    overview = assessment.get("overview") or ctx.L("assessment_overview_body")
    doc.add_paragraph(str(overview))
    if assessment.get("signals"):
        add_bookmarked_heading(doc, ctx.L("official_signals"), level=2,
                               anchor="assessment_signals", band="section")
        _add_bullets(doc, assessment["signals"], keep_group=True)
    if assessment.get("task_types"):
        add_bookmarked_heading(doc, ctx.L("task_types"), level=2,
                               anchor="assessment_task_types", band="section")
        _add_bullets(doc, assessment["task_types"], keep_group=True)
    if assessment.get("where_marks_are"):
        add_bookmarked_heading(doc, ctx.L("where_to_focus"), level=2,
                               anchor="assessment_focus", band="section")
        _add_bullets(doc, assessment["where_marks_are"], keep_group=True)
    if assessment.get("question_styles"):
        add_bookmarked_heading(doc, ctx.L("practice_formats"), level=2,
                               anchor="assessment_formats", band="section")
        _add_bullets(doc, assessment["question_styles"], keep_group=True)

    pairs = assessment.get("confused_pairs", [])
    if pairs:
        add_bookmarked_heading(doc, ctx.L("commonly_confused"), level=2,
                               anchor="assessment_confusions", band="section")
        rows = []
        for item in pairs:
            if isinstance(item, dict):
                rows.append([item.get("a", ""), item.get("b", ""), item.get("difference", "")])
            elif isinstance(item, (list, tuple)):
                rows.append(list(item[:3]))
            else:
                rows.append([str(item), "", ""])
        add_table_with_header(
            doc,
            [ctx.L("concept_a"), ctx.L("concept_b"), ctx.L("decision_rule")],
            rows,
            widths_dxa=[2200, 2200, 4960],
        )

    rubric = assessment.get("rubric", [])
    if rubric:
        doc.add_heading(ctx.L("rubric_self_review"), level=2)
        rows = []
        for item in rubric:
            if isinstance(item, dict):
                rows.append([
                    item.get("criterion", ""),
                    item.get("weight", ""),
                    item.get("excellent", ""),
                    item.get("check", ""),
                ])
            elif isinstance(item, (list, tuple)):
                rows.append(list(item))  # add_table_with_header pads/truncates to width
            else:
                rows.append([str(item), "", "", ""])
        add_table_with_header(
            doc,
            [ctx.L("criterion"), ctx.L("weight"), ctx.L("excellent_work"), ctx.L("final_check")],
            rows,
            widths_dxa=[1700, 1000, 3830, 2830],
        )
    if assessment.get("checklist"):
        add_bookmarked_heading(doc, ctx.L("final_checklist"), level=2,
                               anchor="assessment_checklist", band="section")
        _add_bullets(doc, assessment["checklist"], keep_group=True)
    if assessment.get("rapid_recall"):
        add_bookmarked_heading(doc, ctx.L("rapid_recall"), level=2,
                               anchor="assessment_recall", band="section")
        _add_bullets(doc, assessment["rapid_recall"], keep_group=True)
    return doc


def build_study_guide(package: dict, ctx: BuildContext | None = None) -> Document:
    from tools.unified_study_guide import build_unified_guide
    return build_unified_guide(package, ctx)


def load_package(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}") from exc


# ------------------------------------------------------------------ HTML guide (default learner output)
# One offline Study_Guide.html per contract (tools/guide_html), written only after the atom-ID
# coverage gate (tools/guide_coverage.py) proves every learner atom reached it.  Stdlib only:
# no build_doctor gate, no matplotlib.  The DOCX builders above stay as the export format.

FORMATS = ("docx", "html")
#: App courses whose guide comes from a programme contract rather than the ``input/<slug>`` their
#: catalog ``source_folder`` names (``knowledge/...``).  Also used by build_learning_extensions.
PROGRAM_SLUGS = {"german": "german_a1_b2_researched", "python": "python_zero_to_ml_ai",
                 "german-c1": "german_b2_c1", "spanish": "spanish_a1_b2"}
PUBLISHED_FILES = ("Study_Guide.html", "learner_view.json", "coverage.json")
_COURSE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def app_course_id(slug: str, root: Path = ROOT) -> str:
    """The learning-hub course id this contract's guide is published under (F5); else the slug."""
    for course_id, program in PROGRAM_SLUGS.items():
        if program == slug:
            return course_id
    try:
        catalog = json.loads((root / "knowledge" / "learning-hub" / "catalog.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        catalog = {}
    for row in catalog.get("courses", []) if isinstance(catalog, dict) else []:
        if isinstance(row, dict) and row.get("source_folder") == f"input/{slug}" and isinstance(row.get("id"), str):
            return row["id"]
    return slug


def default_data_root(root: Path = ROOT) -> Path | None:
    """``<learning-hub>/data`` (the app's storage) when this protocol is the copy bundled in the app."""
    app = Path(root).resolve().parent
    return app / "data" if (app / "app.json").is_file() else None


def _write_atomic(path: Path, text: str) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".building")
    data = text.encode("utf-8")
    temporary.write_bytes(data)
    temporary.replace(path)
    return len(data)


def _write_report(path: Path, data) -> int:
    return _write_atomic(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def coverage_line(report: dict) -> str:
    c = report.get("contract") or {}
    return (f"atoms={report['atoms']} rendered={report['rendered']} missing={report['missing']} "
            f"mismatched={report['mismatched']} unaccounted={c.get('unaccounted_count', 0)} "
            f"changed={c.get('changed_count', 0)} external_refs={report['offline']['external_references']} "
            f"visuals_missing={len(report.get('visuals_missing') or [])} "
            + ("COVERAGE OK" if report["ok"] else "COVERAGE FAILED"))


def build_html_guide(package: dict, output_dir: Path, *, course_type: str | None = None) -> dict:
    """Render, gate and write the offline HTML guide; nothing is replaced unless every gate passes.

    Writes ``Study_Guide.html`` and ``assets/{learner_view.json, coverage.json}``.  A language
    programme with several CEFR levels also gets ``levels/`` (``index.html`` + one file per level,
    each gated against its part contract).  Returns ``{"ok", "files", "coverage", "levels"}``."""
    from tools import guide_coverage
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import render_guide

    output_dir = Path(output_dir)
    assets = output_dir / "assets"
    view = learner_view(package, course_type=course_type)
    page = render_guide(view)
    coverage = guide_coverage.check(view, page, contract=package)
    _write_report(assets / "coverage.json", coverage)
    result = {"ok": coverage["ok"], "files": [], "coverage": coverage_line(coverage), "levels": None}
    staged = None
    if coverage["ok"]:
        staged, result["levels"] = _build_levels(package, output_dir, course_type=course_type)
        result["ok"] = result["levels"] is None or result["levels"]["ok"]
    if not result["ok"]:
        if staged is not None:
            shutil.rmtree(staged, ignore_errors=True)
        return result
    for name, text in (("Study_Guide.html", page), ("assets/learner_view.json",
                                                    json.dumps(view, ensure_ascii=False, separators=(",", ":")))):
        result["files"].append({"path": name, "bytes": _write_atomic(output_dir / name, text)})
    if staged is not None:
        final = output_dir / "levels"
        if final.exists():
            shutil.rmtree(final)
        staged.replace(final)
        for row in result["levels"]["files"]:
            result["files"].append({"path": "levels/" + row["html"], "bytes": row["bytes"]})
    return result


def _build_levels(package: dict, output_dir: Path, *, course_type: str | None = None):
    """(staging dir, report) for a multi-level language programme, else (None, None)."""
    from tools import guide_coverage
    from tools.guide_html.kinds import levels
    from tools.guide_html.learner_view import learner_view

    if (course_type or (package.get("meta") or {}).get("course_type")) != "language" \
            or len(levels.program_levels(package)) < 2:
        return None, None
    staged = output_dir / "levels.building"
    if staged.exists():
        shutil.rmtree(staged)
    manifest = levels.render_program(package, staged, course_type=course_type)
    split = manifest["split"]
    report = {"ok": bool(split["ok"]), "split": {k: split[k] for k in ("text_leaves", "covered", "missing",
                                                                     "changed", "in_several_files")},
              "files": []}
    for row in manifest["files"]:
        html_path, contract_path = Path(row["html"]), Path(row["contract"])
        part = json.loads(contract_path.read_text(encoding="utf-8"))
        gate = guide_coverage.check(learner_view(part, course_type=course_type),
                                    html_path.read_text(encoding="utf-8"), contract=part)
        _write_report(staged / f"{row['name']}.coverage.json", gate)
        report["files"].append({"name": row["name"], "html": html_path.name, "bytes": row["bytes"],
                                "coverage": coverage_line(gate)})
        report["ok"] = report["ok"] and gate["ok"]
    for row in manifest["files"]:             # paths relative to levels/, so they survive the move
        row["html"], row["contract"] = Path(row["html"]).name, Path(row["contract"]).name
    _write_report(staged / "levels.json", manifest)
    return staged, report


def publish_html_guide(output_dir: Path, data_root: Path, course_id: str) -> Path:
    """Copy a gated build to ``<data_root>/guides/<course_id>/`` (F5), replacing that folder whole.

    Layout: ``Study_Guide.html``, ``learner_view.json``, ``coverage.json``; a split programme adds
    ``index.html`` and ``<LEVEL>.html`` beside them (their links are sibling-relative)."""
    if not _COURSE_ID.fullmatch(course_id or ""):
        raise ValueError(f"Not a safe course id: {course_id!r}")
    output_dir = Path(output_dir)
    coverage = json.loads((output_dir / "assets" / "coverage.json").read_text(encoding="utf-8"))
    if coverage.get("ok") is not True or not (output_dir / "Study_Guide.html").is_file():
        raise SystemExit("Refusing to publish: the HTML guide has not passed its coverage gate.")
    sources = [output_dir / "Study_Guide.html", output_dir / "assets" / "learner_view.json",
               output_dir / "assets" / "coverage.json"]
    sources += sorted((output_dir / "levels").glob("*.html")) if (output_dir / "levels").is_dir() else []
    guides = Path(data_root) / "guides"
    target = guides / course_id
    staging, previous = guides / (course_id + ".publishing"), guides / (course_id + ".previous")
    for stale in (staging, previous):
        if stale.exists():
            shutil.rmtree(stale)
    staging.mkdir(parents=True)
    for source in sources:
        shutil.copyfile(source, staging / source.name)
    if target.exists():
        target.replace(previous)
    staging.replace(target)
    if previous.exists():
        shutil.rmtree(previous)
    return target


def validate_for_html(package: dict, **kwargs) -> dict:
    """The contract validator, or a recorded ``not run`` when its DOCX-visual checks cannot import here.

    The unified-visual checks import matplotlib (``visual_assets``); the HTML guide needs none of
    it, so a missing third-party module is reported instead of stopping the build."""
    try:
        return validate(package, portable_visuals=True, **kwargs)
    except ModuleNotFoundError as exc:
        if (exc.name or "tools").split(".")[0] == "tools":
            raise
        return {"valid": None, "not_run": f"{exc.name} is not installed (contract validation needs the "
                                          "locked toolchain); the coverage gate still ran", "errors": []}


def html_main(package: dict, *, slug: str, content_path: Path, course_dir: Path, manifest_path,
              output_dir: Path, base_dirs, publish: bool = False, data_root=None,
              course_id: str | None = None) -> int:
    """``--format html``: validate (when possible), render + gate, report, optionally publish."""
    report = validate_for_html(package, course_dir=course_dir, manifest_path=manifest_path,
                               figure_base_dirs=base_dirs)
    if report.get("valid") is False:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        raise SystemExit("Study package validation failed; HTML generation stopped.")
    if report.get("not_run"):
        print("Validation not run: " + report["not_run"])
    output_dir = Path(output_dir)
    result = build_html_guide(package, output_dir)
    print(result["coverage"])
    for row in (result["levels"] or {}).get("files", []):
        print(f"  level {row['name']}: {row['coverage']}")
    published = None
    if result["ok"]:
        for row in result["files"]:
            print(f"Generated {output_dir / row['path']}")
        if publish:
            root = data_root or default_data_root()
            if root is None:
                raise SystemExit("--publish needs --data-root: this protocol is not bundled in learning-hub.")
            published = publish_html_guide(output_dir, Path(root), course_id or app_course_id(slug))
            print(f"Published {published}")
    _write_report(output_dir / "assets" / "html_build_report.json", {
        "generated_at": datetime.now(timezone.utc).isoformat(), "course_slug": slug, "format": "html",
        "ok": result["ok"], "content": Path(content_path).name,
        "validation": {"valid": report.get("valid"), "not_run": report.get("not_run"),
                       "errors": len(report.get("errors") or [])},
        "coverage": result["coverage"], "levels": result["levels"], "files": result["files"],
        "published": str(published) if published else None,
    })
    return 0 if result["ok"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug", nargs="?")
    parser.add_argument("doc_types", nargs="*", choices=DOC_TYPES)
    parser.add_argument("--content", type=Path, help="Path to study_package.json")
    parser.add_argument("--manifest", type=Path, help="Path to intake manifest.json")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--format", choices=FORMATS, default="docx",
                        help="docx (this script's default, for existing callers) or html: one offline "
                             "Study_Guide.html gated by tools/guide_coverage.py (`aion course build` default)")
    parser.add_argument("--publish", action="store_true",
                        help="html only: copy the gated guide into <app data>/guides/<course_id>/")
    parser.add_argument("--data-root", type=Path,
                        help="html --publish: the app data folder (default: the bundling learning-hub's data/)")
    args = parser.parse_args()
    if args.format == "docx":
        from tools.build_doctor import require
        require()
        if args.publish or args.data_root:
            parser.error("--publish and --data-root apply to --format html only")
    elif args.doc_types:
        parser.error("doc types name DOCX documents; pass --format docx to build them")

    if args.list:
        print("\n".join(list_available_courses()))
        return 0
    if not args.course_slug:
        parser.error("course_slug is required unless --list is used")
    course_dir = Path(get_course_path(args.course_slug))
    if not course_dir.is_dir():
        raise SystemExit(f"Course not found: {course_dir}")
    content_path = args.content or course_dir / "study_package.json"
    if not content_path.is_file():
        raise SystemExit(
            f"Missing {content_path}. Run course_intake.py, have a frontier model create "
            "study_package.json from the official sources, validate it, then render."
        )
    manifest_path = args.manifest
    if manifest_path is None:
        candidate = Path(get_assets_dir(args.course_slug)) / "intake" / "manifest.json"
        manifest_path = candidate if candidate.is_file() else None
    package = load_package(content_path)
    output_dir = args.output_dir or Path(get_output_dir(args.course_slug))
    output_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = output_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    # Figures may be referenced relative to the course input folder or to the output
    # assets/ folder (e.g. assets/figures/*.png); search both.
    base_dirs = [course_dir, output_dir, assets_dir, assets_dir / "figures",
                 course_dir / "figures"]
    if args.format == "html":
        return html_main(package, slug=args.course_slug, content_path=content_path, course_dir=course_dir,
                         manifest_path=manifest_path, output_dir=output_dir, base_dirs=base_dirs,
                         publish=args.publish, data_root=args.data_root)
    report = validate(package, course_dir=course_dir, manifest_path=manifest_path,
                      figure_base_dirs=base_dirs)
    if not report["valid"]:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        raise SystemExit("Study package validation failed; DOCX generation stopped.")

    ctx = BuildContext(package, base_dirs=base_dirs)
    requested = args.doc_types or ["study_guide"]
    # Route by content: only emit the Worked Examples workbook when the contract
    # actually contains worked examples (procedural/hybrid courses). Conceptual
    # courses with no examples skip it unless the user asked for it explicitly.
    if "workbook" in requested and not args.doc_types and not _has_workbook_content(package):
        requested = [d for d in requested if d != "workbook"]
    builders = {
        "study_guide": ("Study_Guide.docx", build_study_guide),
        "workbook": (WORKBOOK_NAME, build_workbook),
        "revision": ("Revision_Companion.docx", build_revision_companion),
        "assessment": ("Assessment_Companion.docx", build_assessment_companion),
    }
    package_root = Path(__file__).resolve().parents[1]

    def portable_report_path(value):
        if value is None:
            return None
        resolved = Path(value).resolve()
        for base in (package_root, output_dir.resolve()):
            try:
                return resolved.relative_to(base).as_posix()
            except ValueError:
                continue
        return resolved.name

    generated = []
    for doc_type in requested:
        filename, builder = builders[doc_type]
        path = output_dir / filename
        if doc_type == 'study_guide':
            from tools.guide_progress import protect_existing
            protect_existing(path)
        temporary = path.with_name(path.stem + ".building.docx")
        builder(package, ctx).save(temporary)
        from tools.reproducible_build import normalize_docx
        normalize_docx(temporary)
        if path.exists():
            archive = assets_dir / "previous_builds" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            archive.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, archive / path.name)
        temporary.replace(path)
        generated.append({"type": doc_type, "path": portable_report_path(path), "bytes": path.stat().st_size})
        print(f"Generated {path}")
    if requested == ["study_guide"]:
        legacy_names = ("Worked_Examples.docx", "Revision_Companion.docx", "Assessment_Companion.docx", "generation_report.md")
        old_files = [output_dir / name for name in legacy_names if (output_dir / name).is_file()]
        if old_files:
            archive = assets_dir / "previous_builds" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            archive.mkdir(parents=True, exist_ok=True)
            for old in old_files:
                shutil.move(str(old), str(archive / old.name))
    from tools.reproducible_build import environment
    (assets_dir / "build_environment.json").write_text(json.dumps(environment(package_root), indent=2)+"\n")
    build_report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "course_slug": args.course_slug,
        "content": portable_report_path(content_path),
        "manifest": portable_report_path(manifest_path),
        "validation": report,
        "files": generated,
    }
    (assets_dir / "build_report.json").write_text(
        json.dumps(build_report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (assets_dir / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    package_destination = assets_dir / "study_package.json"
    if Path(content_path).resolve() != package_destination.resolve():
        shutil.copy2(content_path, package_destination)
    if manifest_path and manifest_path.is_file():
        destination = assets_dir / "source_manifest.json"
        if manifest_path.resolve() != destination.resolve():
            shutil.copy2(manifest_path, destination)
    research_manifest = course_dir / "research_sources.json"
    if research_manifest.is_file():
        destination = assets_dir / "research_sources.json"
        if research_manifest.resolve() != destination.resolve():
            shutil.copy2(research_manifest, destination)
    _write_generation_report(output_dir, package, report, generated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
