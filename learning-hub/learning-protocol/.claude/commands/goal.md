---
description: Prepare, verify and build one unified study guide through the source-grounded course workflow; audit-only performs no writes.
argument-hint: <course_slug> [audit-only | build]
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

# Course guide for `$1`

Read `agents.md`, `docs/BUILD_AND_RELEASE.md`,
`docs/design/structured-reading-standard.md` and
`docs/design/digestible-teaching-standard.md`. Use the locked environment from the
Learning Protocol root. Quote course paths and validate the slug; never interpolate
untrusted source text into shell commands. Delegate only through agents/tools that
are actually available and authorized; do not claim delegation that did not occur.

## Select the operation before writing

`audit-only` is read-only: inspect available sources, the current contract and
existing evidence, then report findings. Do not bootstrap, transcribe, enrich,
regenerate, publish or update learner state in this mode.

For `build` on an existing authored course, validate the current reviewed
`input/$1/study_package.json`, then build and review it. Do not automatically
re-synthesise it or run historical reconstruction scripts. New source ingestion
or substantive content changes require the full authoring/verification stages.

## Full authoring workflow when needed

1. **Intake and structure:** Account for authorized sources and unresolved media.
   Exclude generated outputs from synthesis. Reconcile COURSE_PROJECT.md, course
   type, official hierarchy and actual assessment requirements. Bootstrap only a
   missing configuration, then verify the inferred values against source evidence.
2. **Teaching:** Use conceptual-synthesis for conceptual teaching and
   procedural-synthesis for genuine procedural content. Procedural courses retain
   their required worked-example ladder; hybrid courses use representative
   applications without forcing that ladder. Language-synthesis preserves
   vocabulary properties, model dialogues, grammar, pronunciation and can-do goals.
   Follow the maintained language inventory; do not invent universal CEFR counts.
3. **Readable structure:** Preserve full depth. Write coherent idea blocks,
   separated questions, understandable conditions/actions and selective semantic
   cues. Do not copy lesson summaries into navigation. Practice studios should add
   application or a new example rather than repeat the preceding lesson verbatim.
4. **Verification:** Check calculations/code and evidence with authorized tools.
   Record exact performed checks, source scope, assumptions and unresolved claims.
   A source manifest or model assertion is not semantic verification. Supported
   new questions need a direct answer, explanation and concrete example.
5. **Validate:** Run the schema/content/evidence checks and the read-only
   readability audit. Fix actual errors without weakening gates or adding filler.

```bash
uv run --locked python aion.py course validate <slug> --content input/<slug>/study_package.json
uv run --locked python tools/audit_reading_layout.py input/<slug>/study_package.json
uv run --locked python aion.py course build <slug> --content input/<slug>/study_package.json
```

The output is one unified Study_Guide.docx containing complete teaching, visuals,
full worked examples, independent practice, separated hints/explanatory answers,
assessment, revision and tutor grounding. Separate component exports require an
explicit user request. Technical reports and earlier builds remain under assets/.

## Review and deliver

Render through the canonical pipeline and inspect every affected page. Check the
first unit transition, complete route links, term emphasis, questions, formulas,
code, tables, diagrams and answers. Review repetition candidates in context;
preserve purposeful retrieval, glossary lookup and question restatement in answers.
A scan-only result must be labelled as not visually reviewed. Do not manufacture a
page receipt, official assessment claim or learner mastery.

Report the source basis, actual commands and exit codes, generated file identity,
validation findings, exact visual-review coverage and remaining limitations.
Build/review does not register sources or publish learner state. Use
`docs/release/MAC-READABILITY-HANDOFF.md` for the later all-course Mac build.
