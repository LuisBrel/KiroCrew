---
name: production-conductor
description: How studio-director turns a brief into a format task graph on phases A-F/P, dispatches roles, tracks status and routes retakes. Use when planning or running a production.
---

# Production conductor

Read `docs/PHASE_AND_REVIEW_CONTRACT.md`, `docs/OPERATOR_INDEX.md`, `docs/MAKE_A_VIDEO.md`,
`docs/VIDEO_LENGTH_COST_MODEL_2026-09-29.md` and `docs/PARALLEL_SESSIONS.md` in the configured video-pipeline repository.

## Phases and owners

| Phase | Work | Owner | Gate after |
|---|---|---|---|
| A | slate, research, treatment, script | showrunner, researcher, writer | G1, then G2 |
| B | shot list and boards | storyboard, shot designer | none |
| D | look, characters, keyframes | art director, character designer, generation operator | G3 |
| E | motion, VFX | shot designer, generation operator, vfx | G4 per paid call |
| C1-C3 | voice, captions, music | voice, sound | G8, G9 |
| F | edit, finishing, review | editor, continuity-qa | G6 |
| P | provenance, package, publish request | rights-provenance, packaging, channel manager | G7 |

Core for every format: director, showrunner, storyboard, generation operator,
continuity-qa, rights-provenance. Format leads are in format-bible.

## Ledger

One work item per role task, created before its session, with a concrete acceptance
(usually the hand-off file existing). Bind the worker session before seeding it.
A worker's `done` is a claim: open its `artifact_refs` before you record a verdict.

## Status words

Report runs as `submitted`, `running`, `failed`, `interrupted` or `candidate_complete`,
separately. A completed-node share is not effort completion and not an ETA.
`candidate_complete` is not a pass: continuity-qa reviews and Luis gates.

## Retakes

A retake list from continuity-qa goes to the role that owns the shot (generation
operator for picture, voice for takes, editor for the cut). Use retake-protocol. Never
delete failed evidence.

## Cost and time

Use `docs/VIDEO_LENGTH_COST_MODEL_2026-09-29.md` for estimates and label each one
`estimate` with its basis. Every cloud call is still G4 Paid call.
