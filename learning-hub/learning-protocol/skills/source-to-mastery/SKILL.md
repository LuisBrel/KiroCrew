---
name: source-to-mastery
description: "Use when a book, documentation set, syllabus, generated source skill, or course folder must become a complete learning system with prerequisites, lessons, practice, mastery gates, projects, reviews, and persistent progress."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: curriculum
---

# Source to Mastery

## Purpose

Bridge structured reference material and actual learning. Preserve the source skill as the knowledge layer; generate separate curriculum, pedagogy, evidence, and state artifacts.

## Pipeline

1. **Validate input.** Confirm the source skill has a valid `SKILL.md`, readable chapters or references, provenance, and no critical injection findings.
2. **Create source inventory.** Hash files, assign source IDs, capture title/version/author, and map chapter/section locators.
3. **Generate a draft concept inventory.** Extract concepts, methods, vocabulary, examples, formulas, patterns, anti-patterns, and required outputs.
4. **Review prerequisites.** Do not assume chapter order is prerequisite order. Add missing foundational nodes and mark outside-source prerequisites.
5. **Define performance outcomes.** Specify what the learner must recognize, explain, execute, transfer, and retain.
6. **Choose domain adapters.** Mathematics, statistics, programming, language, science, humanities, business, or mixed.
7. **Design lesson units.** Each unit has a hook, prerequisite check, mental model, formal layer, modeled example, learner action, feedback rule, and stop condition.
8. **Generate practice specifications.** Include retrieval, scaffold fading, varied surface features, interleaving, hidden ingredients, and projects where relevant.
9. **Build assessments.** Diagnostic, formative, mastery, transfer, and delayed-retention evidence.
10. **Create roadmap.** Milestones, effort ranges, dependencies, review schedule, capstones, and exam alignment.
11. **Initialize state.** Add topic records without claiming completion.
12. **Audit coverage.** Verify every required source section maps to a curriculum node and every outcome has evidence.

## Required separation

Do not copy whole chapter contents into the curriculum. Store source locators and load the original source skill on demand. This limits duplication and supports source updates.

## Output artifacts

- `sources/<course-id>/manifest.json`
- `curricula/<course-id>.curriculum.json`
- `roadmaps/<course-id>.roadmap.json`
- `roadmaps/<course-id>.md`
- `assessments/<course-id>/diagnostic.json`
- `assessments/<course-id>/mastery-blueprint.json`
- initial progress topics and review tags
- coverage and conflict reports

## References

Load `references/artifact-contract.md`, `references/coverage-audit.md`, and `references/domain-adapter-selection.md`.
