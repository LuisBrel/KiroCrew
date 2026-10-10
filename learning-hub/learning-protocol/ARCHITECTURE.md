# Unified Architecture

## 1. Seven layers

KopfSprung separates seven concerns that are commonly collapsed into one large prompt.

### Layer 1 — Source and authority

Original coursebooks, documentation, syllabi, assessment instructions, slides, transcripts, notes, media, standards, and research. Intake records provenance, hashes, extraction status, source rights, and conflicts.

### Layer 2 — Compiled reference

Optional `book-to-skill` output or another source skill provides compact on-demand reference. It improves repeated retrieval but does not define learner mastery or automatically establish prerequisite order.

### Layer 3 — Course content contract

`study_package.json` preserves official hierarchy and contains structured teaching, formulas, practice, verification, recall, assessment alignment, and source references. It is the single content source for generated study artifacts.

### Layer 4 — Study artifacts

Study Guide, Worked Examples workbook, Revision Companion, Assessment Companion, roadmap, and generation reports. These are readable learning products, not learner evidence.

### Layer 5 — Curriculum and teaching runtime

Curriculum graph, roadmap, course Agent Skill, domain skills, lesson protocols, diagnostics, projects, and assessment gates. This layer adapts the static course to a particular learner.

### Layer 6 — Evidence and state

Learner profile, topic states, attempts, scores, misconceptions, support used, artifacts, review queue, sessions, exact next action, and backups. Files are authoritative; conversational memory is a convenience only.

### Layer 7 — Governance and quality

Source fidelity, calculation/code verification, prompt-injection handling, schema validation, page-level QA, accessibility, release audits, version migration, privacy, and rights controls.

## 2. Unified pipeline

```text
COURSE_PROJECT + original sources
            │
            ▼
transcribe → inventory → corpus → authority/conflict map
            │
            ├──────── optional book-to-skill reference skill
            │
            ▼
model synthesis to study_package.json
            │
            ▼
validation by course type and assessment mode
            │
            ▼
DOCX build → OOXML scan → page render → visual QA
            │
            ▼
runtime publication: curriculum + roadmap + course skill + source state
            │
            ▼
diagnostic → lessons → practice → transfer → delayed retention
            │
            ▼
weekly recalibration and source-version migration
```

## 3. Agent architecture

### Persistent Rules

Assistant Rules define identity, global invariants, routing, state discipline, and permissions. They remain compact because the host loads them continuously.

### Agent Skills

Skills implement focused capabilities and load on demand. A course-specific skill generated during publication contains a small operating contract plus per-unit reference files.

### Workflows

Workflows W00–W33 coordinate multi-stage procedures. W27–W33 govern the integrated course factory.

### Deterministic tools

Python scripts own file inventory, validation, document generation, rendering, state mutation, hashes, diffs, and release checks. Agents own synthesis, judgment, teaching, and feedback under explicit contracts.

## 4. Mastery state machine

```text
not-started
  → diagnosing
  → learning
  → guided-practice
  → independent-practice
  → transfer-ready
  → mastered-pending-retention
  → mastered
  ↘ remediation (from any failed gate)
```

Required evidence ladder:

```text
recognition → recall → explanation → guided execution
→ independent execution → transfer → delayed retention
```

## 5. Course-type adapters

- **Procedural:** Three Pages / paper-or-code execution, one variant at a time, verified example ladder, scaffold fading.
- **Hybrid:** concept-first, representative verified applications, mixed assessment.
- **Conceptual:** mechanisms, arguments, evidence, limitations, comparison, cases, retrieval, transfer.
- **Language:** CEFR can-do progression, spiral grammar/vocabulary, four skills, pronunciation, interaction, cross-level vocabulary audit.

## 6. Stable identity and updates

Topic IDs derive from course slug, official unit/section numbers, and semantic title. Source and content hashes record versions. Updates preserve unchanged IDs and evidence; materially changed topics become `review_required` and receive targeted revalidation.

## 7. Deployment modes

### All-in-one

One assistant loads the core and relevant domain/course skills. Lowest coordination cost and recommended starting mode.

### Faculty

The Dean delegates to specialist assistants. Use when independent review or parallel source work materially improves quality.

### Compiler team

Source Intake Engineer → Content Contract Architect → Study Pack Publisher → Document QA Engineer → Learning Package Governor.

## 8. Retrieval design

Keep indexes separate for authoritative course sources, generated course references, research, learner memory, projects, and benchmarks. Learner notes cannot silently override official scope.
