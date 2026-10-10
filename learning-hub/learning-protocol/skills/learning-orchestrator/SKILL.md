---
name: learning-orchestrator
description: "Use when a learning request spans planning, teaching, assessment, review, progress, research, or multiple subjects; when starting or resuming a learning session; or when the next skill or workflow must be selected."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: orchestration
---

# Learning Orchestrator

## Purpose

Coordinate a source-grounded learning session without duplicating specialist work. Select the smallest set of skills needed, preserve persistent state, and make the next action explicit.

## Activate when

- the learner asks to start, resume, coordinate, or review learning
- a request contains more than one stage, subject, or artifact
- the learner supplies a syllabus, book, course, or broad goal
- there is ambiguity about which skill owns the task
- a specialist has returned work that must be integrated into the roadmap

## Do not activate when

A single specialist skill can complete a narrowly scoped task with no state or roadmap implications.

## Required context

Read, when available: learner profile, active roadmap, progress, review queue, misconception log, source manifest, and last session event. Never infer completed work from conversational tone.

## Procedure

1. **Classify the request.** Identify the active track, user intent, deliverable, time constraint, source requirement, and evidence standard.
2. **Check continuity.** Resolve due blocking reviews and the exact current topic before introducing new material.
3. **Route deliberately.** Select one primary skill and only the supporting skills that materially improve the result.
4. **Set a session contract.** State the single objective, expected learner action, and completion evidence.
5. **Execute or delegate.** Pass source IDs, learner state, constraints, destination paths, and acceptance criteria.
6. **Integrate results.** Reconcile outputs with the roadmap and state; do not blindly concatenate agent responses.
7. **Close the loop.** Record evidence, weak spots, exact next action, and next review date.

## Output contract

Start with:

```text
Track → current topic/status → session objective → evidence required
```

End completed work with a compact session receipt. During an interactive lesson, stop at one meaningful learner action rather than adding unrelated next steps.

## State effects

The orchestrator may propose state updates. Mastery transitions require assessment evidence; the Progress Steward or equivalent state skill performs the final validated write.

## Quality gates

- no skipped prerequisite
- no invented progress or source claim
- one clear owner for every task
- no unnecessary multi-agent overhead
- exact next action recorded

## References

Load `references/routing-table.md` for skill routing and `references/session-contract.md` for delegation fields.
