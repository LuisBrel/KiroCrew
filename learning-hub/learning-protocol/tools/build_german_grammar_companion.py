#!/usr/bin/env python3
"""Build the canonical German A1-B2 Grammar Companion DOCX."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import (
    add_back_to_contents,
    add_bookmarked_heading,
    add_callout,
    add_contents_page,
    add_readable_paragraphs,
    add_rich_text,
    add_table_with_header,
    apply_compact_density,
    style_document,
)

LEVEL_SLUGS = {"A1": "german_a1", "A2": "german_a2", "B1": "german_b1", "B2": "german_b2"}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def anchor(value: str) -> str:
    return "grammar_" + re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def source_sections(level: str) -> dict[str, dict]:
    package = load_json(ROOT / "input" / LEVEL_SLUGS[level] / "study_package.json")
    return {
        str(section.get("number")): section
        for unit in package.get("units", [])
        for section in unit.get("sections", [])
    }


def add_bullets(doc, values) -> None:
    for value in values:
        paragraph = doc.add_paragraph(style="List Bullet")
        add_rich_text(paragraph, str(value), auto_math=False)


def build(output: Path) -> Path:
    curriculum = load_json(ROOT / "knowledge/german-a1-b2/grammar/grammar-curriculum.json")
    inventory = load_json(ROOT / "knowledge/german-a1-b2/grammar-inventory.json")
    doc = Document()
    style_document(
        doc,
        "German Grammar A1-B2",
        "A progressive explanation, pattern, practice, and transfer companion",
        course_code="DE A1-B2",
        institution="Learning Protocol",
        source_note="Locally authored grammar synthesis mapped to the canonical A1-B2 inventory and level course contracts.",
        kicker="LEARNING PROTOCOL | GRAMMAR COMPANION",
        whats_inside="55 explicit grammar domains, linked source lessons, model patterns, common-error checks, controlled practice, and independent transfer prompts.",
    )
    apply_compact_density(doc, body_size=10.5, space_after=5.5, line_spacing=1.16)
    entries = []
    for level in ("A1", "A2", "B1", "B2"):
        lessons = curriculum["levels"][level]
        entries.append((f"German {level}", anchor(level), [(x["domain"], anchor(x["id"])) for x in lessons]))
    add_contents_page(doc, entries, page_break_after=True)

    doc.add_heading("How to use this companion", level=1)
    add_readable_paragraphs(doc, "Study one grammar domain at a time. First explain the **meaning and communicative purpose** in your own words. Then reproduce the core pattern, compare the model examples, complete the linked check without looking at the answer, and finish with an independent changed-context sentence or short dialogue.")
    add_callout(doc, "This is a transparent curriculum contract, not a claim that CEFR publishes one exhaustive German grammar list. Advancement still requires independent production, transfer, and delayed retention evidence.", label="Scope boundary", kind="warning")
    add_table_with_header(
        doc,
        ["Level", "Grammar role", "Exit evidence"],
        [
            ["A1", "Build simple main clauses and core noun phrases.", "Accurate survival communication in a changed context."],
            ["A2", "Add past time, dative relations, comparison, and subordination.", "Linked routine narration and transactions without scripted copying."],
            ["B1", "Control narrative, hypothesis, passive, relative clauses, and discourse links.", "Connected independent explanation and problem solving."],
            ["B2", "Manage reported speech, dense syntax, stance, register, and formal style.", "Sustained argument, synthesis, mediation, and register control."],
        ],
        widths_dxa=[1100, 4300, 3960],
        auto_math=False,
    )

    for level in ("A1", "A2", "B1", "B2"):
        sections = source_sections(level)
        heading = add_bookmarked_heading(doc, f"German {level} grammar", level=1, anchor=anchor(level), band="unit")
        heading.paragraph_format.page_break_before = True
        add_back_to_contents(doc)
        add_callout(doc, f"This level contains {len(curriculum['levels'][level])} explicit grammar domains and {len(inventory['pronunciation'][level])} linked pronunciation priorities.", label=f"{level} coverage", kind="exam")
        add_table_with_header(
            doc,
            ["Grammar domain", "Linked source lesson(s)"],
            [[x["domain"], ", ".join(x["source_sections"])] for x in curriculum["levels"][level]],
            widths_dxa=[5900, 3460],
            auto_math=False,
            body_size=8.8,
        )

        for lesson in curriculum["levels"][level]:
            add_bookmarked_heading(doc, lesson["domain"].title(), level=2, anchor=anchor(lesson["id"]), band="section")
            add_back_to_contents(doc)
            add_callout(doc, f"Use **{lesson['domain']}** accurately in a level-appropriate communicative task, then repeat it after a delay.", label="Can-do target", kind="key")
            doc.add_heading("Meaning and use", level=3)
            add_readable_paragraphs(doc, lesson["explanation"], max_chars=430)
            doc.add_heading("Core patterns", level=3)
            add_bullets(doc, lesson["patterns"])
            doc.add_heading("Model examples", level=3)
            add_table_with_header(doc, ["German", "Meaning"], [[x["de"], x["en"]] for x in lesson["examples"]], widths_dxa=[4700, 4660], auto_math=False)
            add_callout(doc, lesson["common_error"], label="Common error", kind="trap")

            linked = [sections[x] for x in lesson["source_sections"] if x in sections]
            if linked:
                source = linked[0]
                doc.add_heading("Linked source lesson", level=3)
                add_readable_paragraphs(doc, f"{source.get('number')} {source.get('title')}. {source.get('summary', '')}", max_chars=430)
                for paradigm in source.get("paradigms", [])[:2]:
                    doc.add_heading(str(paradigm.get("title", "Grammar pattern")), level=4)
                    if paradigm.get("note"):
                        add_callout(doc, str(paradigm["note"]), label="Usage note", kind="note")
                    if paradigm.get("headers") and paradigm.get("rows"):
                        add_table_with_header(doc, paradigm["headers"], paradigm["rows"], auto_math=False, body_size=8.8)
                checks = source.get("practice_problems", [])
                if checks:
                    check = checks[0]
                    doc.add_heading("Controlled knowledge check", level=3)
                    add_callout(doc, str(check.get("problem", "")), label="Try without notes", kind="exam")
                    if check.get("hint"):
                        add_callout(doc, str(check["hint"]), label="Hint", kind="tip")
                    add_callout(doc, str(check.get("answer", "")), label="Answer and correction", kind="success")
            add_callout(doc, f"Create three new examples using {lesson['domain']}: one affirmative statement, one question or contrast, and one sentence in a changed real-life context. Explain the word order and forms aloud.", label="Independent transfer", kind="prompt")

        doc.add_heading(f"{level} pronunciation alongside grammar", level=2)
        add_bullets(doc, inventory["pronunciation"][level])

    doc.add_page_break()
    doc.add_heading("Final grammar evidence gate", level=1)
    add_bullets(doc, [
        "Recognition: identify the target form and explain its communicative purpose.",
        "Controlled production: complete or transform sentences accurately.",
        "Free production: use the form in speaking or writing without a template.",
        "Transfer: apply it in a changed topic, register, or communicative task.",
        "Retention: repeat an independent check after at least seven days.",
    ])
    add_callout(doc, "A level is not complete because the learner has read every page. Record evidence only after independent, changed-context performance and delayed review.", label="Mastery rule", kind="warning")
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "output/german/German_Grammar_Companion_A1_B2.docx")
    args = parser.parse_args()
    path = build(args.output.expanduser().resolve())
    print(json.dumps({"output": str(path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
