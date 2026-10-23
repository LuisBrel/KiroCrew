# Route skeleton — nights, order, entry and exit

The skeleton comes **before** any day is planned. Get it wrong and every day
downstream is wrong: too many stops, a city reached on its closed day, a first
morning spent asleep, or a return leg that cannot be made.

## Shape first

Three shapes, priced and compared rather than assumed:

- **Round trip** — same airport in and out; usually cheapest, and forces a return
  leg back to the entry city.
- **Two one-ways** — flexible and often the cheapest for an open route.
- **Multi-city / open jaw** — in one city, home from another. Compare all three on
  the same dates before choosing; the winner is frequently not the obvious one.

Then the stops, in order, with the entry and exit points named.

For every overnight stop also carry, when known:

- `coords: [latitude, longitude]` for the geographic route view;
- `start` / `end` or `checkin` / `checkout` for the date window;
- `theme` or a short hook;
- `day_trips`, naming places reached without changing lodging.

The diagram is destination-agnostic. With coordinates it preserves approximate
direction and distance; without them it becomes an ordered journey strip. In both
forms it prints transfer mode and time, each base's nights and date window, entry
and exit, and day trips. Never draw a tile map or hotlink a remote map into the
offline artifact.

For a country-scale trip, keep **three route hypotheses in parallel** until each has
nights, a total and enough researched highlights to judge. They must differ in at
least the city order or nights, not only in wording. Preserve each one under
`options.json` `alternatives[].route`; the artifact compares them visually before
expanding the chosen route into days.

## Nights, and the minimums that stop a bad trip

| Situation | Rule |
|---|---|
| Any stop | at least 2 nights |
| A stop reached by a leg of 2 h or more | at least 3 nights |
| A stop where the point is one booked thing | the booked slot's date decides the nights, not the other way round |
| Arrival day | light: no anchor, no timed entry, nothing that punishes a delay |
| Departure day | nothing that cannot be abandoned in 15 minutes |
| Total | the last night is before the departure day, never the departure day itself |

For a longer holiday, add depth before adding another bed: day trips,
neighbourhoods, food districts and local experiences can make a 14-day plan feel
broad without forcing a hotel change every second day. If the owner asks for more
cities, state the transfer and unpacking cost in each alternative rather than hiding
it in a total.

## Travel days are absorbed, not doubled

A leg consumes real time — check-in, the transfer at both ends, the wait. Count a
leg of 3 h or more as half a day with no anchor activity, and say so in the plan. A
plan that schedules a museum on the morning of a long transfer is not optimistic,
it is wrong.

## Departure and return are part of the skeleton

- The return leg's last realistic service on that weekday, not the timetable's
  theoretical last one.
- The last night's lodging must be reachable from the departure point in time for
  check-in — say which transfer and how long.
- Anything that has to be booked by a date (a timed entry, a sleeper berth, a
  holiday-weekend seat) is listed here with its lead time, so the plan can say
  "book by" rather than "book early".

## When the skeleton cannot be built

If nothing fits the budget, the dates or the party's needs, say so and give the three
trade-offs — raise the budget, move the dates, or change the region — with the
numbers behind each. A fabricated itinerary that ignores the budget is worse than a
clear no.
