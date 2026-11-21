# Assessment System Design

## Modes

| Mode | Primary purpose | Feedback timing | Default length |
|---|---|---|---|
| Rapid trivia | Fast retrieval and warm-up | Immediate | 2-5 minutes |
| Flashcards | Spaced term/formula retrieval | Immediate self-check | 5-15 minutes |
| Cycle quiz | Check one unit/cycle | After each round | 6 questions |
| Mock exam | Integrate across units and practice timing | After submission | 20 questions |
| Generated artifact | Study plan, quiz blueprint, comparison | User requested | Prompt-defined |

## Item schema

Every item needs:

```json
{
  "id": "item-...",
  "version": 1,
  "course_id": "...",
  "unit_id": "...",
  "cycle_id": "...",
  "objective_id": "...",
  "bloom": "understand",
  "difficulty": "intermediate",
  "type": "single_choice",
  "stem": "...",
  "options": [],
  "answer": null,
  "rubric": [],
  "rationale": "...",
  "source": {"page": 26, "section": "1.3"},
  "validation": {"status": "pending", "checks": []}
}
```

The JSON Schema is in `item.schema.json`.

## Question-generation pipeline

```text
Objective + source passages
  -> concept selection
  -> item blueprint
  -> draft item
  -> independent answer-key validation
  -> distractor quality check
  -> duplicate/near-duplicate check
  -> accessibility check
  -> publish
```

The model must not be the only checker of its own answer key.

## Deterministic validation

Reject or repair an artifact if:

- requested item count does not match;
- section duration sum does not match the requested duration;
- points do not sum to the declared total;
- a single-choice item has zero or multiple correct answers;
- options are duplicated or reveal the answer through formatting;
- all distractors share an obvious pattern;
- source page or section is missing;
- required interaction is drag-only;
- answer key appears before a hidden-answer mode ends;
- the generated rubric criteria do not sum to the item score.

## Adaptive difficulty

Use evidence rather than answer text alone:

| State | Next action | Persist |
|---|---|---|
| Fast, confident, correct | Raise difficulty or advance concept | mastery, latency, confidence |
| Slow but correct | Hold level and vary context | fluency gap |
| Partially correct | Ask one targeted follow-up | error type, partial credit |
| Confidently wrong | Reteach prerequisite | misconception and confidence mismatch |
| Unknown | One hint or simpler prerequisite | hint dependency |
| Repeated unknown | Open source section | retrieval failure |

## Scoring

- Single choice: binary.
- Multiple select: exact set or explicit partial-credit policy, never implicit.
- Matching: each correct pair contributes equally.
- Ordering: exact sequence, or adjacent-pair credit if disclosed.
- Numeric: tolerance plus unit validation.
- Open response: rubric dimensions, with an independent review state when consequential.

## Accessibility baseline

- Native radios, checkboxes, selects, number inputs, and textareas.
- Never require drag-and-drop.
- Always pair color with text, icon, or shape.
- Keep current position and score announced with an `aria-live` region.
- Preserve focus after reordered rows.
- Support 200% zoom and 320 px wide layouts.
- Respect reduced motion.
- Keep disabled-state reasons visible.

## Visual system derived from the reference

The Syntea quiz is effective because of hierarchy, not because of its exact colors:

- split conversation + focused work surface;
- wide, high-contrast answer rows;
- small progress/score header;
- a strong question stem;
- one obvious submission action;
- per-question status markers;
- result ring plus pattern analysis;
- large touch targets and persistent action area.

Our prototype uses a distinct identity:

- cream/teal/coral palette instead of the reference pastel palette;
- Lattice product name;
- native system typography;
- different card geometry and navigation;
- accessible up/down ordering controls instead of drag-only interaction.

## Prototype

Open `../prototype/quiz-studio.html`.

Verified interactions:

- single choice;
- multiple select;
- matching;
- ordering with keyboard-accessible up/down controls;
- numeric tolerance grading;
- open response word count and rubric-lite check;
- trivia reveal/self-check;
- hidden-answer exam and result state;
- desktop and 390 px mobile layout.

Final regression on 2026-10-31 covered nine states: all five auto-graded
practice formats, open-response rubric-lite feedback, trivia reveal, hidden-key
exam submission, result release, numeric-answer persistence across Back/Next,
and a 390 x 844 active exam. Ordering was completed with native keyboard
activation only. Evidence is in
`../04-agent-probes/raw/prototype-final-regression.json` and the `L01`-`L09`
screenshots.

