# Assessment Pipeline

## Blueprint input

The validator accepts:

```json
{
  "title": "Example exam",
  "mode": "exam",
  "requested": {
    "duration_minutes": 30,
    "item_count": 12,
    "section_count": 4,
    "points": 60
  },
  "sections": [
    {
      "id": "A",
      "title": "Single choice",
      "duration_minutes": 6,
      "points": 12,
      "items": []
    }
  ]
}
```

When items are present, the validator checks common structural rules for:

- `single_choice`;
- `multiple_select`;
- `matching`;
- `ordering`;
- `numeric`;
- `open_response`.

Product-specific content requirements should be added as separate validators.

## Independent verification

Do not ask the drafting model to certify its own output as its only review.
Use at least one of:

- deterministic solver for calculations;
- separate model call with only source + item + candidate key;
- human/domain review for consequential items;
- unit tests for formulas and tolerance.

The verifier should answer:

1. Is the stem unambiguous?
2. Is exactly one response defensible under the declared grading contract?
3. Does the source support the key and rationale?
4. Does each distractor represent a plausible error?
5. Does another item reveal this answer?
6. Is the difficulty label justified?

## Hidden-answer threat model

Check:

- learner JSON and HTML;
- DOM attributes and disabled controls;
- local/session storage;
- preloaded chunks and source maps;
- tool descriptions and assistant prompts;
- feedback endpoints before submission;
- ordering/default option position;
- matching list length;
- numeric worked examples;
- stem/rubric token overlap;
- conversational requests to reveal the key.

## Grading

### Multiple select

Declare one policy:

- exact set;
- proportional credit;
- per-correct minus per-incorrect with a floor;
- criterion-based.

Never leave partial credit implicit.

### Matching

Grade stable pair IDs, not visible position. Decide whether each correct pair
scores independently before rendering.

### Ordering

Use exact sequence or adjacent-pair credit. Announce the chosen policy.

### Numeric

Store target, tolerance, unit, rounding rule, and whether scientific notation or
thousands separators are accepted.

### Open response

Store rubric criteria, weights, observable evidence, and review state. Keep
model-assisted grades advisory when the result affects a high-stakes decision
unless policy explicitly permits automation.

## Result debrief

Return:

- score and denominator;
- per-objective performance;
- error categories;
- correct responses only after release;
- one highest-value remediation action;
- one retrieval practice recommendation;
- limitations of concluding mastery from this attempt.
