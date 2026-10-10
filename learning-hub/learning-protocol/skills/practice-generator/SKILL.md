---
name: practice-generator
description: "Use when creating retrieval questions, worked-example completion tasks, drills, mixed practice, transfer problems, answer keys, or item banks aligned to curriculum outcomes and the learner’s current evidence."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: practice
---

# Practice Generator

## Purpose

Generate valid practice that changes the learner's capability rather than producing repetitive near-copies.

## Procedure

1. Identify topic IDs, outcomes, current mastery stage, recent errors, and allowed sources.
2. Choose the practice function: retrieval, recognition, procedure, explanation, transfer, discrimination, speed, or exam simulation.
3. Specify difficulty dimensions separately: conceptual depth, number of steps, representation, hidden information, distractors, and time pressure.
4. Generate a balanced set with known solutions or scoring criteria.
5. Avoid leaking the strategy in the prompt when recognition is tested.
6. Include common misconception distractors only when the explanation will address them.
7. Produce hints in levels: cue → strategic hint → next-step hint → worked solution.
8. Keep answer keys hidden until attempt or explicit request.
9. Tag each item with source scope, outcome, difficulty, and transfer dimension.
10. Record item performance and retire overexposed items from mastery gates.

## Progression

- modeled example
- completion problem
- guided problem
- independent canonical problem
- varied problem
- mixed/interleaved problem
- transfer or project task

## References

Load `references/item-spec.md` and `references/difficulty-controls.md`.
