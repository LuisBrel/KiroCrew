---
name: mastery-assessment
description: "Use when deciding whether a topic or milestone can advance to transfer-ready, mastered-pending-retention, or mastered; when creating independent transfer tasks; or when reviewing a prior mastery claim."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: assessment
---

# Mastery Assessment

## Purpose

Certify capability from observable evidence. Mastery is topic-specific and can decay or require revalidation after source changes.

## Gate sequence

1. Confirm prerequisites and scope.
2. Run a closed-book recall/recognition item if the outcome requires retrieval.
3. Run an independent canonical task with no method cue.
4. Run a changed-context or mixed transfer task.
5. Ask for explanation, verification, or interpretation appropriate to the domain.
6. Score against a published rubric and capture errors.
7. If passed, set `mastered-pending-retention` and schedule a delayed gate.
8. After delayed success, set `mastered`; after failure, retain evidence and route to targeted remediation.

## Default decision rule

A pass normally requires:

- correct strategy selection
- independently valid execution
- explanation or interpretation without a critical misconception
- successful transfer
- no dependence on hidden scaffolding

Thresholds may be stricter for safety-critical or cumulative topics.

## Evidence integrity

Do not reuse the exact practice item. Do not reveal the strategy in the prompt. Do not convert confidence or fluency into correctness. Record tool assistance and permitted resources.

## References

Load `references/mastery-rubric.md`, `references/transfer-design.md`, and `references/retention-gate.md`.
