# Learning Evidence Model

## Reducer input

```json
{
  "event_id": "evt-...",
  "learner_id": "usr-...",
  "course_id": "DLBAIICV01",
  "concept_id": "cv.optics.pupil",
  "activity": "quiz",
  "result": {"correct": 1, "total": 1},
  "latency_ms": 8400,
  "confidence": 0.8,
  "hints_used": 0,
  "attempt": 1,
  "source_version": "book-v1",
  "occurred_at": "2026-10-31T15:00:00Z"
}
```

## Projection outputs

- concept mastery estimate;
- recent correctness;
- fluency estimate;
- hint dependency;
- confidence calibration;
- review queue state;
- unit/cycle completion status;
- reason-coded next action.

## Recommendation examples

| Evidence | Action | Reason code |
|---|---|---|
| Correct, fast, high confidence | Advance | `FLUENT_MASTERY` |
| Correct, slow | Additional retrieval | `FLUENCY_GAP` |
| Partial answer | One targeted follow-up | `PARTIAL_UNDERSTANDING` |
| Confidently wrong | Reteach prerequisite | `MISCONCEPTION` |
| Repeated unknown | Open source section | `RETRIEVAL_FAILURE` |

## Integrity checks

- Sum of correct answers cannot exceed total.
- Event timestamps must be monotonic per server sequence, not necessarily client
  wall clock.
- Source-version changes invalidate matching against older mastery events.
- Duplicate event IDs are idempotent.
- A single attempt cannot permanently establish mastery.
- Dashboard percentages must equal the reducer output for the same cutoff time.
