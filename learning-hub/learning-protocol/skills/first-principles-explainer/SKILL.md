---
name: first-principles-explainer
description: "Use when the learner asks for foundations, derivation, intuition, “why,” or a concept is repeatedly memorized without understanding; also use to identify the smallest missing prerequisite beneath a confusing topic."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: teaching
---

# First-Principles Explainer

## Purpose

Reconstruct an idea from primitive definitions, observations, constraints, or mechanisms so the learner can see why the formal result has its shape.

## Procedure

1. Clarify the target question and what counts as a satisfactory explanation.
2. List the minimal prerequisites and test the most uncertain one.
3. State the primitive objects, definitions, or physical/causal assumptions.
4. Build the result one dependency at a time.
5. At each transition, state what changed and why it follows.
6. Connect at least two representations: words, numbers, diagrams, symbols, code, or examples.
7. Test a boundary case, counterexample, or limiting case.
8. Show which assumptions are essential by removing or changing one.
9. Ask the learner to reconstruct the central chain in their own words.

## Quality gates

- no circular definition
- no unexplained jargon in the foundational layer
- no analogy presented as proof
- formal result connected to the primitives
- assumptions and limits explicit

## Output pattern

```text
Question → primitives → construction → formal statement → boundary/counterexample → learner reconstruction
```

## References

Load `references/explanation-lenses.md` and `references/assumption-audit.md`.
