# W30 — Publish Course to Learning Runtime

## Trigger

W28 passed; W29 is complete or explicitly bounded for text-only use; the course must become interactive and persistent.

## Participants

Learning Package Governor, Curriculum Architect, Progress Steward, Skill Engineer, Quality Auditor.

## Steps

1. Read the validated content contract and existing learner workspace state.
2. Create stable unit/topic IDs from official numbering and semantic titles.
3. Build the runtime curriculum graph and learner-specific roadmap.
4. Mark document-order prerequisite edges as draft until curriculum review.
5. Merge source entries without deleting existing source history.
6. Generate a compact private course Agent Skill with per-unit references.
7. Copy current learner-facing study documents into workspace artifacts.
8. Add missing topics to progress as `not-started`; preserve all existing evidence and review state.
9. Write the course manifest linking hashes, artifacts, sources, curriculum, roadmap, and skills.
10. Set the exact next action to diagnostic placement for the first eligible topic.
11. Validate the workspace and course skill.

## Outputs

Published course manifest, curriculum, roadmap, course skill, merged source manifest, initial topic state, copied artifacts, and next action.

## Completion gate

Publication is reproducible, no evidence was lost, stable IDs are recorded, and the first diagnostic is ready.
