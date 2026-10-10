# KCE Personalized Dashboard

- **Category:** knowledge
- **Action level:** A0
- **Risk:** low
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** false

## Purpose

Derive a learner-facing view of reviewed knowledge, curricula, prerequisites, review obligations, limitations, conflicts and demonstrated capability.

## Preconditions

Only ambiently inspectable, non-sealed canonical records are used. The result is a read-only view and does not create capability evidence.

## Output

A non-gamified dashboard with domain maps, prerequisite-aware curriculum states, a bounded review queue, personalized digest next actions, source-status observations and explicit uncertainty.

## Failure behavior

Never expose an overall score, streak, leaderboard or completion percentage. Never equate a published digest with human mastery.
