# University Course Project - {{COURSE_NAME}}

## Course Info

- **Course Name:** {{COURSE_NAME}}
- **Course Code:** {{COURSE_CODE}}
- **Institution:** IU International University of Applied Sciences
- **Course Type:** {{conceptual | procedural | hybrid | language}}
- **Assessment Type:** {{exam | case_study | assignment | presentation | other}}

<!-- Tip: `py cli.py bootstrap <slug> --name "<Course Name>"` auto-fills this file and
     infers the Course Type from the subject (math/python -> procedural, AI/cloud ->
     hybrid, German/Spanish A1 -> language, ethics/history -> conceptual). -->

<!-- For a language course, also set: - **Language:** de|es|fr|... -->
- **Language:** {{en for non-language courses; the target language tag for language courses}}

## Purpose

Create source-grounded study materials. The official assessment instructions and
coursebook remain authoritative.

## Source priority

1. Official assessment task, guidelines, rubric, and current university instructions
2. Official coursebook
3. Official slides and unit materials
4. Official transcripts
5. Personal notes and prep questions
6. External sources, clearly identified

## Required structure

Mirror the official coursebook exactly:

1. Official Unit Title
   - 1.1 Official Section Title
   - 1.2 Official Section Title

## Assessment evidence

- Official format:
- Official rubric or weights:
- Practice/prep-question signals:
- Unsupported predictions to avoid:

## Deliverables and navigation

1. Study Guide teaching in official coursebook order, ending each section with a compact
   worked-example index (Example | Level | Final answer) instead of full solutions
2. Worked Examples workbook with every fully solved example plus optional practice
   problems and answers (procedural/hybrid courses only)
3. Active Recall and Revision Companion
4. Assessment Companion tailored to the actual assessment

Procedural and hybrid courses emit the Worked Examples workbook automatically; conceptual
courses omit it. The `Course Type` above is the router and must match `meta.course_type`
in `study_package.json` (a mismatch, or a missing COURSE_PROJECT.md, fails validation).

The output root contains only those user-facing DOCX files plus `generation_report.md`.
Store JSON, intake, render evidence, and prior-run archives under `assets/`. Every DOCX
uses a clickable internal index and real Word headings.

## Procedural-mode requirements

If the course type is procedural or hybrid, require formulas, symbol definitions,
step-by-step methods, recognition cues, method-selection guidance, considerations,
exam-sheet good practices, and a minimum fully solved ladder of 1 easy + 2 medium + 3 hard
examples per procedural section. Hard examples must vary hidden wording, method choice,
parameter/domain conditions, mixed methods, or other genuine difficulty. Require LaTeX in mathematical expression/work
fields, `$...$` for inline mathematics, native Word equation rendering, and
`format: code` for executable programming steps.

At the start of every unit, include a copy-ready tutor prompt that supports teaching from
zero, section focus, practice-only, testing, and Socratic mode.
