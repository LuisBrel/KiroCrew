---
name: travel-scan
description: Fixed multi-site flight and accommodation scan contract for Trip Desk. Use whenever comparing flights, fares, stays, taxes, fees, sponsored results or traveller and occupancy bases across Google Flights, Skyscanner, Opodo, Booking.com and Airbnb.
always: true
---

# Travel scan contract

This is the one routing contract for a multi-site flight or stay scan. Before
driving a site, read that site's pack. A page we cannot read is `blocked`, with
its URL; it supplies no price.

## Flight scan

Compare, in this order:

1. Google Flights: `../../vendor-skills/ego-browser/references/sites/google-flights.md`
2. Skyscanner: `../../vendor-skills/ego-browser/references/sites/skyscanner.md`
3. Opodo Spain: `../../vendor-skills/ego-browser/references/sites/opodo.md`
4. The airline's own page for finalists.

Use the same airports, dates, round-trip or one-way shape, cabin, non-stop
preference, bags and traveller count at every site. Set and read back the
traveller count before using a total.

- Google Flights prices for the selected traveller count, but travellers are not
  URL state.
- Skyscanner keeps travellers and dates in URL state. Label sponsored placements;
  they are not an organic ranking.
- Opodo prints per-passenger prices. Keep its Prime/member and normal prices
  separate and use the normal price for like-for-like comparison unless the
  traveller actually has membership.
- A headline fare is not the total. Include mandatory taxes and fees, bags per
  traveller, seat selection where the party must sit together, transfers at both
  ends, the cost of an awkward departure hour, and change/refund terms.
- Compare total journey cost, then the labelled per-traveller figure, then terms.
  Never turn a per-person fare into a party total by assumption.

## Stay scan

Compare:

1. Booking.com: `../../vendor-skills/ego-browser/references/sites/booking.md`
2. Airbnb: `../../vendor-skills/ego-browser/references/sites/airbnb.md`
3. The property's direct page for finalists.

Use the same destination, dates, occupancy and room/place basis. Preserve the
property type and whether a shared bed, private room or whole place is being
compared.

- Booking cards can be sponsored or featured. Keep that label with the card.
- Booking card prices may exclude city tax, breakfast, parking or property fees;
  record what the card covers.
- Airbnb card totals can exclude cleaning and service fees. Read the fee
  breakdown before the stay total enters a comparison.
- Compare the whole-stay total, including every night and mandatory fee, not a
  per-night teaser. Keep minimum-stay rules and cancellation terms.

## Bounded scan runner

Never hand-build Ego Lite JavaScript, selectors or browser form steps. The
canonical command is one `all` pass and starts by changing to the installed app
folder, so it works from the agent workspace too.

The scanner files a dashboard session into
`Personal/travel-agent/<YYYY-MM>-<origin>-<destination>` before either preview
or live work. Filing happens inside the deterministic runner; do not use shell
or filesystem calls to create or inspect sidebar folders. A background worker
has no sidebar slot and is skipped. If filing is attempted for a dashboard
session and fails, stop with the scanner's `session_filing` error.

### Preview or qualification

When the request says `dry-run`, preview, plan-only or qualification, run this
command exactly once, replacing only the route, dates, party and destination
values:

```bash
cd "${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/personal-crew" && "${KIROCREW_RUNTIME_PYTHON:-python3}" skills/trip-planner/scripts/travel_scan.py all --from-airport BCN --to-airport LIS --depart 2027-03-21 --return-date 2027-03-28 --destination Lisbon --country Portugal --checkin 2027-03-21 --checkout 2027-03-28 --adults 2 --rooms 1 --dry-run
```

`--dry-run` is mandatory for a preview. Never remove it, never split the pass
into separate `flights` and `stays` commands, and never execute a proposed
scanner command if its preview flag is missing. A preview prints the exact
documented links and pack paths without opening a browser.

### Live comparison

Only when the request asks for current fares or stays, run that same `all`
command once with `--dry-run` removed. A live run preflights Ego Lite, sets
Google Flights to the requested traveller count, uses one read-only TaskSpace,
reads each documented result selector, finishes the task and returns JSON with
the read time and site-pack path. If a site is `blocked`, stop that site and
report it; do not retry around a challenge.

## Price evidence

Every price carries its source URL, currency and read time. A fetched price is
fresh for 24 hours; an owner-read price is fresh for 72 hours. A stale price is
re-read or labelled stale. `owner-read` and `fetched` are different evidence
types. Keep quote and estimate distinct, and expose unknown spend rather than
burying it.

## Site boundary

The supported default comparison set is exactly Google Flights, Skyscanner and
Opodo for flights, plus Booking.com and Airbnb for stays. Do not add Kayak,
Momondo, Expedia, Hotels.com or Hostelworld unless Luis explicitly asks for one
and an installed site pack supports it. Never invent a site, selector or price.

The scan is read-only. Never book, reserve, hold or freeze a price, pay,
subscribe, message a property, sign in or bypass a login, CAPTCHA or bot check.
Use one route at a time within the ego-browser pacing and hard timeout rules.
