# Learning Protocol

**Version 3.0.0 — one comprehensive illustrated guide, a locked compiler, and evidence-based tutoring**


## Start here — canonical main workflow

Use `main`, not historical course-builder branches. The same implementation owns
Computer Vision, German A1–B2, Python through production AI and new authored courses.

```bash
cd learning-protocol
uv sync --locked
uv run --locked python tools/build_doctor.py
uv run --locked python tools/rebuild_unified_guides.py \
  introduction_to_computer_vision python_zero_to_ml_ai german_a1_b2_researched
```

See [Build and release](docs/BUILD_AND_RELEASE.md) for exact environment, rendering,
repeat-build verification, output locations and evidence boundaries.
The [digestible teaching standard](docs/design/digestible-teaching-standard.md)
sets explanatory answers, complete unit routes, glossary groups and subject-specific
examples for university, German and Python authoring.
The [illustrated teaching standard](docs/design/illustrated-teaching-standard.md)
explains inline concept images, real-asset attribution and removal of circular
scaffolds. Unit tutor instructions, objectives, source prose, complete examples and
independent practice remain; no four-file learner workflow is required.

This project is stored on disk as `learning-protocol/`. The former product name,
Python package, assistant IDs, team IDs, rule filenames, and schema identifiers
retain `KopfSprung`/`kopfsprung` for compatibility.

Learning Protocol turns a complete source set—coursebooks, documentation, slides, transcripts, notes, assessment briefs, media, or research—into a unified learning package:

```text
source intake and authority map
        ↓
optional book-to-skill reference skill
        ↓
validated study_package.json content contract
        ↓
ONE offline Study_Guide.html: teaching + visuals + examples + practice + answers + revision
(Study_Guide.docx is the Word export: --format docx)
        ↓
curriculum graph + adaptive roadmap + private course Agent Skill
        ↓
interactive lessons + diagnostics + practice + projects
        ↓
independent, transfer, and delayed-retention evidence
        ↓
weekly recalibration and version-safe updates
```

It integrates two previously separate systems:

- the **Learning Protocol** agent faculty, skills, workflows, learner state, mastery gates, and review engine;
- the **University Study-Pack Harness** for complete source intake, structured synthesis, DOCX generation, mathematical verification, roadmap generation, and page-level QA.

Use the shared `$learning-protocol` skill as the canonical router. For a
portable arbitrary-folder workflow that only needs standalone documents, it
routes to the narrower `$study-pack` compatibility adapter. This runtime owns
the faculty, domain packs, canonical knowledge, learner state, and host
application integration; the portable adapter remains independently runnable.

`book-to-skill` is supported as an optional source-reference compiler. It remains separate from curriculum, assessment, and learner evidence.

## Current review and listening expansion

See [review and listening](docs/REVIEW_AND_LISTENING.md) for the source-correction journal, eight complete Python implementations, German audio/recording workflow, and explicit review/Word acceptance boundaries.

## What is included

- 24 assistant profiles for Agent Skills hosts;
- 45 focused Agent Skills;
- 37 end-to-end workflows;
- a deterministic course compiler for conceptual, procedural, hybrid, and CEFR language courses;
- a single structured content contract feeding every study artifact;
- native Word equation generation, code formatting, and visual QA;
- a shared Aptos, pearl, orange, ink, and gold document system with balanced
  paragraph spacing and selective emphasis;
- an explicit 55-domain German A1-B2 Grammar Companion mapped to the canonical
  grammar inventory and level course contracts;
- persistent learner profile, progress, evidence, misconceptions, reviews, sessions, and projects;
- source-skill auditing and update diffs;
- IU Applied Artificial Intelligence examples, German A1-B2 contracts, a
  3,551-record categorized German lexical bank, and a Python-to-production-AI
  continuation with neural-network, transformer, RAG, agent, and MLOps projects;
- automated regression tests and behavioral benchmark definitions;
- one unified CLI: `python aion.py ...`.

## Core design rule

Every layer has a different job:

| Layer | Owns | Must not claim |
|---|---|---|
| Source | original evidence, authority, locators | learning order or learner mastery |
| Reference skill | compact on-demand source knowledge | complete curriculum or assessment validity |
| Content contract | official hierarchy, teaching content, practice, assessment alignment | learner-specific mastery |
| Study artifacts | one comprehensive guide per course/program: teaching, visuals, worked/model examples, practice, answers, revision, assessment rehearsal, and tutor grounding | evidence that the learner can perform |
| Runtime curriculum | prerequisite graph, outcomes, roadmap | source authority beyond its manifests |
| Learner state | attempts, feedback, reviews, mastery evidence | correctness without verification |

## Governed sessions (learner-side ledger)

Since 2026-08-23 the learner side carries the governed session lifecycle
(formerly the LifeOS engine's learning family — that system now delegates here;
this is its single home):

The canonical user-facing entrypoint is `python aion.py session-lifecycle`:

```bash
python3 aion.py session-lifecycle --workspace <ws> start --objective "..." --topic <topic-id>
python3 aion.py session-lifecycle --workspace <ws> submit --topic-id <id> --stage explanation --text "..."
python3 aion.py session-lifecycle --workspace <ws> evaluate --attempt-id A --score 0.85 --confidence 0.7
python3 aion.py session-lifecycle --workspace <ws> confirm --attempt-id A     # learner's explicit act
python3 aion.py session-lifecycle --workspace <ws> reject --attempt-id A --reason "..."
python3 aion.py session-lifecycle --workspace <ws> complete --note "..."
python3 aion.py session-lifecycle --workspace <ws> verify                     # tamper check
```

`evaluate` accepts scores in `[0.0, 1.0]`: `0.00 <= score < 0.30`
produces `not_passed`, `0.30 <= score < 0.60` produces `partial`, and
`0.60 <= score <= 1.00` produces `passed`. Every evaluation is a **proposal only**:
it remains `provisional` until the learner explicitly runs `confirm` or
`reject`. Confirmation appends a confirmed event and, when the attempt has a
topic and stage, writes evidence with `"confirmed": true` to
`progress/progress.json`; only a confirmed `pass` satisfies capability and
mastery gates. A confirmed partial or not-passed outcome may be retained as
non-passing evidence. Rejection records the learner's reason and never writes
capability evidence.

`submit` requires exactly one of `--text` and `--artifact`. Inline text is
limited to 20,000 characters. Artifact mode requires an existing regular file
of at most 10 MiB. The recorded SHA-256 is the lowercase hex digest of the
UTF-8 text or artifact bytes, and `response_bytes` records the bounded size.
The journal is append-only and hash-chained. Each event
stores `seq`, `ts`, `type`, `data`, `prev_hash`, and `hash`; `hash` covers
`seq|ts|type|json.dumps(data, sort_keys=True, ensure_ascii=False)|prev_hash`.
The first `prev_hash` is empty and later events link to the preceding hash.
`verify` re-walks the journal, recomputes hashes and links, prints an
`events`/`ok`/`problems` report, and exits non-zero when tampering is found.
At session close, provisional proposals are not promoted to progress; the
CLI reports their count as discarded while the journal and derived state keep
the audit history.

See `skills/governed-ledger/SKILL.md` and `schemas/ledger-session.schema.json`.

## Quick start

### 1. Install dependencies

```bash
cd learning-protocol
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

The tutoring runtime itself is standard-library only. The requirements install DOCX/PDF extraction, rendering support, and SymPy for the course compiler.

### 2. Validate the repository

```bash
python aion.py smoke
python aion.py courses-audit
```

The course audit reports content-contract structure separately from source reproducibility. Bundled German contracts are locally reproducible; imported university contracts may be marked `contract_only` until their named authorized source sets are supplied.

### 3. Initialize learner state

```bash
python aion.py workspace init ~/AionLearning --name "Your Name"
```

### 4. Create or inspect a course

```bash
python aion.py course list
python aion.py registry --workspace ~/AionLearning
python aion.py course bootstrap my_course --name "My Course" --type auto
```

Place sources under `input/my_course/`, complete `COURSE_PROJECT.md`, then run:

```bash
python aion.py course intake my_course
python aion.py course prepare my_course
```

The prepare stage produces a complete model handoff. A capable agent using `content-contract-authoring` writes `input/my_course/study_package.json`.

### 5. Validate, build, QA, and publish

```bash
python aion.py course pipeline my_course --workspace ~/AionLearning
```

The pipeline stops safely at the synthesis boundary when the content contract is absent. After the agent authors it, resume with:

```bash
python aion.py course pipeline my_course \
  --from-stage validate \
  --workspace ~/AionLearning
```

### 6. Install Agent Skills for an Agent Skills host

```bash
python aion.py skills install --skills-root ~/.agents/skills
```

Use `agents/kopfsprung-all-in-one.md` as the assistant Rules file, or deploy the specialist faculty from `agents/assistant-manifest.json`.

The shared `$learning-protocol` router and `$study-pack` adapter ship as skills
of the Learning app (`../skills/`), registered when the app is installed. The
copy-based installer is for explicit export compatibility, not the canonical wiring.

### 7. External AI tutors and living status

Use `scripts/tutor_handoff.py` to generate a state-aware tutor prompt and to
import a strict close-session report. Use
`scripts/render_learning_dashboard.py` to refresh the single living roadmap and
status document. See `docs/continuous-learning.md`.

The generated Python program uses one `Study_Guide.docx`: 18 foundation units
plus nine concrete continuation units, incorporating all 15
P00-P14 phases, 15 projects, advanced AI continuation, production gates, and
AI-assisted coding discipline. Canonical knowledge and dated research refreshes
remain under `knowledge/python-zero-to-ai/` and are copied into
`output/python/knowledge/` during publication.

## Repository map

```text
agents/                 persistent assistant Rules
skills/                 reusable Agent Skills
workflows/              operating procedures W00-W39
tools/                  deterministic study-pack compiler
scripts/                runtime, publication, audit, and release tools
input/<slug>/            source files, COURSE_PROJECT.md, study_package.json
output/<slug>/           generated learner documents and technical assets
knowledge/               canonical German/Python program knowledge and maps
schemas/                 learner, course, artifact, and pipeline contracts
workspace-template/      persistent learner-state template
domains/                 core and subject-domain routing manifests
integration/             book-to-skill, RAG, and MCP guidance/bindings
examples/                IU degree maps, source examples, sample lessons, reports
.claude/ and .codex/     host-specific compiler agents and skill entry points
```

## Course types

| Type | Primary teaching contract |
|---|---|
| `conceptual` | definitions, mechanisms, evidence, comparison, cases, retrieval, transfer |
| `procedural` | recognition, method selection, exact procedure, verified 1/2/3 example ladder, paper/code execution |
| `hybrid` | deep concepts plus representative verified applications |
| `language` | CEFR can-do, vocabulary, paradigms, pronunciation, dialogue, four-skill practice |

## Mastery standard

A topic progresses through:

```text
recognition → recall → explanation → guided execution
→ independent execution → transfer → delayed retention
```

A generated guide, correct assisted example, or statement of confidence never marks mastery. Durable mastery requires stored evidence.

## Main documentation

Document typography, spacing, color, emphasis, table, and render-QA rules are
defined in [`docs/design/document-output-standard.md`](docs/design/document-output-standard.md).

- `QUICKSTART.md` — installation and first course
- `ARCHITECTURE.md` — unified system architecture
- `PIPELINE.md` — complete source-to-mastery lifecycle
- `docs/unified-data-model.md` — contracts and stable IDs
- `docs/source-material-reconciliation.md` — how the supplied designs and source-edition conflicts were integrated
- `docs/course-contract-inventory.md` — structural validity versus local source reproducibility
- `docs/course-factory/operating-playbook.md` — operational detail
- `integration/book-to-skill/README.md` — optional source compiler
- `SECURITY.md` — source, parser, prompt-injection, rights, and state safety
- `docs/release/QUALITY-AUDIT.md` — release gates
- `docs/release/BUILD-REPORT.md` — unified build inventory, validation evidence, and release boundaries
- `docs/integrations/LEARNING_MCP_MAP.md` — domain-to-MCP ownership, binding status, and activation boundary

The complete documentation map is in [`docs/README.md`](docs/README.md). Current
architecture, operations, course-factory, integration, quality, release, and
historical material are separated there. Root `ARCHITECTURE.md` and
`PIPELINE.md` remain stable compatibility entrypoints.

## Limits

The framework can make source processing, teaching, assessment, and progress tracking substantially more systematic. It cannot guarantee mastery merely because it is installed. Mastery still depends on source quality, learner effort, practice, feedback, transfer, and retention; the system is designed to measure those rather than assume them.


## Unified visual-guide output (2026-09-05)

The default learner output is one offline, self-contained `Study_Guide.html` per course/program, built by `aion course build <slug>` through `tools/guide_html/` and refused by `tools/guide_coverage.py` when any contract text is missing from the page. `Study_Guide.docx` is the Word export (`aion course build <slug> --format docx`) and keeps its locked-toolchain gate. The glossary and notation precede lessons. Teaching, full worked examples, independent practice, assessment, separated hints/answers, revision, diagrams, graphs, concept maps and AI/voice tutor grounding belong in the same document. Technical contracts, visual specifications, SVG/PNG assets, source manifests, verification logs and prior versions stay under `assets/`. Explicit legacy component exports remain compatibility tools, not the default delivery. See `docs/unified-visual-guides.md`.

## Annotated reading and practice studios (2026-09-06)

The canonical and portable generators now support source-preserving reading views, warm semantic highlights, short teaching notes, native Python syntax colour, and wider vocabulary tables. New German/Python studios are maintained under their knowledge programs. See `docs/design/annotated-reading-standard.md`; run `python tools/learning_design.py --apply` to apply the maintained design/extension metadata, then the ordinary build commands. These commands do not change learner state.

## Claim evidence and model knowledge

Use [the model-knowledge and evidence policy](docs/MODEL_KNOWLEDGE_AND_EVIDENCE.md). Model memory is useful for authoring, not proof. Source-only and authorized research expansion are separate modes. `research_sources.json` validation is metadata-only. The new claim ledger records exact targets, retained passages, review scope, inference and uncertainty; partial evidence remains visibly partial.


## Declared completeness and practical implementation

See `docs/COMPLETENESS_AND_LEXICAL_REQUIREMENTS.md`. German metadata is explicit and unknown values are not guessed. Python includes complete maintained manual-model and transactional-storage implementations; the capability map names remaining systems, full-stack, large-model and research depth rather than claiming mastery from page count. Source transcription, reviewed support, code execution and learner competence remain distinct.

## Grounded gap-review loop

Every unified build now emits `assets/gap-review/` for an authorized model/author to inspect missing prerequisites, practical depth, lexical metadata and unassessed claims. It includes a blind-spot check beyond deterministic rules. No hidden model/network call occurs. See `docs/GROUNDED_GAP_REVIEW.md` for bounded requests, response validation and the optional pipeline stop. The vocabulary supplement adds 23 genuinely new source-traceable terms and three contextual studios; incomplete older records remain explicit.

## German catalogue and section completion

See `docs/GERMAN_LEVEL_CATALOGUE.md` for shared glossary/lesson/reference word tables, exact A1–B2 inventories and remaining lexical review gaps. See `docs/SECTION_PROGRESS.md` for saved checkboxes, unit/overall counters and the optional complete offline HTML reading edition. These are completion records, not mastery certification.

## Complete offline navigation

The current HTML profile preserves PDF answer, return-to-question, contents and reference links, with hash-bound saved-copy and zoom behavior. See [reader navigation](docs/READER_NAVIGATION.md). These are review editions; navigation acceptance does not certify the teaching content.

## Narrated learning explainers

Use [the local media workflow](docs/learning-media/README.md) to author source-bound cartoon teaching cards, synthesize explicit local narration, render timed captions and review a candidate in Learning. [Asset status](docs/learning-media/ASSET_STATUS.md) distinguishes reusable templates from completed courses. [Update safety](docs/learning-media/UPDATE_SAFETY.md) and [bounded backups](docs/learning-media/BACKUP.md) explain what source updates preserve.
