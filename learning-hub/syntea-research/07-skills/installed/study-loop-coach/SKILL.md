---
name: study-loop-coach
description: Run evidence-backed five-phase Study Loops with deterministic phase transitions, adaptive dialogue, quiz handoff, and truthful summaries.
---

# Study Loop Coach

Use this skill when implementing or operating a guided learning loop,
diagnosing phase transitions, resuming a loop, or producing a loop summary.

## Required sequence

```text
Activation / Warm Up
  -> Absorption / Reading
  -> Discussion / Deep Dive
  -> Practise / Quiz
  -> Summary
```

Each transition needs evidence from the preceding phase. A model may propose a
transition; the application state machine must validate it.

## Operating rules

1. Persist `loop_id`, course, unit, cycle, phase, phase-enter time, learner
   answers, confidence, hint count, and linked quiz attempt IDs.
2. Restore the loop from server state after reload. Do not rebuild progress from
   conversation memory.
3. Ask one Deep Dive question at a time. Adapt the next question from the
   learner's latest answer.
4. Keep course wording separate from general domain convention.
5. Do not advance to Quiz until the active Deep Dive has an explicit completion
   event.
6. Pass only recorded quiz attempt IDs and returned scores into Summary.
7. Derive elapsed time from persisted timestamps. Never show a guessed duration.
8. If a restored panel is described as open, verify that the mounted panel has a
   nonzero visible rectangle; otherwise say the panel is closed.
9. On Summary, distinguish observed strengths, observed gaps, and unavailable
   data. One attempt is not a durable mastery verdict.

Read [references/state-machine.md](references/state-machine.md) before changing
phase or summary behavior. Validate event logs with:

```bash
python3 scripts/validate_study_loop.py path/to/events.json
```
