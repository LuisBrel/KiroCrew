# Days — the shape of one day

A day is written after the skeleton, never before it: the nights decide which days
exist (`references/route-skeleton.md`). Every venue on a day follows
[`../../../sops/venue-verification.md`](../../../sops/venue-verification.md). This
file shapes the day; it does not restate that contract.

## The skeleton of one day

| Slot | What it is | The rule that makes it usable |
|---|---|---|
| Anchor | the one thing the day exists for | exactly one; verified; the day bends around its hours, not the reverse |
| Opener | a low-commitment first stop | free or cheap, no booking, droppable without a phone call |
| Slack | the gap between two stops | never shorter than the verified travel time between them |
| Close | an optional final stop | named so it can be skipped; the day is not remembered by it |
| Hard end | the hour the day stops | fixed in the plan, with the last transit home named beside it |

## Structured programme (`schedule_schema: 2`)

Use the structured shape for a full holiday or when the owner asks for a usable
morning-to-night programme:

- `period` is `morning`, `midday`, `afternoon`, `evening` or `night`;
- every item has a real `HH:MM` start and a positive duration;
- intervals in every pace variant, slot alternative and whole-day swap cannot
  overlap, and a same-day interval cannot run past the day's `hard_end`;
- an activity or journey that genuinely continues past midnight says
  `overnight: true` and records its next-day `arrival_date`, so travel is not
  mistaken for a same-day schedule overrun;
- a full or flexible day covers morning, afternoon and evening or night;
- each full day carries at least one local food, market, craft or neighbourhood item;
- `request.parameters.alternatives_per_day` sets the minimum slot alternatives;
- every alternative says why it exists and resolves to evidence;
- walks, hikes, nature and shrine visits include `effort.level`, and where known
  `ascent_m`, `gradient_percent` and `surface`;
- `request.parameters.max_ascent_m` and `max_gradient_percent` are hard filters
  for every pace variant and for any alternative that carries an effort object.
- a day may carry `alternate_days[]` when another town is a realistic replacement.
  Each whole-day swap needs a title, place, summary, evidence and a complete timed
  `items[]` programme; its walking items obey the same effort ceilings and it must
  include a local food, market, craft or neighbourhood block.

The artifact shows a programme table, a visible recommended timeline and explicit
chill/active alternatives, plus any complete whole-day swaps. A named day trip is
not complete until it shows when to leave, what happens through the day, when to
return and how to decline the optional climb. The user should not have to open a
script or calculate a day from prose.

## The three variants every day carries

A day is not planned once. Every day carries all three variants, so a tired
traveller, a late start or a wet morning is answered by the plan, not by the user.

| Dimension | chill | balanced | active |
|---|---|---|---|
| Stops, anchor included | 2 | 3 | 4–5 |
| Walking, door to door | ≤ 45 min | ≤ 90 min | ≤ 150 min |
| Start | 10:30 or later | 09:00–09:30 | 08:00–08:30 |
| Indoors / outdoors | one outdoor block at most | one or two | outdoors is the default |
| Booked | the anchor only | anchor plus one meal | anchor plus one timed entry and one meal |
| Hard end | early evening | after dinner | late evening |

## Pacing limits, whatever the variant

| Limit | Ceiling |
|---|---|
| Stops in one day | 5, the anchor included |
| Walking without a seat | 25 continuous minutes; past that the plan inserts a stop or a hop |
| Timed entries | one per half-day, and two in one day only in the same district, with verified travel between them |
| Transit hops | 2 in a day; a hop of 30 minutes or more counts as a stop |
| Last stop | ends at or before the hard end, with the ride home named |

## The weather alternate

An outdoor-led day names an alternate **day**, not a backup sentence:

- Acceptable, because it names two days: "if Wednesday rains, Wednesday and Friday
  swap: Wednesday takes Friday's indoor anchor, Friday takes the market walk."
- Not acceptable: "there is a backup", "somewhere indoors nearby", "we can decide
  on the day". None of these names the two days that swap or what each becomes.
- Both sides of the swap are verified before the swap is offered.
- A day holding a booked slot that cannot move is not a swap partner; say so and
  swap with the other day.
- The swap is written into both days, so the two entries agree.

## Arrival day, departure day

| Day | Rule |
|---|---|
| Arrival | half a day at most: no anchor, no timed entry, no booking that punishes a delayed flight or train; one walking option and one indoor option near the lodging |
| Departure | nothing that cannot be abandoned in fifteen minutes; the drop-first item named; the transfer to the departure point and its duration written in, counted back from the check-in deadline |

## What a day never contains

- **A booked slot after a long transfer.** A leg of 3 h or more absorbs half a day;
  the day it lands on holds no anchor.
- **Two timed entries in different parts of a city.** Two districts in one day is
  two half-days of travel, not one day.
- **An unverified anchor.** An unverified item cannot anchor a day, and no day may
  depend on one.
- A stop whose only reason is that it sits between two others.
- A time or a price with no source and no read date.

## Where the intake's constraints land

The constraint is written at the venue that has to meet it, in the user's own
words — not in the day's header, and not softened into an adjective:

| Intake wording | Where it appears, and in what form |
|---|---|
| "vegetarian" | on the restaurant's own line: what its menu says, quoted, with the read date |
| "wheelchair" | on the day's access line: entrance, toilet and the route between stops, from the venue's own material |
| "travels with a 4-year-old" | on the venue that decides the day: high chair, a step-free table, the longest wait, from the venue's own answer |
| "prefer a gentle walk" | on the walking item: ascent, gradient, surface and a lower-effort alternative |
| "nothing after 21:00" | on the day card's hard end, with the last transit and dinner time checked |

- The wording is copied from intake, never rewritten into "good options".
- A day that cannot meet a constraint is replaced, not presented with a warning.
- A constraint no venue has answered becomes a call-list item, not an assumption.
