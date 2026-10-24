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

The app also carries a structured catalog extracted from the owner-supplied IU
BAAI module handbook dated 23 April 2024. It records 50 unique modules, their
course codes, CP, workload, assessments, admission prerequisites, catalog
semester groups and source pages. The source catalog has no learner data; the
owner-supplied PDF and extracted text are retained only in private app data.

Four layers stay distinct:

1. The first four semester groups are fixed in the handbook contents: 24 core
   modules, 120 CP.
2. Semesters 5 and 6 list catalog options and later components. Repeated entries
   are one module, never duplicate credit.
3. The supplied handbook does not identify the learner's selected specialization
   or other semester-5/6 choices.
4. Transcript status and recognized equivalents come from the learner's record,
   not from catalog membership.

A recognized equivalent names the requirement it satisfies but applies zero
additional credits. For example, `DLBIAWITT` may satisfy `DLBCSIAW` without
creating a second five-credit award.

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
{"plan": {"program": {}, "modules": [], "later_credits": {}, "recognitions": [], "handbook": {}, "evidence": {}}, "op_id": "..."}
```

or a single module update:

```json
{"module_code": "DLBDSMFC", "status": "passed", "grade": "2,7",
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

The response separates the scheduled graduation target from the no-plan drift
scenario. The scheduled scenario exists only if the remaining credit follows the
required pace. The no-plan scenario continues the old credited pace and reports
its projected date and days beyond the target as a deterrent. A paused scenario
has no graduation date while credit does not increase.

Required credit pace becomes unavailable when the target date has passed and
credit remains; it is never divided across a fictional one-day window. Pending,
deferred and unknown module statuses remain separate in totals and the actionable
queue. Fixed-core statistics count only the semester 1-4 core, and date arithmetic
uses the learner host's local calendar day.

Study time is a separate measurement. The Learning rate table places
timer-confirmed minutes for today, the last 7 days, the last 30 days and the last
365 days beside the observed and required credit pace for the same periods. It
also reports study days and the average measured time per study day. A required
study-time range converts the remaining credit and remaining calendar days into
hours and minutes at 25–30 workload hours per CP. This range is a planning
estimate, not an official workload receipt or a report of time already studied.
The Degree screen separately shows the current streak and progress against an
optional daily minimum. A measured zero is `0 min`; a failed or unavailable
summary is never substituted with zero. Opening a page, reading a transcript
without the timer, or leaving a timer running across sleep never contributes
counted minutes.

The required rate is the remaining credits divided by the time left before the
expected graduation date. The workload calculation is explicitly an estimate at
25 and 30 hours per ECTS credit and must not be presented as a provider billing
or official workload receipt.
