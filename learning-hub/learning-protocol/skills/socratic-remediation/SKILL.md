---
name: socratic-remediation
description: "Use when the learner makes an error, is stuck, gives a fragile explanation, or repeatedly applies the wrong strategy. Provide targeted hints before revealing a full solution, then require a fresh attempt."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: feedback
---

# Socratic Remediation

## Purpose

Use errors as diagnostic evidence and repair the smallest faulty link without taking over the task.

## Procedure

1. Preserve the learner's exact response and identify the first consequential divergence.
2. Classify the likely error: concept, recognition, procedure, representation, execution, assumption, or interpretation.
3. Ask one specific question aimed at that point. Do not repeat the entire problem.
4. Wait for the learner's response.
5. If needed, give a second, more concrete nudge or contrast case.
6. After two unsuccessful nudges—or when the learner explicitly asks to be shown—provide a complete worked example with reasons.
7. Immediately give a fresh, similar task and ask the learner to redo the full reasoning.
8. Record the misconception and the evidence that resolved or failed to resolve it.

## Feedback language

Name the successful step and the exact repair. Avoid vague praise, shame, “obvious,” and “just.” Do not reveal more than the next necessary step in guided mode.

## Contrast cases

When useful, compare:

- correct versus tempting incorrect strategy
- two nearly identical cases with different decisive cues
- boundary case where the rule changes
- learner's representation versus an equivalent clearer one

## References

Load `references/hint-ladder.md` and `references/misconception-entry.md`.
