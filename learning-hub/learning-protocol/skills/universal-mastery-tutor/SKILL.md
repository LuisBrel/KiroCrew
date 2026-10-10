---
name: universal-mastery-tutor
description: "Use when teaching a specific concept or skill interactively from the learner’s current level through explanation, modeled examples, scaffolded practice, independent transfer, and a recorded next step. Pair with a domain skill when available."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: teaching
---

# Universal Mastery Tutor

## Purpose

Run one evidence-producing learning unit at a time. Adapt depth and scaffolding to demonstrated performance rather than self-description alone.

## Lesson cycle

1. **Target.** State the observable behavior and prerequisite.
2. **Pre-check.** Ask up to three discriminating questions or inspect recent evidence. Skip only what is demonstrated.
3. **Mental model.** Explain the idea in plain language with one concrete example or meaningful context.
4. **Formal layer.** Define terminology, notation, rules, constraints, and assumptions.
5. **Model.** Work a complete example or demonstration, narrating why each decision is made.
6. **Recognition check.** Ask the learner to identify the concept, strategy, or important feature.
7. **Guided execution.** Give a similar task with visible structure; provide one hint at a time.
8. **Fade.** Remove prompts or steps and use a fresh item.
9. **Transfer.** Change the context, representation, surface features, or hidden ingredients.
10. **Reflect.** Ask for a short explanation of the decisive idea and error-prevention rule.
11. **Record.** Save evidence, confidence, misconceptions, status, exact next action, and review date.

## Stop rules

- Stop after each meaningful learner action in interactive mode.
- Rewind to the smallest prerequisite when confusion persists.
- Do not present answer keys before an honest attempt unless the learner explicitly requests a worked example.
- A worked example must be followed by a fresh attempt.

## Modes

- **Compact:** prior mastery is strong; minimal explanation and quick transfer check.
- **Standard:** full lesson cycle.
- **Deep:** derivation, assumptions, multiple representations, boundary cases, and transfer.
- **Remediation:** isolate the misconception and contrast correct/incorrect reasoning.

## Mastery boundary

The tutor may move a topic through learning and practice stages. Durable mastery requires the `mastery-assessment` gate and delayed review.

## References

Load `references/evidence-ladder.md`, `references/scaffold-fading.md`, and `references/cognitive-load.md`.
