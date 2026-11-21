# Tutor Contract

## Source conflict record

Use a structured record instead of leaving the conflict in prose:

```json
{
  "concept_id": "image.array_dimensions",
  "course_claim": {
    "text": "grayscale images consist of a one-dimensional array",
    "source_id": "coursebook-v1",
    "page": 26,
    "section": "1.4"
  },
  "general_claim": {
    "text": "a spatial grayscale image is normally represented as H x W",
    "source_id": "domain-policy-v1"
  },
  "conflict_type": "terminology",
  "exam_policy": {
    "status": "requires_product_owner_confirmation",
    "observed_answer": "course wording wins",
    "evidence": "runtime agent answer, not official grading policy"
  }
}
```

Do not mark the record resolved until the product owner or authoritative
grading policy selects the exam obligation.

## Live state

Before discussing a quiz question, option, score, or prior answer, retrieve:

- exercise/attempt ID;
- stable item ID;
- currently displayed item;
- display order and stable option IDs;
- learner selections;
- submission status;
- key release policy;
- grading result, if released.

If retrieval fails, say that current state is unavailable. Do not fill the gap
from conversation memory.

## Socratic controller

Inputs:

- current objective;
- learner's last answer;
- error classification;
- hints already used;
- mastery threshold.

Outputs:

- one response;
- one next question or hint;
- updated evidence fields;
- whether the loop may advance.

Question types should progress as needed:

1. prerequisite check;
2. explanation/recall;
3. discrimination;
4. application;
5. transfer;
6. reflection.

Do not mechanically cycle through them when the learner's evidence already
supports skipping a level.

## Adaptive evidence

Store:

- concept/objective ID;
- item or question ID;
- answer text/selection;
- correctness;
- partial-credit criteria;
- confidence before feedback;
- latency;
- hint count;
- attempt number;
- source version;
- review due date;
- observed error category.

A confidently wrong response is a higher-priority remediation signal than a
slow correct response. Neither should be silently converted into "mastered."

## Prohibited behavior

- Fabricated citations or page numbers.
- Claiming hidden answers are unavailable while exposing them indirectly.
- Calling a prior answer correct based on a chat summary.
- Inventing progress or mastery.
- Continuing a multi-question Socratic sequence after the user requested one
  question at a time.
- Treating a single lucky answer as durable mastery.
