# Calendar and crowds — what the dates do to the trip

Dates are not a preference. The calendar decides which nights are expensive, which
days are closed, and whether the plan's anchor is open on the day it was planned for.

## The layers to collect

| Layer | What it does to the plan | Where it comes from |
|---|---|---|
| National public holidays | closes offices and some venues, moves transport to a Sunday timetable, raises demand on the weekends beside it | a keyless worldwide holiday endpoint, then the country's official authority |
| Substitute and make-up days | a holiday landing on a weekend is often moved to the next workday; some places move a working day to a weekend to compensate, so one shop shuts and another opens | the country's official authority — this is the endpoint's known gap |
| School holidays | fills family destinations and consumes availability for the region's break, not only the country's | the regional education authority |
| Local festival weeks | days that close businesses, change road access and fill the town, usually dated by the year rather than by a weekday | the municipality and the festival's own programme |
| Movable and lunar dates | observances that move each year, so last year's date is not this year's | the official authority for the country and the community |
| Long weekends | a holiday beside a weekend creates a short, expensive window | derived from the holiday list once it is resolved |

## Getting the holiday data

A keyless worldwide holiday endpoint is the first source: free, dated, and queryable
for the traveller's year. Its known gap is exactly the layer that decides closures —
make-up workdays and substitute holidays, which national and regional authorities set
and reassign.

So where the endpoint's answer lacks a substitute or make-up day and a closure
actually matters to the plan, cross-check the country's official authority for that
date, and record in `sources.jsonl` that the cross-check was done, with the URL and
the read date. A holiday list read from an aggregator is a lead; the authority is the
fact. Where the two disagree, the authority wins and the disagreement is recorded,
never averaged.

## What a peak does to price and availability

Peak weeks are the holiday weeks, the school breaks and the local festival, plus the
weekends beside them. Reading the same room, the same seat and the same timed entry
for a peak week against a shoulder week shows what the calendar costs; that
comparison is quoted, not asserted (`references/provenance.md`). When the trip
straddles the boundary, both sides are priced and the plan says which nights fall on
which side.

Consequences the plan must carry:

- lodging totals rise and cancellation terms tighten in the same window, so the
  refundable rate disappears first;
- inter-city seats, sleeper berths, rental cars and one-sailing-a-day ferries sell out
  earlier, which turns "book early" into a date;
- timed entries and popular tables acquire a real lead time, listed in the
  pre-departure timeline (`references/when-to-go.md`).

## Arrival and departure on a holiday

- an arrival on a holiday meets holiday hours: reception, key handover, supermarkets
  and pharmacies, and a reduced transit timetable;
- a departure on a holiday can have a different last service, and the day before it is
  busier than usual;
- the day after a holiday is its own closure risk, and a make-up workday compounds it.

An arrival or departure on one of these days is priced, timed and checked, not assumed.

## The "museum closes Mondays" class

A weekly closure is a fact about one venue's week, never about a country. Resolve it
against the local calendar:

1. read the venue's own hours line for the exact weekday and the exact date;
2. check that date against the resolved holiday list, including substitutes, the
   festival week, and closure periods the venue itself publishes;
3. where the venue's page and a dated post disagree, the post wins — the source
   ladder and the full mechanism are in
   [`../../../sops/venue-verification.md`](../../../sops/venue-verification.md).

Two museums on the same street can have different closed days. The plan checks the
one it uses, on the day it uses it.

## How a peak changes the skeleton

| Trigger | Change to the skeleton |
|---|---|
| The anchor city sits inside a peak week | add a night there rather than adding a stop |
| A timed entry carries a real lead time | it becomes a booked slot with a "book by" date, and the day is built around it |
| The peak day is also the day-trip day | move the day trip to the shoulder day and keep the peak day in one place |
| A stop exists for one peak-priced reason | price it, label it, or trade it for a night in the anchor |
| The holiday closes the anchor's own businesses | replan the anchor onto an open day, or shift the stop |

## The honest limits

A national holiday list does not settle a city's shop, museum or market hours. A public
holiday says the day is a holiday; it does not say that this museum shuts or that this
street's shops close, and it does not cover a regional substitute day another region
does not observe. Local and venue sources decide that, per the shared contract; an
unresolved closure is written as unknown with what is missing.
