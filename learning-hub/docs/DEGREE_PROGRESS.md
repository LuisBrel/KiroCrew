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

## Assessment lifecycle

Module status and assessment status are separate. An enrolled module can carry an
optional `assessment` object without becoming passed or adding credit:

```json
{
  "state": "awaiting-correction",
  "title": "Turnitin - Submission - November 2026 - Abgabe November",
  "submitted_at": "2026-11-05T22:02:00+01:00",
  "due_at": "2026-11-30T23:59:00+01:00",
  "marks_available_at": "2027-01-11T00:00:00+01:00",
  "submission_reference": "3081242849",
  "source": "IU MyCampus / Turnitin digital receipt"
}
```

The supported states are `planned`, `submitted`, `awaiting-correction`,
`completed` and `returned`. `completed` records the learner's decision that the
submission is done for now; it does not mean passed or graded. Submitted,
awaiting-correction assessments require an enrolled module and a submission
timestamp with a UTC offset; a completed assessment may accompany either an
enrolled or a passed module. The Degree screen uses the recorded
lifecycle to avoid saying the learner still has to submit; it does not infer a
result, grade or credit before the learner records one. Times are shown as the
source recorded them rather than converted into a new timezone.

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

## German A1-to-B2 planning pace

Home places a separate German card directly below the degree-position card. It is
compact and read-only; it does not replace any credit, degree or general
learning-rate metric.

The planning source is the researched A1-to-B2 roadmap, which records 600-800
cumulative 45-minute teaching units. That converts to a 27,000-36,000-minute
range, shown as 450-600 hours. The published guide currently contains 25 units
and 48 sections: one orientation/system unit plus six units each for A1, A2, B1
and B2. These are coverage facts, not evidence that the learner has reached a
CEFR level.

Only completed German focus-timer sessions count as recorded study. The card
reports all-time German minutes, the rolling 7-day and 30-day windows, and the
per-level unit/section coverage of the published guide. Its observed rate is
German minutes from the rolling 30 calendar days divided by 30 days. The
current-rate ETA is calculated only when that rate is positive; zero recorded
time remains `0 min` and the ETA remains unavailable. A positive daily goal
produces a separate ETA that assumes the full goal is allocated to German. With
no recorded German time and a 60-minute daily goal, the planning range takes
450-600 study days, about 15-20 months.

`GET /apps/learning-hub/api/study/german-b2` returns these values. The route does
not infer a CEFR level from hours, guide units, completed sections or chat use.
Official four-skill calibration and human review remain separate, and every ETA
is a planning estimate rather than a promised completion date.
