# Lodging — the total for the stay, and the terms that come with it

## The kinds of stay, and what each is actually for

Ten kinds, priced four different ways. Sorting them by the headline number compares
nothing, so the **basis** — and the code this engine files the kind under — is stated
before anything is compared. A listing site's own product names are not these codes:
Airbnb's "Room in …" is `private-room`, its "Entire place" is `apartment`, and a
Booking.com "Hotel" card is `hotel` only if it really is one.

| Kind (the code the engine uses) | Priced | Best for | The trap |
|---|---|---|---|
| Hotel room (`hotel`) | per room, per night | one or two travellers, short stays, no kitchen, a desk to work at, a late arrival | the nightly rate hides city tax and breakfast; a "double" may be two twins |
| Hostel — dorm bed (`hostel`) | **per person**, per night | solo and small budgets, meeting people, a bed for one night | it is a shared room by definition: noise, lockers, a shared bathroom; the saving is real and so is that |
| Hostel — private room (`hostel-private`) | per room, per night | a couple who want the price without the hotel, or a family room | cheap private rooms in a hostel are still a hostel: shared bathroom, curfew, thin walls |
| Private room in a home, Airbnb-style (`private-room`) | per night, + fees | solo or a couple, when a local host is part of the point | you share the home; house rules bind; the host's schedule is a real constraint |
| Apartment / entire home (`apartment`) | per stay, often + cleaning and service fees | three or more people, stays of four nights or more, self-catering, a base for day trips | cleaning and service fees do not amortise over a short stay; minimum-stay rules; a key handover to arrange |
| Aparthotel, guesthouse, B&B, homestay, camping (`aparthotel`, `guesthouse`, `b&b`, `homestay`, `camping`) | mixed — read the listing | specific trips: a kitchenette without a whole flat, breakfast included, a village stay, a summer night | the same fee and minimum-stay traps as above, plus seasonal opening dates |

**Three defaults to hold on to.** A candidate counts as a **room to itself unless its
kind starts shared**: `hostel`, `camping` and `homestay` are the three that do, so a
dorm bed and a tent pitch are never silently compared as though they were a private
room, and a listing that says otherwise (a private twin in a hostel, a private pitch)
moves itself. Everything else — `hotel`, `hostel-private`, `private-room`,
`apartment`, `aparthotel`, `guesthouse`, `b&b` — starts private. A **listing with no
stated basis is not compared at all**: it is recorded as unknown and re-read. And a
kind this engine does not have is not a comparison — the codes above are exactly the
set in `skills/trip-planner/scripts/tripdesk/stay.py`, and
`tests/test_trip_lodging_parity.py` fails if this table and that tuple ever disagree,
in either direction.

A nightly rate is not a price. The comparable number is the whole stay, for this
party, with the terms that decide whether it can still be changed — recorded with
its currency, its scope and the day it was read.

## The fields that decide

| Field | What is recorded | Why it decides |
|---|---|---|
| Total for the stay | every night's rate plus mandatory taxes, city or tourist tax, cleaning fee, service fee, resort or facility fee, mandatory parking, booking fee | the nightly rate is a teaser; the total is what leaves the account |
| Cancellation terms | the deadline as a date and a local time, the charge before and after it, whether the first night is prepaid, what is refunded | a non-refundable rate is a different product, not a cheaper one |
| Capacity and bedding | how many the unit sleeps, in which beds (double, twin, sofa bed, bunk, fold-out), bathrooms, and whether the occupancy cap counts a child | "sleeps four" with one double and a sofa bed is a different night from four real beds |
| Kitchen | none, kettle, hob, kitchenette, full kitchen, shared kitchen; and any rule limiting cooking | it moves the food line and the number of restaurant meals |
| Distance and real time | distance to the day's anchor, and the door-to-door time: the walk with luggage, stairs and hills, or the transit line with its headway and last service back | "1.2 km" can be a flat 12-minute walk or a 25-minute climb |
| Basis | per bed, per room, per unit or per person, and whether the quoted figure already covers the whole party or only two adults | hostels quote beds, hotels quote rooms plus a per-person tax, apartments quote units |
| Minimum stay | minimum nights, weekend-only rules, the peak-week pattern, the changeover day the property enforces | a three-night minimum on a two-night need is not an option at any price |
| Check-in hours | reception hours, self-check-in, key box, the late fee, the hour by which a late arrival must be announced, whether a late arrival is possible at all | a 23:40 arrival and a reception that shuts at 22:00 fails at the door |
| Price validity | the party size and dates the price was read for, the channel it came from, the read date | occupancy and dates change the rate; a price read for other inputs is not this price |

## Self-catering or a hotel

The switch is a number in the budget, not a preference. It changes:

- the food line by the meals cooked rather than bought (`references/budget.md`);
- the lodging line by the gap between an apartment night and a hotel night for the
  same dates;
- the evening, because an apartment has somewhere to sit and a cheap room does not;
- the late-arrival risk, since self-check-in is common in apartments and rare in a
  staffed hotel, and the reverse holds when something goes wrong at 02:00;
- laundry, and therefore how much luggage the trip needs;
- the tourist tax basis, which in many places is charged per person per night and is
  not inside the apartment rate.

State which side the plan assumes and what the other side would cost.

## What to verify, and where the contract lives

Lodging is a venue for the purpose of the shared contract
([`../../../sops/venue-verification.md`](../../../sops/venue-verification.md)): the
address, hours covering the arrival weekday and time, whether it takes bookings and
by which route and cutoff, and the price for the specific room type on the specific
dates. Four of the five facts is a known hole and takes the label — never an
unsourced "available". Freshness follows the contract: venue facts 14 days, a
fetched price 24 hours, an owner-read price 72 hours.

Two lodging-specific additions:

- the arrival date is a calendar fact as well as a clock fact, since a public holiday
  can move reception hours (`references/calendar-and-crowds.md`);
- the price is re-read for this party's occupancy, because a site's default search is
  usually for two adults.

## Direct or platform

Record which channel produced the price; a platform price and the property's own
price are two different quotes.

| Channel | Gains | Costs |
|---|---|---|
| Platform | written cancellation terms, a payment trail, and a dispute route when the room is not what was sold | a service fee inside the rate, and the platform's terms rather than the property's |
| Direct | the property's own rate and terms, the room and arrival time confirmed by the person who will meet the traveller, no platform fee | the confirmation is only as good as the written reply, with nothing to appeal to if it fails |

A direct rate is cheaper only when it is the same room type on the same dates with
terms at least as good. Compare totals, then terms, then channel.

## What makes a listing suspicious

- no street address, a map pin that does not match the text, or an address released
  only after payment;
- the same photographs on more than one listing, or images that are staged stock
  rather than this building;
- a rating built on too few reviews, or reviews clustered in one short window with
  none since;
- a price far under every comparable unit for those dates with no stated reason;
- a host who will not confirm the address, the building, the check-in time or the
  fees in writing before arrival;
- a request to move the conversation or the payment off the platform.

A flagged listing is recorded as a finding and contributes nothing to the plan.

## Never booked here

## Reading a live price

Booking.com and Airbnb both have verified lodging packs.
(`vendor-skills/ego-browser/references/sites/booking.md`, builder
`booking_search <destination> <checkin> <checkout> [adults=N] [rooms=N]`): destination,
dates and occupancy are all URL state there. The pack's probe found 25 live cards and
one detail the plan must keep: a card can be **sponsored** ("…it may be ranked higher
in your search results. It will pay us a higher commission…"), so a sponsored row is
labelled as such and never presented as a ranking result. Read the price from the
card, never from a page-wide pattern, and state whether it includes city tax.

**Ask for the kind you actually want.** Booking takes a property-type filter, and the
two ids verified here are `property_type=hostels` and `property_type=apartments`
(`booking_search … property_type=hostels`). An unverified id is refused rather than
guessed, because a filter the site ignores silently returns the unfiltered search and
the plan would claim it had compared hostels when it had not. Airbnb has its own pack
(`vendor-skills/ego-browser/references/sites/airbnb.md`, builder
`airbnb_search <city> <country> <checkin> <checkout> [adults=N]`) whose cards state a
**total for the stay** — and whose cleaning and service fees appear later in the flow,
so the card total is not the full cost and must not be compared as if it were.

### Multi-site best-stay scan

For a best-stay request, compare at least **Booking.com and Airbnb** for the same
city, dates, party and currency. Read the same stay kind on both where possible
(hotel room, apartment, private room, hostel bed), then open the property's direct
page for finalists. Record:

- the whole-stay total and what it includes;
- taxes, city tax, cleaning, service and mandatory fees;
- cancellation deadline and prepayment terms;
- capacity, bedding, kitchen and arrival hours.

Booking sponsored cards and Airbnb promotional discounts stay labelled. Airbnb's
card total is not final until the fee breakdown is read. A site that blocks the
read is recorded as blocked; with fewer than two readable stay sources, say the
comparison is limited rather than inventing a winner.

## Comparing across types

Once every candidate states its basis, the comparison is arithmetic:

```bash
python3 skills/trip-planner/scripts/trip.py stay <slug> --candidates candidates.json
```

The file carries `nights`, `party`, `currency`, optional `preferences` (`private`,
`kitchen`, `max_per_night`, `require_price_complete`,
`require_free_cancellation`) and a
`food_saving_per_person_per_day`, and each candidate carries its kind, basis, price,
fees, deposit, kitchen and minimum stay. The command puts all of them on one footing
(total for this party over these nights, per person, per night), ranks them, rules
out what the preferences exclude, and says which to take **and what the cheaper
option gives up** — including what a kitchen is worth against the food line.
`require_price_complete` removes a card total whose fee breakdown was never read.
`require_free_cancellation` removes any rate whose free cancellation was
not actually stated on the card. It is useful when the headline total is less important
than a cancellable, auditable reservation.
command refuses mixed currencies and any candidate whose basis or price date is
missing, and it always prints the caveat: a cheapest is not a best, and the
cancellation terms are read before anything is paid.

A candidate may also carry `image: {"url": "https://…", "alt": "…", "credit": "…"}`.
Use it for the public listing or property gallery so the reader can see what the
room actually looks like. The artifact links to that page; it never hotlinks the
remote photo. The URL must be public HTTP(S), and alt text is mandatory.

This file compares, prices and prepares the exact request text. It never books,
holds, pays or guarantees, and it never handles payment details; the click is the
traveller's.

For a multi-city trip, send a version-2 candidates file with `stays[]`, one object per
city/date block. Each block carries its own `city`, `checkin`, `checkout`, `nights`,
`party`, `currency`, preferences and candidates. The CLI writes one `stays.json` with
all city comparisons, and the artifact prints a separate table and verdict for every
city. Use `book_url` for the property/search result and `terms_url` for the written
cancellation page; a platform homepage is not an actionable accommodation link. The
optional candidate `image` link belongs to the same disclosure.

Every run of `stay` leaves its ranking behind as `stays.json` in the trip's own
directory, so the comparison is not a number that scrolls out of a terminal: the
rendered plan prints a **Where to sleep** table from it — each kind, its total for
this party over these nights, per person per night, and the terms — followed by the
verdict and what the option that was not taken would have cost. Version-2 files print
one **Places to stay, by city** table for every city/date window instead.
`PROVENANCE.md` carries the same choices and reasons next to the route choice.
Re-running `stay` rewrites the file. A full-route workspace must have it before
`check` can pass; legacy one-window workspaces may omit it.
