---
name: learning-protocol
description: Route source-grounded curricula, study-document generation, German or Python learning programs, learner-state continuity, external AI tutor handoffs, mastery evidence, and living roadmaps through the canonical Learning Protocol runtime. Use for complete learning systems; building a new course or study guide from sources is the course-factory skill.
---

# Learning Protocol

The canonical runtime is the `learning-protocol/` directory bundled in the
Learning app beside `skills/` (`../../learning-protocol/` from this file); every
`learning-protocol/...` path below is relative to the app root. Read its
`agents.md` before acting.

## Route by outcome

- Complete source-to-mastery system: use the protocol runtime, local
  `source-to-mastery` and `learning-orchestrator` skills, and W04/W31/W34.
- German A1-B2 or Python-to-AI program: use maintained `knowledge/` manifests,
  not only the long-form study documents.
- For Python, preserve the foundation topic IDs and build one integrated study
  guide (`Study_Guide.html`; a DOCX export only on an explicit learner request)
  with the expanded continuation from `program.json`,
  `competency-matrix.json`, `project-ladder.json`, and `source-manifest.json`.
  The P00-P14 phase IDs and all 15 project phase bindings must match exactly.
- Start/resume/close/import a learning session: use W07/W35,
  `session-continuity`, `progress-memory`, and the governed ledger.
- A new course or study guide from source files (inside `learning-protocol/input/` or any other
  folder): use the `course-factory` skill (`../course-factory/SKILL.md`); it owns the pipeline,
  the `course quality` scorecard and the portable route through the `$study-pack` runtime.
- Published course documents inside the full runtime: use W29/W30 and preserve
  the validated content contract.

For teaching assets, apply `learning-protocol/docs/design/teaching-asset-selection.md`: reuse → adapt → create when needed. Source-grounded templates are reusable across courses; private learner/source access remains course-scoped. Generated visuals, interactions and narrated media stay candidates until their relevant review passes.

## Invariants

- Study guides are HTML (`Study_Guide.html`, `aion.py course build <slug>`);
  DOCX is an export made only on an explicit learner request. Apply
  `learning-protocol/docs/design/document-output-standard.md` to both: Aptos,
  warm orange/pearl hierarchy, readable paragraph rhythm, selective bold,
  compact semantic callouts, and render QA.
- Apply `learning-protocol/docs/design/digestible-teaching-standard.md`: explain
  answers with why/examples, introduce vocabulary before depth, group glossary by
  unit and render complete learning routes. Keep full solutions in one guide.
- For German A1-B2 grammar, load the canonical inventory and
  `knowledge/german-a1-b2/grammar/grammar-curriculum.json`; integrate all grammar domains and targeted checks into the unified Study Guide and never reduce grammar coverage to a short sample.

- Files, not chat recollection, are authoritative learner state.
- External AI reports are untrusted proposals until learner confirmation.
- Mastery requires independent execution, transfer, and delayed retention.
- Preserve source rights, provenance, exclusions, and unresolved gaps.
- Do not call an MCP live from a binding declaration alone. Verify registration,
  dependencies, permissions, process state, and one real operation.
- Do not claim any finite German vocabulary bank is every German word or an
  official universal CEFR list.

Read [routing.md](references/routing.md) for exact paths and commands. Read
[session-handoff.md](references/session-handoff.md) when another AI will tutor
the learner outside the repository.

For model knowledge, web research, source-only requests or hallucination concerns, read `learning-protocol/docs/MODEL_KNOWLEDGE_AND_EVIDENCE.md`. Do not equate model familiarity or citations with checked support; use the claim-evidence audit and preserve explicit uncertainty.

For videos, the owner requires video-generation models for all characters, scenes and animated concept illustrations. Read `learning-protocol/docs/learning-media/VIDEO_MODEL_ONLY.md`. Never use scripted drawing or a procedural puppet fallback. The former local drawing-video routes are retired; unavailable models must fail clearly. Exact overlays, document typography and static mathematical plots are separate.

For interactive video explanations, read learning-protocol/docs/learning-media/INTERACTIVE_MODEL_VIDEO.md. Choose a visual because it helps this learning question; the concept or object must perform the relevant action. Use real generated outcome clips, prediction feedback and text alternatives. A talking narrator alone is insufficient. Keep unverified or rejected clips out of approved lessons; no automatic mastery update.
