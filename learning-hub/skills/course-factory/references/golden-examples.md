# Golden examples

The units a model imitates when it writes a contract. Paths are relative to
`learning-hub/learning-protocol/`; units and sections are named by their `number` (no unit has an
`id`). Counts come from a read-only scan of the contracts on 2026-10-04 (R17 K3).

Only the physics fixture passes the whole scorecard (`QUALITY OK 13/13`). The real courses predate
the factory: each is golden for what the table says, and the "Do not copy" column names its known
misses. Copy the strength, never the miss.

| Type | Contract | Unit | Sections | Method cards | Why it is golden | Do not copy |
|---|---|---|---|---|---|---|
| procedural (complete) | tests/fixtures/course_factory/physics_kinematics/study_package.json | 2 | 2.1 | PK-2.1 | The one contract with `QUALITY OK 13/13`: all math in `$..$`, 6-example ladder with knowns, verification, exam plan and hidden cues, 12 verified Python checks, a plot per unit, priorities with exam-cited rationales | It is small: two sections |
| math/statistics | input/statistics/study_package.json | 2 | 2.4, 2.5 | ST-2.4, ST-2.5 | Richest procedural sections: summary 653 and explanation 1011 chars (2.4), 5 formulas with symbols and `verified_with`, `{step, action, write}` procedures, 6 worked examples each with knowns, verification, exam plan and tip; HIGH priority citing coursebook examples; 1 plain-text math span in these two sections, against 1,235 in the course | Undelimited math elsewhere in the course; no unit diagram |
| math | input/math_analysis/study_package.json | 1 | 1.3 | MA-1.3 | Procedure and worked-example density: 3 formulas, 6 procedure steps, 6 verified examples, card with 6 Python checks | No intuition, why_it_matters or explanation; 16 plain-text math spans; no unit diagram |
| programming | input/python_zero_to_ml_ai/study_package.json | 5 | 5.1 | PY-3.2 | `stack_frames` diagram with a question and answer, an execution lab with prediction, expected stdout and a modify task, code steps as `format: "code"`, 5 procedure steps, 4 exam notes, 5 key points | Priority `FOUNDATIONAL` is not HIGH/MEDIUM/LOW; intuition only 70 chars |
| programming | input/python_zero_to_ml_ai/study_package.json | 14 | 14.1 | PY-3.2 | `data_split` diagram, the PY-LEAKAGE execution lab, 6 key points, 5 procedure steps, 4 exam notes | Same priority level fault |
| language | input/german_a1_b2_researched/study_package.json | 15 | 15.1, 15.2 | DE-15.1, DE-15.2 | Section-specific intuition (741 chars) and why_it_matters (678), 98 vocabulary entries with gender, plural and examples, 4 paradigms, 2 dialogues with line translations, can-do goals, a knowledge gate, cards with a pattern and an authored example | No priorities and no unit diagram anywhere in the course |
| conceptual | input/cloud_computing/study_package.json | 2 | 2.1 | none | HIGH priority with an exam-anchored rationale (practice-exam Q1, Q2), balanced prose (summary 590, intuition 329, why_it_matters 501), connections to Units 1, 3 and 6, 6 worked examples with code steps, 11 definitions, a comparison table | No diagram, no exam notes, worked examples without Python checks |
| humanities | input/cloud_computing/study_package.json | 2 | 2.1 | none | No humanities course is golden yet: copy cloud_computing 2.1's structure and follow playbook-conceptual-humanities.md | See the conceptual row |
| hybrid | input/introduction_to_computer_vision/study_package.json | 1 | 1.2, 1.3 | CV-1.2, CV-1.3 | Richest visuals (`camera`, `plot`, `matrix`, `sampling_grid` plus a unit `concept_map`, each with purpose, caption, alt text, question and answer), explanations of 2,740 and 2,458 chars, formulas with symbols and answer support, worked examples tied to Python checks | Plain-text quantities ("u = 1000 mm"), no priorities anywhere in the course |
| business/communication | input/cloud_computing/study_package.json | 2 | 2.1 | none | No business course is golden yet (communication-business is a skeleton): copy cloud_computing 2.1's structure and follow playbook-business-communication.md | See the conceptual row |

## Do not imitate

- input/statistics/study_package.json unit 5, section 5.4: summary 110 chars, no intuition, and raw
  LaTeX in `knowns` and text steps (`n=64; \bar{X}=103`).
- input/statistics/study_package.json unit 4, section 4.2 and input/math_analysis/study_package.json
  unit 5, section 5.2: plain-text formulas in summaries and key points (`Var(X)=E[X^2]-E[X]^2`).
- input/python_zero_to_ml_ai/study_package.json unit 20, section 20.2 (and units 19-27): no priority,
  no worked example, a generic `flow` as the only visual.
- input/communication-business/study_package.json unit 1, section 1.1: a skeleton with
  `worked_example` and `practice_tasks` stored as plain strings.

## What the scorecard says today

`aion course quality` on scratch copies of the 13 existing courses (2026-10-04): 0 of 13 reach
`QUALITY OK`. Every one fails structure (no intake manifest: they were built before the factory) and
12 fail diagrams (only computer vision has a drawn diagram in every unit). Validation passes in full
for all 13. The physics fixture passes 13/13.
