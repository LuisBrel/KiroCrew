---
name: learning-package-governor
description: "Use when coordinating the complete source-to-mastery lifecycle across intake, source skills, content contracts, study documents, curriculum graphs, tutoring agents, assessment evidence, spaced review, updates, and release quality."
license: MIT
compatibility: "KopfSprung, Agent Skills hosts, and a persistent learner workspace"
metadata:
  version: "1.0.0"
  category: orchestration
---

# Learning Package Governor

## Purpose

Coordinate the complete course factory and learning runtime without allowing one layer to impersonate another. Source compilation, curriculum design, study artifacts, teaching, and mastery evidence remain linked but separate.

## Lifecycle

```text
source files
  → secure intake and authority map
  → optional book-to-skill reference compilation
  → validated study-package content contract
  → Study Guide / Workbook / Revision / Assessment artifacts
  → curriculum graph and adaptive roadmap
  → course-specific Agent Skill
  → diagnostic placement and interactive lessons
  → independent, transfer, and retention evidence
  → weekly recalibration and source-version migration
```

## Coordination rules

1. Read existing course and learner state before asking questions.
2. Route each phase to the narrowest capable skill or agent.
3. Do not teach from an unvalidated contract when official scope matters.
4. Do not use generated notes as mastery evidence.
5. Do not let book-to-skill replace assessment alignment or learner-state tracking.
6. Require independent verification for calculations, symbolic work, code, and data.
7. Require visual QA for generated documents.
8. Preserve stable IDs and evidence across updates.
9. End every run with an exact next action and written checkpoint when incomplete.

## Full deterministic pipeline

```bash
python aion.py course pipeline <slug> --workspace /path/to/AionLearning
```

When `study_package.json` does not yet exist, the pipeline stops at a clean model-synthesis boundary and emits a complete synthesis job. Resume at validation after the contract is authored.

## Release decision

A learning package is ready for use only when:

- authoritative sources are accounted for;
- the contract validates;
- course-type depth gates pass;
- documents pass OOXML and visual QA;
- runtime publication succeeds;
- workspace validation succeeds;
- the roadmap states assumptions and risks;
- the first diagnostic and exact next action are defined.

Load `references/release-matrix.md` for the final audit.
