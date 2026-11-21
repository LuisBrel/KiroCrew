# Study Loop State Machine

## Persistent state

```json
{
  "loop_id": "loop-...",
  "course_id": "DLBAIICV01",
  "unit_id": "unit-1",
  "cycle_id": "cycle-1.2",
  "phase": "Discussion",
  "entered_at": "2026-10-31T15:00:00Z",
  "warmup": {
    "completed": true,
    "correct_pairs": 5,
    "total_pairs": 5
  },
  "deep_dive": {
    "turns": [],
    "completed": false,
    "personalization": "photography"
  },
  "quiz_attempt_ids": [],
  "summary": null
}
```

## Events

- `loop.started`
- `warmup.completed`
- `reading.opened`
- `reading.completed`
- `discussion.started`
- `discussion.turn`
- `discussion.completed`
- `quiz.started`
- `quiz.round_completed`
- `quiz.completed`
- `summary.requested`
- `summary.completed`

The server appends events. UI controls cannot mutate `phase` directly.

## Transition guards

| Target | Required evidence |
|---|---|
| Absorption | Warm-up completion event |
| Discussion | Reading completion or explicit "already read" event |
| Practise | Deep Dive completion event |
| Summary | Completed quiz attempt with stored answers/results |

If a user asks to skip a phase, explain the current path and offer a
product-approved alternative. Do not silently change the state.

## Summary data

Use stored values for:

- elapsed time from phase timestamps;
- warm-up correct/total;
- Deep Dive completion and observed dialogue themes;
- each quiz attempt's score and item/concept breakdown;
- strengths supported by evidence;
- improvement areas supported by errors or rubric gaps;
- next recommendation and its reason code.

If the progress service has not updated, label it pending. Do not invent an
updated percentage.

## Restore check

After reopening a thread:

1. fetch the latest restoration point;
2. mount the recorded app version;
3. verify the panel is visible;
4. compare the displayed phase and score with persistent state;
5. fall back to a visible app card if automatic mounting fails.
