# Output format — the plan a person actually travels on

The plan is presented in two parts: a one-screen chat summary, then the artifact.
Nothing else is shown and nothing is narrated twice. Which labels must appear, and
the exact wording of the unverified one, are the shared contract
([`../../../sops/venue-verification.md`](../../../sops/venue-verification.md)).

## 1. The one-screen chat summary

Four blocks, in this order, and it fits one screen:

```
Trip — Lisbon, 12–19 May 2027. 2 adults (34, 36). Budget: €3 400 total.
Basis: flights, 7 nights, rail and transit, food, entries. Card FX and ATM
fees are the unknown-spend line below.

Skeleton    LIS → Lisbon 4 nights → Sintra 2 nights → Lisbon 1 night → LIS
            3 legs, times shown in local time with the zone offset.

Shortlist   1. <option A>  TOTAL €3 180  — 7 nights, rail incl., no bags
            2. <option B>  TOTAL €3 360  — 7 nights, bags incl., later return
            3. <option C>  TOTAL €3 050  — 6 nights, cheapest, one stop dropped

Days        Mon 12 Arrive, light: no anchor.
            Tue 13 …
```

The summary leads with dates, party and **budget basis** (total or per person, and
what the total covers), then the skeleton with nights per stop, then the shortlist
with **TOTAL costs**, then the days. Shortlist options are 2–4 alternatives, each
with total cost, nights and the one trade-off that separates them.

## 2. The artifact

One self-contained HTML file (`trip.html`):

| Property | Rule |
|---|---|
| Self-contained | no CDN, no remote asset, no remote font — nothing that needs a network to render |
| Styling | inline CSS |
| Theme | light and dark, following the reader's preference |
| Widths | phone-readable at narrow widths; nothing that only works on a desktop |
| Print | a print stylesheet, so the same file hands out on paper |

## 3. The day cards, offline

Each day is a card that works with no network, and carries that day's facts:

- the day's stops, in order;
- addresses **in local script**;
- coordinates;
- the opening times **verified**, with the day they were read;
- the booking reference **placeholder** (a field the owner fills in), never an
  invented reference;
- the emergency numbers for the destination.

## 4. The PDF

Images are inline: an image enters the page only when `media` holds its licence,
source page and (for an attribution licence) its author, and it is embedded as a
base64 data URI with that credit printed under it. Nothing is fetched at read time,
so a phone in airplane mode shows the same page — and a picture with no recorded
licence is simply not there.

`trip.py render <slug>` builds the artifact and the day cards. The PDF is built
host-side from the same HTML: the app itself ships no browser and installs nothing,
so the render is the host's job and the HTML stays the single source of the artifact.
If the renderer is not in the build, the command says so rather than substituting a
different output.

## 5. The closing sections, in order

1. **The pitch.** What was researched, what is recommended and why, what was
   rejected and on what grounds, and what could not be verified. Every sentence
   cites an evidence id — no sentence without one. A recommendation that cannot be
   sourced is written as a judgement call, labelled as one, and kept apart from the
   sourced facts.
2. **Sources & evidence.** Generated from `sources.jsonl`, grouped by kind, so
   `owner-read` and `fetched` are visibly separate. `trip.py sources <slug>` prints
   the same list for the chat.

## 6. Labels, and where they go

| Label | Where |
|---|---|
| `⚠ unverified — call first` | inline on the item's own line, immediately after the address, **and** in the fallback/unverified block with the phone number or page to check |
| Blocked source | named as blocked, in place, with its link and the reason — a page we could not read is reported, not omitted |
| Freshness note | on any fact past its bound: the read date and the bound, beside the re-check or the label |
| Unknown spend | an explicit line in the budget |

## 7. What must not appear

- An unpriced option presented as bookable.
- An `owner-read` price shown as `fetched`.
- A blocked source rendered as an empty section, or dropped silently.
- Any number without its date.
- A flagged page's extracted fields, at all.
