# Playbook: hybrid

For `Course Type: hybrid` courses that teach concepts in prose and also use methods or formulas:
computer vision, AI, field-science methods, applied programming. Read
[quality-rulebook.md](quality-rulebook.md) first; for code read
[playbook-programming.md](playbook-programming.md), for formulas the math sections of
[playbook-math-statistics.md](playbook-math-statistics.md). Imitate introduction_to_computer_vision
1.2 and 1.3 for depth and visuals ([golden-examples.md](golden-examples.md)), but not their math
formatting or their missing priorities.

## What hybrid means in the contract

- Concepts are taught as in a conceptual course: summary, intuition, why it matters, explanation,
  definitions, comparisons, misconceptions.
- Each method or formula has `symbols` and `verified_with` (the validator requires both in hybrid
  courses) and at least one worked example (question, steps, answer) that shows it used.
- No forced ladder: one or two representative applications per method, chosen to show when the
  method applies and when it does not.
- A worked example with a numeric answer still gets a Python check in `method_cards.json`.

## Visuals carry the concepts

- Hybrid courses are where diagrams teach most: a `camera` model, a `sampling_grid`, a `matrix`, a
  `plot` of a response, a `concept_map` of the unit.
- Every visual has `purpose`, `caption`, `alt_text` and, when it asks something, `question` and
  `answer` with `answer_explanation`.
- At least one drawn diagram per unit; one per section where the section's idea is visual.

## Common hybrid failures

- Plain-text quantities in prose ("u = 1000 mm"): delimit them, `$u = 1000\ \text{mm}$`.
- No priorities at all: every unit gets `exam_priority` with a `priority_rationale`.
- Formulas without symbols or verification: the validator rejects them in a hybrid course.
- Mixing code and math: code steps are `format: "code"`, math steps `format: "math"`.

## Method cards

A card per formula set and procedure, as in a procedural course; a concept-only section needs none.
