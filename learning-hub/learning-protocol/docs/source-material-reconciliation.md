# Source Material Reconciliation

This repository integrates the strongest non-conflicting parts of the supplied learning designs and keeps version conflicts explicit rather than silently choosing one.

## 1. Mathematics tutoring protocol

The supplied mathematics tutor Rules define a strict three-stage teaching cycle:

1. conceptual mental model;
2. observation-only mechanic and worked procedure;
3. exam-sheet execution with easy and hard examples, learner practice, and a final unscaffolded check.

They also require one variant at a time, source-anchored topic maps, Socratic error correction, complete intermediate steps, paper-layout annotations, and Python/SymPy verification.

**Integration:** these requirements are retained in the procedural course adapter, Mathematics Professor, Verification Engineer, content-contract fields, Worked Examples renderer, and W10/W28/W29 workflows. The Study Guide indexes examples while the companion workbook carries complete marking-scheme steps, keeping the primary guide readable without discarding depth.

## 2. Mathematics: Analysis source-edition conflict

Two supplied records describe different `DLBDSMFC01` scopes:

- the April 2024 IU module handbook lists sequences and series; functions and inverse functions; differential calculus; integral calculus; and differential calculus in $\mathbb{R}^n$;
- the imported `math_analysis/study_package.json` states that it was synthesized from a 2025 coursebook edition and contains first-order differential equations instead of the handbook's $\mathbb{R}^n$ unit.

The named 2025 coursebook is not redistributed in this release, so the contract is structurally valid but `contract_only` for provenance.

**Integration:** both records are preserved as versioned views. The IU example maps retain the 2024 handbook scope. The imported 2025 contract retains its authored ODE scope but must not be called the current official scope until its named source is supplied and reconciled. Runtime publication should record the selected source edition; a roadmap must not merge the two scopes without an explicit learner/institution decision.

## 3. General learning-team prompt

The supplied team prompt requests a Dean, mathematics/statistics/programming/language teachers, research and skill-building roles, source-derived roadmaps, problem-sheet translation, progress tracking, and self-improvement.

**Integration:** the faculty retains those domain roles and expands them with assessment, progress, verification, quality, accessibility, operations, course intake, content-contract synthesis, document QA, and publication roles. Reusable capabilities are Agent Skills rather than one permanent oversized prompt.

## 4. University Study-Pack Harness

The supplied harness adds complete source intake, a structured content contract, course-type routing, native Word equations, up to four DOCX artifacts, CEFR vocabulary auditing, roadmap generation, validation, and page-level render QA.

**Integration:** its deterministic tools, schemas, tests, prompts, `.claude` agents, `.codex` skill, course configs, and content contracts are merged into the root repository. The publication bridge converts validated contracts into persistent Aion learner-runtime curricula and private course skills.

## 5. `book-to-skill`

The external project compiles documents into compact progressive-disclosure Agent Skills with a core skill, chapter references, glossary, patterns, and cheatsheet.

**Integration:** it is optional and external: the learner installs a reviewed upstream tag, and nothing is bundled. It serves the compiled-reference layer. Forge intake remains the source authority, while the content contract/runtime add prerequisite order, teaching, assessment, learner adaptation, evidence, and retention. Generated source skills are audited before use and are not treated as proof of mastery.

## 6. Memory and continuity

The old conversation relied partly on assistant memory and learner reminders.

**Integration:** conversation memory is never the master record. The learner workspace stores progress, evidence, review queue, misconceptions, sessions, source versions, and exact next action. Chat memory can accelerate resumption but cannot override files.

## 7. Existing content contracts versus shipped sources

Four German contracts include all files named in `generated_from`. Four imported university contracts do not redistribute their named proprietary source sets.

**Integration:** `scripts/audit_courses.py` reports structural validity and reproducibility separately. Contract-only courses remain available as imported examples, but the system emits a provenance warning and requires re-intake before source-reproducible regeneration or authoritative edition claims.

## 8. Scope of readiness

The framework is ready to ingest authorized sources, generate validated course packages, publish learner runtimes, and run evidence-based tutoring across domains. It deliberately refuses to claim that installation or document generation guarantees human mastery. Readiness means the pipeline, agents, quality gates, and state machinery are present and validated; mastery remains an evidence-based learner outcome.
