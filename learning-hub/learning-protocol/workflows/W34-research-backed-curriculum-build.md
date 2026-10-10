# W34 - Research-backed curriculum build

## Purpose

Create a source-grounded program when the learner has a capability goal but no
complete authorized coursebook. The workflow emits the canonical Word study pack
while preserving the boundary between direct claims and curriculum inference.

## Procedure

1. Define the learner, terminal capability, exclusions, and final defense.
2. Research standards, official references, assessments, pedagogy, safety, and
   production practice in parallel, preferring primary sources.
3. Record owner, URL, authority, access date, claims, evidence type, and use in
   `research_sources.json`.
4. Write `AUTHORITATIVE_RESEARCH.md` with conflicts, limits, and curriculum
   choices. Never imply that an authority prescribed a custom order or estimate.
5. Design backward from terminal performance: prerequisites, phases, sections,
   cumulative projects, spaced review, remediation, gates, and final defense.
6. Author one `study_package.json` feeding one comprehensive illustrated Study Guide.
7. Validate the source manifest before the content contract.
8. Build artifacts and preserve the manifest in output assets.
9. Render each DOCX, inspect every page, repair layout defects, scan OOXML, and
   rerender any changed document.
10. Publish only after independent gates and source boundaries are explicit.

## Failure conditions

- model memory is the only source for a substantive claim;
- secondary summaries replace available official documentation;
- inferred sequences or estimates are presented as official mandates;
- projects do not integrate prior phases;
- assistant-supported output is treated as mastery;
- ML preprocessing or feature construction crosses a split boundary;
- documents are delivered without page-level render inspection.

`scripts/build_researched_learning_paths.py` is the maintained German A1-B2 and
Python zero-to-ML/AI reference author.

## Claim evidence and model knowledge

Use [the model-knowledge and evidence policy](../docs/MODEL_KNOWLEDGE_AND_EVIDENCE.md). Model memory is useful for authoring, not proof. Source-only and authorized research expansion are separate modes. `research_sources.json` validation is metadata-only. The new claim ledger records exact targets, retained passages, review scope, inference and uncertainty; partial evidence remains visibly partial.
