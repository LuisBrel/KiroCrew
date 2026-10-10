---
name: study-pack-compiler
description: "Use when a valid study_package.json exists and the learner needs one comprehensive illustrated Study Guide and course roadmap built from the same source-grounded contract."
license: MIT
compatibility: "Python 3.10+, python-docx, optional LibreOffice/Poppler or Microsoft Word rendering"
metadata:
  version: "1.0.0"
  category: course-factory
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

# Study Pack Compiler

## Purpose

Compile one validated content contract into consistent learning artifacts. The documents must not diverge because they are all generated from the same contract.

## Default artifact set

1. `Study_Guide.docx` — official-order teaching, glossary by unit, full worked
   solutions, independent practice, separated hints/explanatory answers and revision.
2. Course roadmap and `generation_report.md` where requested by the course workflow.
3. Technical contracts, source manifests and QA evidence under `assets/`.

Read `docs/design/digestible-teaching-standard.md`. Separate workbook, revision and
assessment exports are compatibility options only when explicitly requested.

## Build procedure

```bash
python aion.py course validate <slug>
python aion.py course build <slug>
python aion.py course render <slug> --scan-only
python aion.py course roadmap <slug>
```

For full page rendering:

```bash
python aion.py course render <slug>
```

## Content and navigation rules

- Full worked solutions belong inside the Study Guide, with reasons for each step.
- Independent practice links to a later answer key that repeats the question and
  gives the direct answer, explanation and concrete example.
- Preserve the complete unit route, readable map explanations and glossary groups.
- Practice follows documented assessment scope without invented official answers,
  marks or predictions. Building a guide does not publish learner state.
- Technical JSON, intake corpus and render evidence stay under `output/<slug>/assets/`.

## Mathematics and code rendering

- Store mathematics as valid LaTeX in contract fields.
- Render final Word mathematics as native OMML equations.
- Never accept visible pseudo-LaTeX in reader-facing pages.
- Mark executable programming steps as code and preserve them monospaced.
- Keep one mathematical or code transformation per line.

## Release gate

Do not publish until content validation, OOXML scan, and visual QA are complete. Load `references/artifact-contract.md` during release review.
