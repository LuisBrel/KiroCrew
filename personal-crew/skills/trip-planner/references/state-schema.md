# State schema — one trip workspace on disk

One trip is one slug directory under the app's git-ignored `data/`. A slug with `/`,
`\` or a leading `.` is refused, so a trip cannot escape `data/trips/`.

```
data/trips/<slug>/
├── request.json        the intake answers
├── profile.json        the destination profile, sourced per category
├── skeleton.json       stops, nights, legs, entry and exit
├── sources.jsonl       one evidence line per claim, append-only
├── cards/<sha>.json    one quarantine card per page, keyed by content hash
├── options.json        the compared shortlist
├── plan.json           days, variants, legs, budget and the pitch
├── pricecards.md       prepared searches the owner runs themselves
├── stays.json          the ranked stays, and which one was taken
├── render.json         what the last render produced, and the gate's verdict
├── final-approval.json the owner-approved full-edition input hashes and wording
├── history.jsonl       one line per stage the run recorded (append-only)
├── sources.jsonl.lock  the spine's write lock — empty, expected, not corruption
├── PARTIAL.md          written only when a run passed its wall-clock limit
├── superseded-<stamp>/  a trip started over with `init --force`
├── PROVENANCE.md       the trip's own provenance note
├── trip.html           the artifact
└── media/              licensed images, with attribution
```

`data/trips/_planner-profile.json` is the one cross-trip file beside the slug
directories. It is schema 1, mode 0600 and contains only reusable planning
preferences plus passport expiry. It accepts no passport number, payment detail,
credential or unknown field.

`workspace.write` accepts only five names — `request.json`, `profile.json`,
`skeleton.json`, `options.json`, `plan.json`. Everything else is written by the step
that owns it.

`plan.json` may carry `culture_guides[]`: one sourced walk-and-talk card for each
selected overnight base and named day trip. The contract is
[`culture-guide.md`](culture-guide.md). A full-route plan missing any selected place
is complete enough to draft but cannot receive final approval.

## The files

| File | Holds | Writer | Invariant |
|---|---|---|---|
| `../_planner-profile.json` | reusable home-airport, loyalty, seat, baggage, dietary, accessibility, pace, stay and passport-expiry preferences | `trip.py preferences save --file <json>` | schema 1; mode 0600; allow-listed fields only; no identity numbers, payment details or credentials |
| `request.json` | `departure`, `date_kind`, `party`, `budget{amount, currency, basis}`, `destination_kind`, `destination`, `route_shape`, `vibe`; `date_start`/`date_end` for fixed dates, `window_earliest`/`window_latest` for a window; optional `parameters{pace, interests, must_haves, deal_breakers, stay_preferences, lodging_types, transport, accessibility, dietary, day_start, day_end, nightlife, max_ascent_m, max_gradient_percent, hike_preference, alternatives_per_day, schedule_style, booking_style, notes}`; `created_at` and `run_started_at` | intake and brief changes (`references/intake.md`); `trip.py init <slug> --file <request.json>` | every required key present and non-empty; the budget carries currency and basis, plus an amount unless `basis` is explicitly `research_first`; the date fields match `date_kind`; changed brief fields trigger the affected research and comparison stages |
| `profile.json` | `destination`, `country_codes`, `updated_at` and `categories`: one entry per required category, each `{value, source, url, retrieved_at, reason, valid_from, valid_to}` | `trip.py profile set` (`references/destination-profile.md`) | all 17 categories present; each has a source and a read date; `unknown` carries a reason; `fx`, `entry`, `passport_validity`, `tax_refund`, `payments` past their TTL are errors, not labels |
| `skeleton.json` | `shape` (`single_base` · `multi_city` · `open_jaw`), `entry`, `exit`, `stops[{place, nights, arrival_day_light, tz, coords?, start?, end?, theme?, day_trips?}]`, `legs[{from, to, mode, minutes, tz_offset, travel_day, arrival_anchor}]` | skeleton step (`references/route-skeleton.md`) | shape and stop count agree; the first stop's arrival day is light; every leg has a time zone offset and names real stops; 2 nights per stop, 3 after a leg of 120 min or more; a leg of 180 min or more is marked a travel day and carries no anchor; the last night is not the departure day |
| `sources.jsonl` | one evidence line per claim — see below | research and compose steps (`tripdesk/evidence.py`) | see below |
| `cards/<sha>.json` | one page's card plus its allow-listed fields, keyed by the SHA-256 of the normalised page text | quarantine pipeline (`tripdesk/cards.py`) | one card per page; no raw page text on disk; a flagged card carries no fields |
| `options.json` | `alternatives[]`: an `id`, label, total and evidence ids. In `comparison.mode: full_routes`, each also carries `route`, `cities[]`, `highlights[]`, `providers[]`, `best_for` and `tradeoffs[]` | shortlist step | legacy (no `comparison.mode`): 2–4 priced alternatives. Full comparison (`comparison.mode: full_routes`): the default is three complete plans (the gate accepts 3–4), two different city/nights routes, a city card for every stop, three highlights and transport/lodging/activity providers per plan |
| `plan.json` | `days[]`; optional `schedule_schema: 2`; `legs[]`; `budget{total, unknown_spend}`; `pitch[]`; optional `customization{choices[{topic, choice, why}]}`; optional `dependencies[{kind, name, provider, why, url, status, owner, contact, next_action, evidence[]}]`; and, for full comparison, `research{scan_notes, coverage, providers}`. A schema-2 day may carry `alternate_days[{title, place, summary, evidence, items[]}]` | compose step | all three day variants; cited items and pitch; budget completeness; plus all ten research lanes recorded as checked, blocked or not_applicable. Customization choices record informed answers. Dependencies list every needed account, registration, company or contact, its purpose and next owner. Schema 2 additionally requires periods, real starts, alternatives, local experiences and effort limits. Whole-day swaps require ordered timed items, local context, citations and the same effort ceilings |
| `pricecards.md` | prepared searches for sites that forbid automation: the site, what to look up, what to record — so the owner reads the price themselves | research step | each card names the site and the number to capture. Judgement; `check` does not open it |
| `stays.json` | version 1: one comparison. Version 2: `stays[]`, one per city/date block, each with stay types, totals, terms, links, optional listing-photo links, verdict and ruled-out choices | `trip.py stay <slug> --candidates file.json` (`references/lodging.md`) | a candidate without a basis or evidence is refused; a property link should point to the result/property and terms link to the written terms; a listing-photo link is public HTTP(S) and never hotlinked into the offline page |
| `PROVENANCE.md` | the trip's provenance note: what was read and when, what is `owner-read`, what is blocked, what stays unknown | compose step | every claim maps to an id in `sources.jsonl`. Judgement; `check` does not open it |
| `trip-pocket.html` | the carried review artifact — self-contained and compact (`references/output-format.md`) | default render step (`trip.py render`) | route, selected stays, daily programme, booking essentials and all interactive alternatives; print keeps the route, bookings, compact slot and whole-day alternatives, pace choices and cultural quick cards while omitting raw source ids and the research appendix |
| `trip-culture.html` | focused full culture reading artifact (`references/output-format.md`) | `trip.py render --edition culture` | selected-base and day-trip history, people, customs, daily life, food, details, stories, respect, phrases, micro-places and source links without route or budget appendices |
| `render-culture.json` | result of the latest culture render | `trip.py render --edition culture` | separate from `render.json`, so generating the reading edition cannot overwrite the current programme's render receipt |
| `trip.html` | the complete audit artifact — self-contained (`references/output-format.md`) | explicit final step (`trip.py render --edition full`) | every comparison and evidence claim; not generated merely because a workspace exists |
| `render.json` | what the render produced and what the gate said: `check_ok`, `check_errors`, `pages_driven`, `degradation`, `blocked`, `images`, `unreadable` counts | render step | the verdict travels with the page; a host reads this instead of parsing the artifact. `check` does not open it |
| `final-approval.json` | owner wording, timestamp, route and budget snapshot, and SHA-256 hashes of the five planning inputs plus `sources.jsonl` and `stays.json` | `trip.py approve-final` after the gate passes, stale facts are refreshed and current blocked or unverified facts are resolved | the full edition is refused until this exists, every input hash still matches, price/venue/advisory evidence is fresh, a full-route trip has three to six customization choices and no current blocked or unverified fact remains |
| `history.jsonl` | one line per recorded stage (`advance`), append-only, with the note and the time | run steps (`trip.py advance`) | the clock and `PARTIAL.md` report `stages_done` from it, de-duplicated |
| `media/` | licensed images with their attribution, one record per image name | research step (`trip.py media`) | every image carries its licence and attribution; the file itself must exist, be inside this folder (a file elsewhere is copied in), and be small enough to inline — 8 MB. `check` does not open it |

## `sources.jsonl`, the citation spine

One JSON object per line. A claim with no `url` and no `source` cannot be written at
all — that is what makes the artifact's appendix complete rather than decorative.

```json
{"id": "src_0001", "claim": "…", "url": "https://…", "source": "…",
 "kind": "fetched", "trust": "classified", "status": "read",
 "retrieved_at": "2027-01-05T09:00:00+00:00", "valid_from": null,
 "valid_to": null,
 "price": {"amount": 58, "currency": "EUR", "as_of": "2027-01-05",
           "total_included": [], "terms": "…", "verify_yourself": false}}
```

| Field | Closed set / rule |
|---|---|
| `kind` | `fetched` · `owner-read` · `official-doc` |
| `trust` | `classified` · `heuristic-only` · `not-applicable` |
| `status` | `read` · `blocked` · `unavailable` · `partial` |
| `valid_from`, `valid_to` | optional; for rules that change on a date |
| `fact` | optional, and what makes the other halves of the freshness rule real: `price` (the 24 h / 72 h bounds follow `kind`), `venue` (14 days), `advisory` (7 days) or `background` (30 days). A line that declares one is warned when it is past its bound; a stamp dated in the future is an error. `record --fact venue` and the `fetch` writes set it |
| `price` | requires `as_of` and `currency`; a status other than `read` may not carry one |
| `superseded_by`, `superseded_reason` | optional audit fields for an earlier read retained after re-planning. The line stays visible in the evidence appendix but is not presented as current and does not create a false stale-price or uncited-current warning |

The log refuses the wrong set, an empty claim, a claim with no link and no source, a
price with no date or no currency, and any price on a blocked read. `check` adds the
freshness warnings: a fetched price past 24 h, an owner-read price past 72 h, a declared
venue / advisory / background fact past its bound, a price that does not say what it
includes ("label it as not comparable"), a blocked read the plan must show as blocked,
and evidence lines nobody cited. Evidence marked `superseded_by` or
`superseded_reason` is counted as historical instead of being presented as an
uncited current fact.

## What the checker enforces, and what it cannot

`python3 skills/trip-planner/scripts/trip.py check <slug>` exits **0** ok, **1**
refused, **2** usage or bad input. It enforces:

- citations: every option, day item and pitch sentence resolves to an existing id;
- prices dated, currency-labelled and complete, and never carried by a blocked read;
- days with all three variants and a weather alternate;
- legs with time zone offsets and arrival dates;
- every required profile category present, sourced and dated;
- a budget total (an object with an amount and a currency) and an unknown-spend line, and
  a number on every budget line, all in the total's currency;
- a shortlist of **2 to 4** alternatives, with a recorded choice and a reason once there
  are two — a shortlist of one is a decision already taken, and `compare` refuses to rank
  it;
- in `comparison.mode: full_routes`, at least three complete plans, two materially
  different route signatures, per-plan highlights and providers, and all ten research
  lanes recorded;
- the **search envelope** (`tripdesk/limits.py`): at most 6 stops, 4 alternatives, 3
  transport modes, 6 date windows (`request.window_candidates`) and 5 lodging candidates
  per stop (`request.lodging_candidates`). The ceiling is enforced rather than advised, so
  a run cannot quietly turn into an all-day sweep;
- declared fact types past their bound: a line that says it is a `venue` fact (14 days),
  an `advisory` (7 days) or `background` (30 days) is warned when it is older, and a
  stamp dated in the future is an error rather than a fresh read.
- for `schedule_schema: 2`: day title and summary, valid day type and periods, exact
  start times and durations, morning/afternoon/evening-or-night coverage on full days,
  local experiences, requested slot alternatives, effort facts for walking and hiking,
  the brief's ascent and gradient ceilings, and complete sourced whole-day swaps when
  the plan offers another city as a replacement day.

It cannot enforce whether a fact is **true**. It cannot tell that hours were omitted
or invented, that a venue is open, or that a number came from the page it claims. A
green check means the plan is complete, cited and labelled — never that it is
correct. Two consequences worth stating plainly: a stale-but-present date passes, and
`pricecards.md`, `PROVENANCE.md`, `trip.html` and `media/` are outside the checker
entirely, so their quality is the writer's judgement and nobody else's.

## `watch.json`, the pre-departure watch

Optional. Written by the user, or by the planner with the user's yes, and read by
the host-side `opportunity-alerts` runner: a trip workspace is the source of truth,
and the watcher has no opinion of its own. The runner's source ships with Personal
Crew; delivery is the native iMessage owner DM with the dashboard as its named
fallback.

| Key | Meaning |
|---|---|
| `departure_date` | the date the T-48 h and T-24 h checkpoints count back from |
| `options[]` | what to re-check: `id`, `label`, `url`, and the `fields` that matter — the watcher compares prices today (`"fields": ["price"]`); a phrase the page must still contain goes in `require_text` |
| `options[].lane` | `http` (default) or `browser`. Use `browser` for a page that renders its prices client-side or answers a plain fetch with a challenge, with `site` naming the pack whose recipe reads it. Four packs have a watcher lane — `google-flights`, `skyscanner`, `booking`, `airbnb`; `vendor-skills/ego-browser/references/sites/README.md` indexes every pack, and `sj` is a pack the watcher has no extractor for (the page it serves without a session states no price — probed 2026-10-15 — and the SJ monitor's own script is the working precedent for that site) |
| `options[].site` | the site pack the browser lane reads through; required when `lane` is `browser` |
| `options[].wait_ms` | how long the browser waits for the client-rendered page, 1000–30000 ms |
| `options[].require_text` | a string the page must still contain, so a silent redesign reads as unreadable rather than as unchanged |
| `alert.price_delta` / `alert.price_delta_percent` | the move worth a message; below it, nothing is sent |
| `interval_minutes` | how often a run may check |

Rules the watcher must keep, matching this file's provenance rules: it records only
what the page states, in the currency it states; it never converts; a page it cannot
read is recorded as `blocked` with the reason and produces **no number and no alert**;
a failed run keeps the last good values; and it messages only on a real change or a
checkpoint. Its own state is not part of this workspace — it keeps its last values,
history and incident bundles beside itself, so an app update can never touch them.

Two more rules that only show up over time. A message a dry run deferred is carried
to the next live run — **except** an "unreadable" message, which describes a
condition: if the page reads again before that run, the message is dropped rather
than delivered late as news of a problem that is over (a deferred *change* is always
delivered, because it is news nobody has had yet). And an alert fires on a
transition, not on a state: a page that has been unreadable for ten runs is reported
once, not ten times.

**A challenging page is watched through the browser lane, not skipped.** The plain
lane is a keyless fetch: right for a server-rendered page, useless for a
client-rendered one (Google Flights) or one that answers a plain fetch with a
challenge (Booking.com). Those use `"lane": "browser"` with the site's pack. Measured on
the acceptance trip: with the plain lane both sources reported `blocked` on every
run; with the browser lane both read a price (€174 and €356) and nothing was
invented. The browser lane's marker check is what stops a mismatch: the flight
option requires the page to still say `taxes + fees for 2 adults`, so a one-adult
price can never be compared against a two-adult plan.
