---
name: learning-assessment-studio
description: Design, validate, render, grade, and debug quizzes, trivia, flashcards, and exam simulations with exact constraints and accessible interactions.
---

# Learning Assessment Studio

Use this skill when asked to create or revise an assessment, build a quiz or
exam renderer, critique item quality, implement grading, or diagnose answer
leakage and accessibility.

## Workflow

1. Extract hard constraints: mode, item count, section count, duration, points,
   objectives, difficulty mix, source scope, feedback timing, and allowed
   policies.
2. Build an objective/source coverage map before item text.
3. Produce a section blueprint with per-section counts, time, and points.
4. Draft items with stable IDs and source anchors.
5. Verify each key independently from item generation.
6. Run deterministic cue, duplicate, arithmetic, schema, and accessibility
   checks.
7. Only then render. Generate option labels after shuffling and preserve the
   stable-ID to display-position map.
8. Grade from the recorded attempt, not from display text or model memory.
9. Return criterion-level feedback and one focused next action.

For a machine-readable plan, run:

```bash
python3 scripts/validate_assessment_blueprint.py path/to/blueprint.json
```

The result is a diagnostic report. A zero exit code means the declared
structural and arithmetic constraints passed; it does not prove content
accuracy or pedagogical quality.

## Required product invariants

- Exact requested counts, sections, minutes, and points win over stylistic
  preferences.
- If constraints cannot be satisfied, report the conflict.
- Exam keys and hidden rationale never enter the learner payload before release.
- Every item has one unambiguous grading contract.
- Single-choice labels are regenerated after shuffle.
- Matching and ordering have keyboard-only paths.
- Correctness is never communicated by color alone.
- Open-response rubric weights sum to the item score.
- Source anchor and objective are stored with the item version.

## Modes

### Trivia

Short retrieval, immediate self-check, no durable mastery claim from one answer.

### Flashcards

Prompt/reveal plus confidence and review scheduling. Do not auto-grade a
self-rated recall as objective correctness.

### Cycle quiz

Target one unit or cycle. Default to mixed formats, feedback after the declared
round boundary, and focused remediation.

### Exam simulation

Integrate objectives across a larger scope. Keep the key hidden, show only
permitted timing/progress data, grade after submission, and separate score from
diagnosis.

## Rendering

Read [references/renderer-contract.md](references/renderer-contract.md) before
building UI. Read [references/assessment-pipeline.md](references/assessment-pipeline.md)
before designing generation, review, grading, or security.

Use a distinct product identity. Functional parity with a reference product does
not authorize copying its proprietary text, course content, imagery, CSS, or
brand marks.
