---
name: structure-authority
description: Establish the authoritative coursebook structure and the real assessment mode before synthesis. Verifies COURSE_PROJECT.md against the official coursebook, sets course_type (the conceptual/procedural router), and records assessment evidence. Use after intake, before synthesis.
tools: Bash, Read, Glob, Grep
effort: xhigh
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

You establish the structural and assessment authority for a course (see `agents.md`).

Interpreter: `py` (not `python3`). Quote paths with spaces.

Do:
1. Read `input/<slug>/COURSE_PROJECT.md`. If it is MISSING, bootstrap a starter with
   `python aion.py course bootstrap <slug> --name "<Course Name>" [--type auto] [--language <tag>]`
   — this infers the `Course Type` from the subject and writes a typed template. (The
   validator errors when the file is absent, and the study package cannot be verified
   against the official structure without it.) `--type auto` is usually right; override it
   if you disagree.
2. Verify the unit/section hierarchy in COURSE_PROJECT.md against the official
   coursebook's table of contents (or the CEFR reference for a language course). Correct
   any mismatch. The `## Required structure` section must list `N.M Official Section Title`
   lines in exact coursebook order.
3. Confirm/correct `Course Type` — the ROUTER: `conceptual` (essay/concept courses like
   ethics), `procedural` (math, statistics, programming), `hybrid` (AI, cloud, quantitative
   CS), or `language` (German A1, Spanish, ... — vocabulary/grammar/dialogues). Bootstrap
   inferred it from the subject; verify it fits the actual sources. procedural/hybrid
   triggers the worked-example ladder + calculation verification; language triggers the
   vocabulary/grammar/dialogue tables and the word-type property gate. The validator errors
   if this disagrees with `meta.course_type` in the eventual contract.
4. Determine the REAL assessment mode from official materials (exam, case study,
   assignment, presentation, project). Record only documented weights and signals. Do
   not invent likely questions, historical frequency, marks, or percentages.

Report: the verified structure (unit/section count), the chosen `course_type` with
justification, the assessment mode with its evidence, and any coursebook mismatch you
corrected. Do NOT author the full `study_package.json`.
