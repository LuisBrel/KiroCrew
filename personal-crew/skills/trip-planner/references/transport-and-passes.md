# Transport — fares, passes, and the math that decides

## The leg model

Every leg is one record: origin, destination, date, mode, operator, departure and
arrival **in local time with the zone offset**, the arrival date stated separately
when it differs, duration, changes, baggage, and price. An overnight leg that lands
the next morning must show the next morning, not "23:55 + 7 h".

## Comparing fares honestly

Compare **total cost of the journey**, not the headline fare:

| Include | Because |
|---|---|
| taxes and mandatory fees | the advertised fare often excludes them |
| checked and cabin bags per traveller | a cheap fare with a bag is often not cheap |
| seat selection where the party must sit together | decide before quoting, not after |
| airport/station transfers at both ends | a €19 fare to an airport 40 min out is not €19 |
| the cost of the hour it costs | a 06:10 departure needs a night near the airport, or a taxi |
| change and cancellation terms | a cheaper non-refundable fare is a different product |

Quote the total, then the per-traveller figure, then the terms. A price without its
terms is an incomplete price.

## Passes vs point-to-point — a script decides

Rail passes, city cards and multi-day transit passes are a **money calculation**, so
`passmath` does it: sum the planned legs against the pass price, its coverage and its
exclusions, then compare against buying each leg.

What the calculation must carry, or it is a guess:

- the pass price **for the traveller's dates**, from the operator, with the read date
  (passes reprice, and agency and official prices can differ);
- coverage in and out: which operators, which trains, which high-speed services
  need a supplement or a separate seat reservation, and what is excluded entirely;
- whether the pass is a discount at all — a local fare card is usually a **payment
  method**, not a saving, and must not be sold as one;
- regional passes against the national one: for a single-region trip the regional
  pass frequently wins, and for a two-city loop point-to-point frequently wins;
- the seat-reservation reality: on busy lines the pass buys the right to travel, not
  a seat, and the reservation has its own fee and lead time.

The verdict is one of: `pass wins`, `point-to-point wins`, or `too close to call —
decide on flexibility`, each with the numbers and the dates they came from.

## Multi-city and open-jaw

Price the shape, not the assumption: round trip against two one-ways against a
multi-city itinerary, on the same dates, in the same cabin and baggage allowance.
Include the surface legs between cities and the cost of getting back to the exit
point — the reason an open jaw often wins is that it removes a return leg, and that
only shows up when the surface legs are priced too.

## What this file does not do

It does not book, hold or pay, and it does not carry a card. It also does not
recommend a hidden-city or throwaway-ticketing trick: those breach the airline's own
conditions and can strand a traveller and their bags.

## Reading a live fare

The browser lane is the `ego-browser` skill and its site packs; read the pack before
driving the site, because each one records what the probe actually found:

| Site | Pack | Builder |
|---|---|---|
| Google Flights | `vendor-skills/ego-browser/references/sites/google-flights.md` | `google_flights_search <from> <to> <date> [ret=<date>]` |
| Skyscanner | `vendor-skills/ego-browser/references/sites/skyscanner.md` | `skyscanner_search <from> <to> <date> [ret=<date>] [adults=N]` |
| Opodo | `vendor-skills/ego-browser/references/sites/opodo.md` | `opodo_flights_search <from> <to> <date> [ret=<date>] [adults=N]` |
| SJ (Swedish rail) | `vendor-skills/ego-browser/references/sites/sj.md` | `sj_journey "<from>" "<to>" <date>` |

### Multi-site best-fare scan

When the request is to find the best flights, or the owner names more than one site,
scan at least **Google Flights, Opodo and Skyscanner** for the same airports, dates,
non-stop preference, cabin and traveller count. Add the airline's own site for any
finalist. A site that blocks the read is recorded as blocked; one readable source is
evidence, not a multi-site comparison.

Normalise before ranking:

- Google Flights needs its `passengers` action before reading a total;
- Skyscanner and Opodo carry the adult count in their deep links, but read the
  traveller control back anyway;
- Opodo shows a Prime/member headline beside a normal price and states **per
  passenger**; keep both labels and use the normal price unless the traveller has
  the membership;
- Skyscanner can lead with sponsored placements. Label them and never call a
  sponsored card the best or cheapest organic itinerary;
- an unlabelled per-person fare never becomes a party total by assumption. Re-read
  the page and record the party basis.

Keep one result per site in the evidence data. If the sites disagree, keep the
disagreement and compare the itinerary, baggage, change terms and taxes — not just
the headline. The fallback for every blocked site is an owner-read price the user
supplies, never a guess or a snippet.
