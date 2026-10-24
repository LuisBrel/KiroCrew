# Output format — the plan a person actually travels on

The plan is presented in two parts: a one-screen chat summary, then the artifact.
Nothing else is shown and nothing is narrated twice. Which labels must appear, and
the exact wording of the unverified one, are the shared contract
([`../../../sops/venue-verification.md`](../../../sops/venue-verification.md)).

## Delivery gate

Do not jump from intake or shortlist research to a large document. The default
sequence is:

1. intake recap;
2. broad discovery across every research lane;
3. three to six informed probing questions;
4. route hypotheses and priced shortlist;
5. selected-route research and daily programme;
6. gate check and one-screen preview;
7. compact HTML only after the user asks to review or carry it;
8. refresh stale price, venue and advisory evidence, then record
   `trip.py approve-final <slug> --approved "<owner words>"` after agreement on
   route, prices and locations;
9. full HTML, `PROVENANCE.md`, evidence appendix, PDF and dashboard publication
   only after that approval.

The compact edition is the normal review artifact. The complete edition is an
audit product, not an automatic side effect of planning. A pocket page links to
the full edition only when that file exists under a current, valid final approval;
otherwise it says the audit edition is available on request.

The same compact chat should show the researched customization choices,
accounts/registrations and people/companies that must be contacted. A full report
is not a substitute for agreeing those details first.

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
what the total covers), then the three complete route hypotheses with nights and
**TOTAL costs**, then the recommended route's days. A country or full holiday uses
three plans by default; 2–4 are allowed only when the user explicitly chooses that
count. Each plan names its cities, nights, researched highlights and tradeoffs.

Keep it scannable on a phone: use short labelled lines or numbered blocks, one
fact or decision per line, and split any paragraph after two or three sentences.
Do not depend on fixed-width column alignment; long route and price lines must
reflow cleanly when the message narrows.

## 2. The artifact

One self-contained HTML file (`trip.html`):

| Property | Rule |
|---|---|
| Self-contained | no CDN, no remote asset, no remote font — nothing that needs a network to render |
| Styling | inline CSS |
| Theme | light and dark, following the reader's preference |
| Widths | phone-readable at narrow widths; wide option/stay rows become labelled cards on phones and in the print edition, while wide desktop screens keep tables |
| Print | a print stylesheet, so the same file hands out on paper |
| Opening summary | days, bases, places in play and the recommended total before the longer research brief |
| Decision board | three responsive cards on desktop and one column on phone; each has a readable city-and-transfer route line rather than a shrunken atlas; no script or remote UI; the chosen card is visibly marked |
| Full alternatives | every shortlisted plan shows its own route, total, best-for statement, researched highlights and providers |
| City gallery | one card per unique stop with a hook, plan-specific pitch, known-for cues, at least two activity links, and a licensed image or credited source link |
| Route atlas | geographic when every stop has coordinates; otherwise an ordered strip. Use collision-aware city labels and show entry/exit, nights, date windows, transfer mode/time and day trips, followed by a city-by-city card ledger and transfer cards |
| Accommodation shortlist | per-city hotel/hostel/private-room/apartment/Airbnb/guesthouse types compared on the total for the same party and nights, with terms, public links and an optional link to the listing photo/source |
| Daily programme | a morning-to-night overview table and one readable timeline per day, with exact starts, durations, effort, booking state, slot alternatives and any complete timed whole-day swaps |
| Rationale | numbered decision cards keep the reason together, bound long prose into readable blocks and put evidence links in a separate source footer |
| Research notes | a bounded, scan-first research-log list, never one large paragraph |
| Coverage | checked, blocked and not-applicable research lanes remain visible; no empty gap |

Any narrative field rendered into the artifact goes through bounded prose blocks.
A long evidence claim is split into readable paragraphs; it is never clipped or
replaced by a summary that drops part of the source record. Evidence and provider
tables become labelled cards on phones, while print keeps stable columns.

Its sections, in the order they are written: an opening trip summary, **Customized
for this trip**, **Accounts, contacts and registrations**, **Choose the
shape of the trip** (for a full comparison: three visual plan cards, each with a
readable route line, nights, total, highlights and provider disclosure), **Cities in
play** (hooks, pitches, images, known-for cues, nearby days, activity links, context
sources and each city's best-fitting stay), **Research coverage**
(the ten-lane matrix with checked and blocked lanes), **Selected route in detail**
(the labeled schematic atlas, the city-by-city ledger and the transfer cards), **Images** (only
images with a licence and a credit), **Options compared** (the compact total/terms
table), **Places to stay, by city** (from version-2 `stays.json`: every city/date
window compares its stay types, totals, terms and links, with a verdict and what was
ruled out), **Holiday programme at a glance** plus day links, then one printed card
per **day**, **On location: cultural field notes** (a readable walk-and-talk card
for every selected base and day trip), the **Budget**, **Why this plan**, current **Sources & evidence**, and a
separate **Historical sources retained for audit** block. Legacy
one-window workspaces render their single comparison
as **Where to sleep**. A section with nothing to say is left out rather than printed
empty.

The customization cards repeat only informed decisions that materially changed the
plan. The dependency cards name the official provider or person, why the connection is
needed, the public page/contact route, registration status, owner and next action.
Passwords, payment details and verification codes are never stored or printed.

Place and activity names link to their verified page when one exists. If the plan has
no safe page for a location, the link is explicitly a map search; it is never
presented as an official venue page.

### Carried pocket edition

The pocket page is the normal review artifact. A self-contained derivative is
available for the person carrying the trip and is the default CLI edition:

```bash
python3 skills/trip-planner/scripts/trip.py render <slug>
```

This writes `trip-pocket.html` with the opening summary, informed customization
choices, accounts/contacts/registrations, route atlas and ledger, selected stay for
each city, at-a-glance programme, every day card, budget, plan rationale and compact
source markers beside each item in the interactive page. Print keeps the booking
essentials, compact slot alternatives, complete whole-day swaps, pace choices and a
focused cultural quick card, while the interactive HTML keeps the full alternative
detail, long cultural sections, source links and read dates. Print shortens the
alternative explanations, keeps the day/date context beside each continuation and
suppresses evidence ids and research appendix content so the carried field guide
stays clean; place and activity names remain clickable. It links to `trip.html` for
the complete alternatives, candidate comparisons and full evidence claims.

The pocket edition is not a second planning pipeline and must not diverge from the
workspace. Its purpose is output economy: a 14–21 day itinerary should remain a
travel guide instead of growing into a research appendix. The complete edition stays
available for audit and rechecking.

### On-location culture edition

When the traveller wants the long cultural notes as a separate reading artifact,
`trip.py render <slug> --edition culture` writes `trip-culture.html` and records
the result in `render-culture.json`. This focused page keeps every selected-base
and day-trip guide: history, people and customs, daily life, food and craft,
sensory details, stories, respect notes, phrases, micro-places and sources. It
omits the route, booking, budget and itinerary appendices, so the user can carry
a compact programme and a complete culture guide separately instead of one
unwieldy PDF. The culture edition needs neither final approval nor a second
planning pass; `trip.py check` remains the gate.

## 3. The day cards, offline

Each day is a card that works with no network, and carries that day's facts:

- the day's stops, in order;
- addresses **in local script**;
- coordinates;
- the opening times **verified**, with the day they were read — the item's `hours`, printed whenever the plan has them (a venue whose hours were never read carries the unverified label instead, per the shared contract);
- an exact booking reference when a real booking has been recorded, never an
  invented reference and never a row of blank underscores repeated on every day;
- booking route, language and no-show terms as separately labelled facts;
- the part of day, exact start and duration;
- walking or hike effort: level, ascent, gradient and surface;
- a lower-effort or rain-safe alternative for the slot where one exists;
- a whole-day replacement with its own departure, daytime blocks, local food or craft
  stop, return time and effort limits where another city is a realistic option;
- the distinction between a local experience and a headline attraction;
- a day title and one-paragraph summary before the timeline;
- the emergency numbers for the destination.

## 4. The PDF

Images are inline: an image enters the page only when `media` holds its licence,
source page and (for an attribution licence) its author, and it is embedded as a
base64 data URI with that credit printed under it. Nothing is fetched at read time,
so a phone in airplane mode shows the same page — and a picture with no recorded
licence is simply not there.

`trip.py render <slug>` builds the carried review edition;
`trip.py render <slug> --edition full` builds the complete audit artifact only
after explicit approval. The PDF is built host-side from the reviewed HTML: the
app itself ships no browser and installs nothing, so the render is the host's job
and the HTML stays the single source of the artifact. A full PDF is not an
automatic part of planning. If the renderer is not in the build, the command says
so rather than substituting a different output.

**Where a finished plan goes.** Four places, and they are separate on purpose:

| Destination | How | What it is |
|---|---|---|
| the workspace page | `data/trips/<slug>/trip.html` | the artifact itself: one self-contained file, readable offline |
| the print edition | the host-side PDF builder | the same page, with a cover and a footer, for paper or a phone |
| the dashboard library | a host-side publisher through the **local dashboard API** (the app's own `kirocrew token` CLI, one fresh token per request, loopback only) | one artifact slug per trip, `trip-<slug>`, updated in place: re-publishing adds no duplicate, and the library keeps the history |
| the notification centre | the agent's own `send_notification` tool (`@kirocrew-core`), which this agent holds for exactly this | one entry per finished plan, posted by the agent itself. The route behind the tool (`POST /api/notifications/agent`) is internal-secret-guarded and validates the calling session, so a host script cannot and should not reach it; the artifact above is what makes the plan findable from the phone |
| an active opportunity watch | the separate `opportunity-alerts` skill and its owner-approved host watcher | transition-only owner-DM iMessage and dashboard alerts for a stated fare, ticket-release, availability or deal condition; never a second booking authority |

The publisher builds its text from the workspace through this skill's own engine, so
the published artifact cannot disagree with the plan on disk. It is run by the host,
never by the app. Opportunity watches are the only scheduled app work; they read
their own watch files and do not poll trip workspaces implicitly.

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
