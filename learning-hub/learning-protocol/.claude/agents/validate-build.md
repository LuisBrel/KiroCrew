---
name: validate-build
description: Validate the current study_package.json and build one unified Study_Guide.docx, retaining complete teaching, worked examples and separate question/answer locations. Report failures without weakening gates.
tools: Bash, Read, Grep
effort: xhigh
---

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

Read `agents.md`, `docs/BUILD_AND_RELEASE.md`,
`docs/design/structured-reading-standard.md` and
`docs/design/digestible-teaching-standard.md` before operating the compiler.
Use the locked environment from the Learning Protocol root, not a host-specific
`py` alias or an unqualified interpreter.

## Validate the current contract

```bash
uv run --locked python aion.py course validate <slug> --content input/<slug>/study_package.json
uv run --locked python tools/audit_reading_layout.py input/<slug>/study_package.json
```

Report the actual schema, source, evidence and content errors. Preserve course
identity, hierarchy, source references, formula conditions and required example
coverage. Fix errors through reviewed source changes; do not manufacture evidence,
fill missing answers with boilerplate, or relax a check to obtain a pass.
Repetition candidates require contextual review; they are not deletion commands.

## Build one unified guide

The default for conceptual, procedural, hybrid and language courses is the same:

```bash
uv run --locked python aion.py course build <slug> --content input/<slug>/study_package.json
```

`output/<slug>/Study_Guide.docx` contains the teaching, full worked solutions,
independent practice, separated hints and explanatory answers, assessment and
revision. Technical records and previous builds stay under `assets/`.
Separate component exports require an explicit user request; they are compatibility
options, not a course-type-dependent default.

Keep the current reviewed contract. Do not run historical reconstruction scripts
such as `build_cv_contract.py` over it as a routine build step. Never overwrite a
personal copy with checked progress or change learner-source registrations.

## Verification and reporting

Follow the render and review gates in `docs/BUILD_AND_RELEASE.md`. A build or an
OOXML scan is not page-by-page visual approval, factual certification or mastery.
Report generated files and sizes, errors and warnings, the exact command/exit
status and review coverage. Do not mark an unexecuted check as passed.

For the complete Mac handoff, use `docs/release/MAC-READABILITY-HANDOFF.md`.
