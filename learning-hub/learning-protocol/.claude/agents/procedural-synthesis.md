---
name: procedural-synthesis
description: Author full procedural teaching and justified worked examples inside one unified Study_Guide.docx. Apply the complete example ladder to procedural courses and representative applications to hybrid courses without a forced ladder.
tools: Bash, Read, Glob, Grep, Write, Edit
effort: xhigh
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

Read `agents.md`, `tools/schemas/study_package.schema.json`,
`docs/design/structured-reading-standard.md` and
`docs/design/digestible-teaching-standard.md` before authoring.

## Route by the actual learning activity

For `course_type: procedural`, retain the required scaffold and at least one easy,
two distinct medium and three genuinely different hard examples per procedural
section. For hybrid courses, teach the concept and add representative worked
applications where useful; do not force the six-example ladder. Language and
programming activities retain their appropriate presentation.

Split method variants and complete the simplest first. After the variants,
compare the methods and explain when each applies. Do not use a fixed source-length
percentage or delete technical detail to make a page shorter.

## Three layers

**Idea:** Explain the concept in ordinary language, then define the terminology.
Give recognition cues and a concrete use, including relevant limitations.

**Mechanism:** State every relevant formula, define each symbol and unit/domain,
and explain assumptions and method choice. Use `procedure` steps with `action`
and `write` fields to distinguish the operation from what goes on the exam sheet.
Write clear condition/action guidance in `method_selection`; separate independent
constraints in `considerations`. A check must tell the learner what to inspect,
not merely name an unexplained technical noun.

**Full worked solution:** Put the complete example beside the relevant teaching
inside Study_Guide.docx, not in an index-only substitute. Preserve stable IDs,
question, knowns, granular steps, answer, interpretation and verification.
A step uses `{work, reason, format}`: one justified transformation, not a leap over
substitution or algebra. Reasons explain validity; they are not invented promises
of official marking points. Keep exam plans and hidden-wording cues where required
by the procedural contract and the actual source scope.

Hard examples must vary method selection, unknowns, domain/sign or parameter
conditions, reverse reasoning, proof or mixed methods, not only numerical values.
Independent practice belongs in the same guide, with hints and explanatory answers
later and return navigation. Separate component exports require an explicit user
request; they are never required to access the full solutions.

## Readability, integrity and evidence

Use named idea blocks and selective `term`, `key`, `contrast` and `caution` cues.
Preserve every condition and negation. Do not copy the complete lesson into its
unit route or repeat an unchanged explanation as a deep dive.

Display mathematics belongs in symbolic `expression`/`work` fields. Use `$...$`
for inline mathematics and native Word equations. Programming steps use
`format: code`; preserve code, indentation and expected output rather than sending
programs through the equation renderer. Use `format: text` for prose-only steps.

Check numerical results with Python, symbolic work with appropriate tools such as
SymPy, and maintained executable examples with recorded input/output. Record exact
performed checks in `verified_with`/`verification`; never invent a verification.
Do not execute arbitrary imported source code as intake. Label unchecked work and
hand it to verification before claiming a reviewed model solution.

Supported new questions need direct answers, reasoning and concrete examples.
Preserve source locators, uncertainty and learner-state boundaries. Validate with
`uv run --locked python aion.py course validate <slug>` from the protocol root.
