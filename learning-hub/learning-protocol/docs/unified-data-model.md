# Unified Data Model

## Canonical records

| Record | Location | Purpose |
|---|---|---|
| Course project | `input/<slug>/COURSE_PROJECT.md` | official hierarchy, course type, assessment configuration, source policy |
| Intake manifest | `output/<slug>/assets/intake/manifest.json` | every source, status, hash, extraction/transcription result |
| Content contract | `input/<slug>/study_package.json` | single structured teaching and assessment source |
| Validation report | `output/<slug>/assets/validation_report.json` | deterministic content-gate result |
| Build/render reports | `output/<slug>/assets/` | reproducibility and page-level QA evidence |
| Curriculum | `<workspace>/curricula/<slug>.json` | topic graph, outcomes, source locators, draft prerequisites |
| Roadmap | `<workspace>/roadmaps/<slug>.json` | sequence, milestones, effort ranges, risks, recalibration policy |
| Course manifest | `<workspace>/courses/<slug>/course-manifest.json` | hashes and links across all course layers |
| Course skill | `<workspace>/skills/course-<slug>/` | compact runtime instructions and per-unit references |
| Progress | `<workspace>/progress/progress.json` | status, evidence IDs, confidence, review state, exact next action |
| Review queue | `<workspace>/reviews/review-queue.json` | spaced retrieval scheduling |
| Session receipt | `<workspace>/sessions/` | objective, evidence, unresolved issues, continuation |

## Stable IDs

Published topic IDs use:

```text
<course-slug>:u<official-unit>:s<official-section>:<semantic-title>
```

The official numbers provide edition continuity; the semantic suffix protects against accidental collisions. During updates, preserve IDs when meaning is unchanged and mark changed nodes `review_required`.

## Source identity

Source IDs use course slug plus normalized filename. Hashes record exact file versions when present. A referenced source absent from the portable repo receives `sha256: unavailable` and `ingestion_status: needs-review` rather than a fabricated hash.

## Evidence separation

The following are not evidence of learner mastery:

- source extraction success;
- a generated book skill;
- a validated content contract;
- a built Study Guide;
- a worked example observed with support;
- learner confidence or a verbal claim.

Mastery evidence is stored only as learner attempts with stage, result, support used, artifact, source version, and timestamp.

## Draft prerequisite edges

Publication preserves official document order as a conservative draft sequence. The Curriculum Architect reviews whether each edge is genuinely conceptual, procedural, representational, tool-based, linguistic, or experiential. This avoids treating chapter order as proof of prerequisite order.

## Course manifest integrity

The course manifest binds:

- content-contract hash;
- source IDs;
- curriculum and roadmap IDs;
- topic/unit counts;
- generated skill path;
- optional book-to-skill path;
- all artifact paths, sizes, and hashes;
- publication time and warnings.

It is the root for update diff and reproducible release.
