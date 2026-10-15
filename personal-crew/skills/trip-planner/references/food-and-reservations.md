# Food and reservations — the meal, and the booking reality

Meals are where a trip is most often lost: a closed kitchen, a table nobody held, a
charge nobody agreed to. Venue facts follow
[`venue-verification.md`](../../../sops/venue-verification.md); this file adds the ladder.

## What is recorded per restaurant

| Field | What is written |
|---|---|
| Cuisine and the meal | the meal being suggested, not the restaurant's genre alone |
| Price band | a band for that meal — two courses and a drink, a tasting menu — with its read date |
| Distance and walk time | minutes on foot from that day's anchor, not from the city centre |
| Hours | the line for that weekday, kitchen close and last order included |
| Dietary evidence | the venue's own wording, quoted, that answers the constraint |
| Bookings | whether it takes them, by what route, by when, and the lead time |

## The reservation ladder

Walk the rungs in order; a rung is skipped only when impossible, and the reason is written beside it.

| Rung | Route | Use it when | The plan carries |
|---|---|---|---|
| 1 | the venue's own site or platform | normally the only route with real availability | the link, the party size, the slot |
| 2 | the phone | the site shows no availability, or the venue takes no online request | the number, the hours someone answers, the request text |
| 3 | a concierge or local service | the venue will not take a request from a non-local number | the service, its fee or deposit, the text handed over |
| 4 | walk-in, with a stated wait | every rung above failed | the walk-in list below |

## Surfaced before the user agrees to anything

| Term | How it is stated |
|---|---|
| Deposit | the amount, the currency, and when it is taken |
| Cancellation window | the deadline in the venue's own time zone, and what applies inside it |
| No-show charge | the percentage of the total, or `none stated` — never estimated |
| Per seat or per table | which unit the booking counts, and how a partial arrival is treated |
| Card guarantee | whether a card is required to hold, and at which point it is charged |

Each term carries its source and read date; an unread term stays with the phone rung.

## Language and identity barriers

| Barrier | How it shows up | The honest fallback |
|---|---|---|
| A phone-only venue | no site, no platform, a number answered in the local language | the request text in the local language with one English line, and a named person to make the call |
| A platform that requires a local number | the country field is fixed, or only a national format validates | check the venue's own site for a direct route, then rung 3; never invent a number |
| A venue that requires a named booking service for overseas guests | that service is the only route to a table | name the service, its fee and its terms, and hand over the prepared request |

## Party size

- Group thresholds are the venue's own: above a stated party size many places move to a
  set menu, a deposit, one sitting or a card guarantee. The threshold, its per-head price
  and its deposit are recorded with the venue and checked against the actual party.
- A party larger than every verified option is a routing problem: split the party, or
  move the meal to a venue that takes the size, and say which was chosen.

## The walk-in list

When the rungs fail, the plan carries a walk-in list rather than a hope:

| Column | Content |
|---|---|
| Venue | name, address, local-language name |
| When to go | the opening hour and the realistic arrival, from the venue's own hours |
| Expected wait | the wait actually observed, with the hour and date it was observed, or `unknown — not observed` |
| Backup | a second verified venue in the same area |
| Exit condition | the hour at which the party leaves for the backup |

The risk goes in one line with three parts: no table is held, the wait figure and when
it was observed, and the hour the party walks to the backup.

## The agent prepares; the user books

- The agent never books, reserves, holds, pays, clicks or calls; it writes the exact
  request text and stops. A card guarantee is stated as a term, never entered.
- One block, pasteable into a form or readable down a phone: party size, date, time,
  the name it is held under, the dietary or access line, the term being accepted.
- A confirmation the user forwards is recorded as `owner-read` with its date; nothing
  is written as booked until the user says it is booked.

## What happens to a no-show record

## Provisions — the shop, the snacks, the water

Eating out every meal is a budget decision, and the plan states it as one: the food
line in `references/budget.md` carries the cook-or-eat-out switch, and this section
is what sits behind the "cook" half of it.

- **The arrival-day shop.** The first afternoon's supermarket run buys breakfast,
  water, fruit and something for the room. Price it from the store's own online
  basket where one is readable, and say which store by name and address.
- **A list, not a feeling.** For a self-catering stay or a picnic day: breakfast
  items, one or two easy dinners, water, and the local fruit or snack worth buying
  there rather than at home. Quantities for the actual party and the actual nights.
- **Active days.** Walking, hiking and beach days need water and food carried: state
  litres per person and where the refill points are, because a two-euro bottle at a
  viewpoint is the quietest way a budget slips.
- **Pharmacy and basics.** Sunscreen, rehydration salts and any pharmacy item the
  seasonal-hazard line makes relevant. If the profile recorded `seasonal_hazards` as
  unknown, say the list may be incomplete rather than implying it is complete.
- **Dietary and religious needs** carry through to the shop as well as the
  restaurant, in the user's own words.

| Where | What the record does |
|---|---|
| At the venue | it stands against the name the booking was held under, and the venue's own stated no-show terms apply |
| On a platform | it stands against the account holding the booking, and the platform's own terms say what follows |
| In the plan | the no-show terms are recorded with their read date, and the day says which of the party's bookings carry them |

A booking cancelled inside its window is not a no-show; that deadline goes into the day.
