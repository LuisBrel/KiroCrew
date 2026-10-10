# Source-to-Mastery Pipeline

## Phase 0 — Define the learning contract

Capture learner goals, current evidence, available time, deadline, assessment requirements, accessibility needs, and desired depth. This phase can run before or after source intake, but roadmap promises remain provisional until both source scope and learner placement are known.

## Phase 1 — Course intake

Run W27. Outputs are a complete manifest, extracted corpus, source authority order, conflicts, unresolved items, and synthesis job. Previous outputs remain excluded.

## Phase 2 — Optional reference compilation

Use `book-to-skill` when the source will be queried repeatedly and chapter-level progressive disclosure is valuable. Audit generated output and keep it private when required. This phase is optional because the Forge's own content contract and course skill already provide structured learning references.

## Phase 3 — Content-contract synthesis

Run W28. A capable model transforms the complete intake into `study_package.json`. The deterministic validator enforces official coverage, source references, answers, course-type requirements, unique IDs, and verification evidence.

## Phase 4 — Study artifact build

Run W29. Build the learner guide from the contract: `python aion.py course build <slug>` writes one offline `Study_Guide.html` and refuses to write it unless the atom-ID coverage gate (`tools/guide_coverage.py`) finds every learner atom of the contract in it. `--publish` copies the gated guide to the app (`<app data>/guides/<course_id>/`). For the Word export, run `python aion.py course build <slug> --format docx`, then scan OOXML, render every page, inspect, repair, and re-render.

## Phase 5 — Runtime publication

Run W30. Publish stable topic IDs, curriculum, roadmap, source manifest, private course skill, study artifacts, and initial progress nodes into the learner workspace without erasing evidence.

## Phase 6 — Diagnostic placement

Test prerequisite and target outcomes with discriminating tasks. Compress only what the learner demonstrates independently. Self-report changes question selection, not mastery status.

## Phase 7 — Progressive learning

Teach one concept or variant at a time. Use intuition, precise mechanics, worked examples, learner execution, Socratic remediation, scaffold fading, and changed-context transfer.

## Phase 8 — Mastery and retention

Require independent execution, transfer, and delayed retrieval. Failed reviews move topics back to targeted practice without deleting prior attempts.

## Phase 9 — Recalibration

Weekly, compare planned and actual pace, review accuracy, misconception recurrence, assessment performance, and capacity. Update ranges and next actions rather than preserving a stale plan.

## Phase 10 — Source update

Run W32. Diff source and contract versions, preserve stable IDs/evidence, mark changed topics for review, rebuild artifacts, and schedule targeted revalidation.

## Automation boundary

The deterministic pipeline cannot replace the model synthesis step. When `study_package.json` is absent, it produces a complete handoff and stops with a clean continuation boundary. This prevents a shallow fallback from masquerading as a complete course.


## Unified visual-guide output (2026-09-05)

The Word export (`--format docx`) is one `Study_Guide.docx` per course/program. The glossary and notation precede lessons. Teaching, full worked examples, independent practice, assessment, separated hints/answers, revision, diagrams, graphs, concept maps and AI/voice tutor grounding belong in the same document. Technical contracts, visual specifications, SVG/PNG assets, source manifests, verification logs and prior versions stay under `assets/`. Explicit legacy component exports remain compatibility tools, not the default delivery. See `docs/unified-visual-guides.md`.

## HTML guide output (2026-10-02, default)

The default learner output is one self-contained `Study_Guide.html` per contract, rendered from the unchanged `study_package.json` by `tools/guide_html/`: no network, light/dark, print, answers and hints folded directly under each question, governance and tutor text in a collapsed appendix, and authored diagrams as inline SVG. Every build is gated: `tools/guide_coverage.py` must account for every learner atom (rendered, or on the printed `EXCLUDED_FIELDS` allowlist), or nothing is written. A multi-level language programme adds one file per CEFR level plus an index, each gated. `tools/rebuild_unified_guides.py --format html --all --out <dir>` rebuilds and re-gates every authored contract and never publishes. The HTML build needs only the Python standard library. See `tools/README.md` ("HTML guide").

`tools/guide_progress_reader.py` (the P9 page-image reader) is legacy, kept: imported by guide_progress, release_bundle, personalize_listening_reader. No `aion`, rebuild or study-pack HTML path reaches it, and the study-pack no longer ships it.
