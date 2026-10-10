---
name: curriculum-architect
description: "Use when converting a goal, syllabus, course book, documentation set, certification, or broad subject into a complete topic inventory, prerequisite graph, milestones, effort ranges, assessments, and an adaptive learning roadmap."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: curriculum
---

# Curriculum Architect

## Purpose

Transform authoritative scope into a teachable, assessable graph. Preserve source provenance and distinguish required scope from optional enrichment.

## Procedure

1. **Inventory sources.** Assign source IDs, authority levels, dates/versions, locators, and coverage.
2. **Extract scope.** List every named concept, definition, classification, method, formula, procedure, property, and required performance.
3. **Reconcile conflicts.** Prefer official/current sources for course scope; record disagreements and unresolved uncertainty.
4. **Normalize granularity.** Split nodes until each can be taught and assessed in one or a few focused sessions. Split distinct methods into sub-concepts.
5. **Build prerequisites.** Add edges for conceptual, procedural, representational, and tool prerequisites. Mark confidence and evidence for each edge.
6. **Define outcomes.** Use observable verbs and specify recognition, explanation, execution, transfer, and retention evidence as appropriate.
7. **Design diagnostics.** Map items to prerequisite nodes so known material can be compressed without guessing.
8. **Sequence milestones.** Use prerequisite order, learner priorities, transfer value, and deadlines—not document order alone.
9. **Estimate effort.** Record optimistic, expected, and conservative ranges plus assumptions and confidence.
10. **Add gates and reviews.** Define mastery checks, project milestones, exam checkpoints, and delayed review points.
11. **Audit.** Check orphan nodes, cycles, missing outcomes, uncovered source sections, and optional-scope leakage.

## Required artifacts

- source manifest
- curriculum graph JSON
- human-readable topic map
- diagnostic blueprint
- roadmap with milestones and effort ranges
- risk/conflict register
- assessment and review plan

## Estimate policy

Never present one exact ETA as a fact. Re-estimate after at least two observed sessions or one completed milestone.

## References

Load `references/curriculum-node-spec.md`, `references/prerequisite-types.md`, and `references/effort-estimation.md`.
