# Degree progress and learning rate

Learning Hub keeps two different truths apart:

- The degree plan says which modules exist and how many credits the programme
  requires. The bundled IU BAAI map is planning evidence, not a current official
  assessment decision.
- The learner's private plan records grades and dates supplied by the learner.
  Only a module explicitly marked `passed` contributes completed credits.

The private record lives at `data/degree/progress.json` in the installed app.
It is not shipped in source, and the template contains no name, matriculation
number or transcript grades. Updates are bounded, validated, written atomically,
and retain a timestamped backup.

## API

`GET /apps/learning-hub/api/study/degree` returns the current position:

- completed and remaining credits;
- elapsed and remaining days against the planned graduation date;
- observed and required credit rates per day, week, 30 days and year;
- a projection based only on the observed linear rate;
- a workload estimate at 25 and 30 hours per ECTS credit;
- passed, enrolled and pending module groups;
- the next concrete actions.

`POST /apps/learning-hub/api/study/degree` accepts either:

```json
{"plan": {"program": {}, "modules": [], "later_credits": {}, "evidence": {}}, "op_id": "..."}
```

or a single module update:

```json
{"module_code": "DLBDSMFC01", "status": "passed", "grade": "2,7",
 "score": "72 / 100", "completed_at": "2026-11-01", "credits": 5, "op_id": "..."}
```

The operation id makes an accidental retry idempotent. Reusing it for a different
change is refused.

## Pace semantics

The primary observed rate uses all passed transcript credits, including a
recognised pre-start module, divided by elapsed days since the programme start.
The response also exposes a second rate using only modules completed on or after
the start date, because recognised pre-start work can otherwise inflate the
historical pace. A linear projection is an alarm, not a guarantee: workload,
exam timing and credit recognition can change the date.

Study time is a separate measurement. The same screen reports timer-confirmed
minutes for today, the last 7 days, the last 30 days and the last 365 days,
unique study days, the current streak, and progress against an optional daily
minimum. Opening a page, reading a transcript without the timer, or leaving a
timer running across sleep never contributes counted minutes.

The required rate is the remaining credits divided by the time left before the
expected graduation date. The workload calculation is explicitly an estimate at
25 and 30 hours per ECTS credit and must not be presented as a provider billing
or official workload receipt.
