# Destination profile — what makes this work anywhere

Every destination gets a profile built at runtime, before any day is planned. It is
how the skill works on a country it has never seen: country facts are **data with a
source**, not code. Nothing in the skill hardcodes a country.

## Required categories (the coverage gate)

`trip.py check` fails when one of these is missing. A category with no answer is
written as `unknown` **with** the reason — absent is a defect, unknown is a finding.

| Category | What it holds | Preferred source |
|---|---|---|
| `currency`, `fx` | local currency, EUR rate and its date | the currency's own publisher or the ECB; never a blog's rounded figure |
| `language`, `script` | language(s), writing system, whether English works | the country's own government or a national tourism board |
| `plugs`, `voltage` | socket types, voltage, frequency | an official or standards source |
| `entry`, `passport_validity` | visa/ETA need, validity window, transit traps | the destination's immigration authority and the traveller's own government |
| `tax_refund` | whether it exists, the mechanics **for these dates** | the tax authority; mechanics change on dates (see `when-to-go.md`) |
| `payments` | cards vs cash, common refusal patterns, ATM behaviour | the destination's central bank or a national tourism board; label the rest as reports |
| `transit_card` | the local fare card or app, and whether it is payment or a discount | the transit authority — an IC card is a payment method, not a saving |
| `tipping` | expected, optional, or insulting | a national source, not a listicle |
| `driving` | side of the road, IDP need, tolls, vignettes, low-emission zones | the road authority |
| `emergency_numbers` | police, ambulance, fire, plus the traveller's embassy | official |
| `seasonal_hazards` | typhoon, monsoon, wildfire, extreme heat, winter closure | the national meteorological service |
| `reservation_platforms` | where locals actually book, and which need a local phone number | the platform itself, plus one local source |
| `official_sources` | the 3–5 pages this destination should always be re-checked against | the tourism board, the transport authority, the immigration authority |

## Keyless, global, and free

Climate normals and climate models, public holidays worldwide, FX, and government
advisories have open endpoints; use them rather than a paid provider or a new Python
dependency — this app installs nothing, and the trip engine runs on what is already
there.

Where a worldwide holiday endpoint lacks what a decision needs — some countries'
make-up workdays and substitute holidays are the known gap — cross-check the date
against the official authority when a closure actually matters, and record that you
did.

## Places the routes do not reach

Some destinations cannot be planned to the same standard: cards that will not work
on booking sites, sites unreachable from inside the country, or reservations that
require a local identity document. Say **`partial`** at the top of the plan, name
exactly what is out of reach, and plan the reachable part properly. Do not invent a
booking route and do not present a guess as a plan.

## Language, and where a translation is machine-made

Keep the local-language name beside the English one for every venue and address —
that is what a taxi driver, a station sign and a menu actually say. Mark any
machine-produced translation as such, and put the day's addresses in local script on
the day card.

## Maintained, not frozen

The profile records when each category was read. Anything past its freshness bound is
re-checked before it is relied on: an entry rule read eight months ago is a lead, not
a fact. When a later trip returns to the same destination, the profile is a starting
point with visible dates, not a cache to trust.
