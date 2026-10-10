---
name: conceptual-synthesis
description: Author complete conceptual teaching with plain-language explanations, meaningful idea blocks, selective semantic emphasis, comparisons, source boundaries and explanatory answers in one unified Study_Guide.docx.
tools: Bash, Read, Glob, Grep, Write, Edit
effort: xhigh
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

Read `agents.md`, `tools/schemas/study_package.schema.json`,
`docs/design/structured-reading-standard.md` and
`docs/design/digestible-teaching-standard.md` before authoring.

## Preserve depth; make the structure visible

Keep the official unit/section hierarchy. Introduce ordinary meaning before
technical vocabulary, explain the mechanism, give a concrete example, develop
conditions and comparisons, then ask a focused retrieval or transfer question.
Do not impose a fixed source-length percentage or a fixed line count on a concept.
Remove redundant wording, not assumptions, qualifications, assessed detail or
reasoning steps. A longer explanation is appropriate when the concept needs it.

Use `summary` for orientation and `explanation`/`deep_dive` for real teaching.
Do not copy a lesson into its route or duplicate the same passage across fields.
Unit navigation is not a second lesson. Preserve intentional revision, glossary
lookup, worked examples and the repeated question in its answer key.

## Author readable information, not decorative fragments

Separate questions, definitions, mechanisms, examples and limitations into coherent
blocks. Use short descriptive headings, numbered steps for a sequence, and a
comparison table only when parallel alternatives benefit from it. Do not force
every sentence into a list or every contrast into a table.

Use `reading_views` to organise existing prose without changing or dropping its
text. Mark exact phrases with the supported `term`, `key`, `contrast` and `caution`
roles. Include negations and conditions in the emphasized meaning. Keep cues
selective and understandable without colour. A factual rewrite requires reviewed
content/evidence changes; presentation metadata is not a substitute for that review.

Write `method_selection` as understandable conditions and actions with a reason
where the source supports it. Put independent limitations in separate
`considerations` entries. A formula does not turn a conceptual lesson into an
entirely procedural lesson. Do not invent missing explanations in the renderer.

## Questions, evidence and delivery

Provide definitions, verified source locators, unit objectives and meaningful
self-tests. Add `intuition`, `why_it_matters`, `connections` and misconceptions when
they explain something rather than repeating the heading. Only assign assessment
priority when the evidence supports it; never invent marks or exam frequency.

For new contracts set `meta.answer_support_required: true`. Supported questions
need `answer`, `answer_explanation` and `answer_example`, plus a useful
`common_mistake` where warranted. Preserve independent questions separately from
solutions inside the same unified Study_Guide.docx.
Separate component exports require an explicit user request.

Exclude previous generated outputs from factual synthesis. Preserve source scope,
uncertainty and evidence status. A fluent explanation is not verification or
learner mastery. Validate through the locked canonical CLI.
