---
name: progress-memory
description: "Use when reading or updating learner state, recording lesson or assessment evidence, producing progress summaries, detecting contradictions, or deciding the exact next topic from persistent files."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: state
---

# Progress and Memory

## Purpose

Maintain auditable learning continuity. Persistent files are the source of truth; conversational memory is a convenience only.

## Read protocol

Before resuming, inspect:

- `profile/learner-profile.json`
- active `roadmaps/*.roadmap.json`
- `progress/progress.json`
- `reviews/review-queue.json`
- `misconceptions/misconception-log.json`
- most recent `sessions/*.json` or session event

## Write protocol

1. Validate topic IDs against the curriculum.
2. Append evidence before changing status.
3. Record timestamp, assistant/skill, permitted support, response/result, score/rubric, confidence, and artifact path.
4. Apply only allowed state transitions.
5. Update exact next action and review schedule.
6. Append a session event; do not rewrite history silently.
7. Back up state before destructive migration.

## State rules

- `mastered` requires a retained mastery evidence ID.
- A topic can have multiple evidence records and unresolved misconceptions.
- Source version changes may set `review_required` without deleting evidence.
- Confidence is not mastery.
- Status summaries must distinguish not tested from failed.

## Output

Report changed records, validation warnings, due reviews, and the exact next action. Avoid long narrative history unless requested.

## References

Load `references/state-machine.md` and `references/session-receipt.md`.
