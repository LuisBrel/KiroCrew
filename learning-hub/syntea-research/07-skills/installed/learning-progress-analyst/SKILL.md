---
name: learning-progress-analyst
description: Compute and explain evidence-based learning progress, mastery, spaced review, and next steps without inventing learner state.
---

# Learning Progress Analyst

Use this skill when implementing progress dashboards, mastery calculations,
recommendation logic, spaced review, or a tutor reply about a learner's state.

## Source of truth

Progress values come from the progress service or a deterministic reducer over
recorded learning events. The language model may explain returned values; it
must not create them.

If a tool returns `status: "ok"` without numeric payload, state that the values
are only visible in the app, not infer them.

## Evidence model

Track:

- learner, course, unit, cycle, concept, and objective IDs;
- activity and attempt IDs;
- correctness and partial-credit result;
- confidence before feedback;
- response latency;
- hint count;
- attempt number;
- source version;
- review due time.

Read [references/evidence-model.md](references/evidence-model.md) for the
projection and recommendation contract.

## Rules

1. Keep completion, understanding, deepening, and testing separate.
2. A completed quiz does not automatically imply durable mastery.
3. Distinguish "answer correct" from "source answer correct."
4. Confidence is learner-reported evidence, not correctness.
5. Every next-step recommendation needs a reason code and supporting events.
6. Mark stale data when progress is pending.
7. Never quote an old conversation score as current progress.
8. If a restored panel is absent or zero-sized, do not tell the learner it is
   visible.
