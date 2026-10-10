---
name: content-contract-authoring
description: "Use when complete course intake exists and an agent must synthesize a validated study_package.json that preserves official structure, supports one comprehensive illustrated study guide, and contains course-type-specific teaching and assessment content."
license: MIT
compatibility: "Agent Skills hosts with local source access and strong long-context synthesis"
metadata:
  version: "1.0.0"
  category: course-factory
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

# Content Contract Authoring

## Purpose

Author one structured `study_package.json` that becomes the source of truth for study documents, course roadmaps, generated course skills, tutoring prompts, assessments, and runtime publication.

Read `docs/design/digestible-teaching-standard.md` and
`docs/design/structured-reading-standard.md` before synthesis.

Read `docs/design/teaching-asset-selection.md` and record reuse/adapt/create choices in authoring notes. New visuals should explain a learning question and include a learner action; supported templates do not limit which concepts may be taught.

## Preconditions

- `COURSE_PROJECT.md` is present and reconciled to the official source hierarchy.
- Intake manifest and complete extracted corpus exist.
- Relevant media is transcribed or the limitation is explicit.
- Prior generated outputs are excluded from synthesis.

## Authoring procedure

1. Read `COURSE_PROJECT.md`, the intake manifest, and the complete corpus.
2. Confirm `meta.course_type`: `conceptual`, `procedural`, `hybrid`, or `language`.
3. Preserve official unit and section order, terminology, notation, and learning outcomes.
4. Build every unit and section to the schema in `tools/schemas/study_package.schema.json`.
5. Give every section a substantive teaching summary and source reference.
6. Add intuition, why-it-matters, connections, misconceptions, retrieval questions, and practice where supported.
7. Align assessment content to the actual assessment format. Never invent marks, weights, frequency, or official priority.
8. Record all used/reviewed sources and excluded outputs in `meta`.
9. Author source-preserving reading views for dense concepts, with separate
   questions, named ideas, meaningful emphasis and explicit conditions. Improve
   unclear decision wording in a reviewed content edit, not a formatter heuristic.
10. Keep unit routes navigational; preserve full lesson text once in its lesson,
    tutor prompts in the linked appendix, and intentional retrieval in practice.
11. Run `tools/audit_reading_layout.py` on the actual contracts, then validate and
    repair until no content-gate errors remain. Layout checks do not certify facts.

## Course-type routing

### Procedural

For mathematics, statistics, programming, physics, quantitative methods, and method-heavy engineering:

- recognition cues;
- method-selection rules;
- pre-calculation considerations;
- exact formulas and symbol definitions;
- one transformation per line;
- complete procedure;
- at least 1 easy, 2 distinct medium, and 3 genuinely distinct hard worked examples per procedural section;
- lose-marks traps and unsolved practice;
- independent Python, SymPy, code, or test verification.

### Hybrid

Teach the concept deeply and include a small number of representative verified applications. Do not force a six-example ladder where procedure is not dominant.

### Conceptual

Prioritize definitions, mechanisms, comparisons, evidence, limitations, arguments, cases, recall, and transfer. Give each answer a direct response, explanation and concrete example. Do not fabricate numerical examples merely to look rigorous.

### Language

For each section include CEFR can-do outcomes, net-new vocabulary, noun properties, verb forms, grammar paradigms, pronunciation, model dialogues with translation, four-skill practice, and answer-bearing drills.

## Explanatory answer contract

For supported question objects author `answer`, `answer_explanation`,
`answer_example` and useful `common_mistake` strings. Strict new/migrated tasks
require separate support fields; labelled prose inside `answer` is a legacy
compatibility form and does not pass that gate. Convert unsupported legacy shapes
to a schema-supported question object. Explain the
question in its answer key, define technical terms before depth, and collect
section definitions into the glossary by unit. Unit routes must remain complete.
German answers need translation, grammar reasoning and valid alternatives; Python
answers need preserved code, a trace and expected behavior. Quantitative solutions
need givens, units, assumptions, justified steps and a plausibility check.

## Source discipline

- A source reference must point to a file and verified page, slide, chapter, or location.
- Unverified model knowledge remains a candidate, not a labelled factual expansion. Outside factual additions require authorization, retrieved support and explicit separation from official scope.
- Contradictions remain visible.
- A summary or generated skill is not mastery evidence.

## Commands

```bash
python aion.py course prepare <slug>
python aion.py course validate <slug>
```

Load `references/contract-gates.md` before final validation.

## Evidence ledger

Follow `docs/MODEL_KNOWLEDGE_AND_EVIDENCE.md`. A new course starts with `grounding.coverage_claim: partial`. Each substantive addition needs a target, source passage, support review or explicit inference/example classification, assumptions, and a way to challenge it. Do not fabricate a complete field review or convert the old metadata-only research manifest into semantic approval.
