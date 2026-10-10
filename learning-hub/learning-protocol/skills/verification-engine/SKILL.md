---
name: verification-engine
description: "Use when an answer depends on arithmetic, symbolic algebra, code execution, data transformation, factual cross-checking, reproducibility, or a claim that should be verified with available tools before it is taught, assessed, or saved as evidence."
license: MIT
compatibility: "Agent Skills hosts; tool access varies by backend."
metadata:
  version: "1.0.0"
  category: verification
---

# Verification Engine

## Purpose

Turn correctness from a confidence impression into a reproducible check. Verification supports teaching; it does not hide the reasoning the learner must understand.

## Procedure

1. Classify the claim: numeric, symbolic, code, data, factual/current, logical/proof, or source transcription.
2. State the independent check that would fail if the claim were wrong.
3. Use the strongest available method:
   - exact arithmetic or a small script for numeric work
   - symbolic system plus domain assumptions for algebra/calculus
   - executable tests, type/lint checks, and edge cases for code
   - recomputation and invariants for data
   - current primary sources for changeable facts
   - proof checking, counterexamples, or model checking for logic where available
4. Keep input, tool/version, command or method, output, and interpretation.
5. Compare the check with the displayed reasoning, not only the final result.
6. Investigate discrepancies before presenting or recording evidence.
7. Label unverified components explicitly when tools are unavailable.
8. Give the learner a human-usable verification method such as substitution, units, bounds, test cases, or sanity checks.

## Non-negotiable rules

- A matching final number does not validate invalid intermediate reasoning.
- Floating-point agreement is not exact symbolic proof.
- Passing one test case is not program correctness.
- A source summary must be checked against the source locator.
- Tool output may be wrong or misused; assumptions and inputs must be inspected.

## References

Load `references/verification-matrix.md`, `references/reproducibility-record.md`, and `references/discrepancy-protocol.md`.
