# Research-backed curriculum contracts

Learning Protocol supports supplied-source courses and researched curricula. A
researched curriculum is used when the learner has a broad capability goal but
no complete authorized coursebook. It synthesizes a teachable progression from
authoritative public references without presenting that synthesis as an
official curriculum.

## Required files

- `COURSE_PROJECT.md`: scope, learner, target, outputs, hierarchy, exclusions;
- `research_sources.json`: machine-checkable authority and claim manifest;
- `AUTHORITATIVE_RESEARCH.md`: source notes and curriculum decisions;
- `study_package.json`: complete teaching and assessment contract;
- optional legally redistributable local reference files.

`research_sources.json` is validated by
`tools/validate_research_sources.py`. Each source has an identifier, title,
owner, URL, authority class, access date, and claims. Every claim is marked
`direct` or `inference` and names where it is used.

## Authority rule

Use current official standards, normative documentation, official product or
library documentation, official assessments, and primary research before
secondary commentary. An official source may define outcomes without defining a
curriculum. CEFR defines proficiency descriptors; a German grammar order,
vocabulary schedule, weekly plan, and project ladder are curriculum inferences.
Python documentation defines behavior; the zero-to-ML phase order and hour
estimates are curriculum inferences. Preserve that distinction.

## Minimum contract

A comprehensive researched program includes the target learner, prerequisites,
exclusions, cumulative phases, planning estimates, prerequisite-aware units,
concepts and misconceptions, worked examples, deliberate practice, cumulative
projects, spaced review, remediation, independent gates, a final defense, an
AI-use policy, source references, and unresolved or excluded material.

The learner owns specifications, acceptance criteria, test oracles, dependency
and security decisions, and final explanations. An assistant may tutor or make
bounded edits according to the course permission ladder, but it does not award
mastery. Cold production, explanation, independent execution, transfer, and
delayed checks are required evidence.

## Build

```bash
python3 scripts/build_researched_learning_paths.py
python3 tools/validate_research_sources.py input/<slug>/research_sources.json
python3 coursepack_cli.py validate <slug>
python3 coursepack_cli.py build <slug>
```

The CLI and pipeline automatically validate a present research manifest. The
builder copies it into output assets so the published pack retains its authority
trail. Publication additionally requires valid contracts, labeled inferences,
observable gates, verified executable material, rendered page-level visual QA,
and no pseudo-LaTeX or internal-path leakage.

## Claim evidence and model knowledge

Use [the model-knowledge and evidence policy](MODEL_KNOWLEDGE_AND_EVIDENCE.md). Model memory is useful for authoring, not proof. Source-only and authorized research expansion are separate modes. `research_sources.json` validation is metadata-only. The new claim ledger records exact targets, retained passages, review scope, inference and uncertainty; partial evidence remains visibly partial.
