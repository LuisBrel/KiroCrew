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
├── PROVENANCE.md       the trip's own provenance note
├── trip.html           the artifact
└── media/              licensed images, with attribution
```

`workspace.write` accepts only five names — `request.json`, `profile.json`,
`skeleton.json`, `options.json`, `plan.json`. Everything else is written by the step
that owns it.

## The files

| File | Holds | Writer | Invariant |
|---|---|---|---|
| `request.json` | `departure`, `date_kind`, `party`, `budget{amount, currency, basis}`, `destination_kind`, `destination`, `route_shape`, `vibe`; `date_start`/`date_end` for fixed dates, `window_earliest`/`window_latest` for a window | intake step (`references/intake.md`) | every required key present and non-empty; the budget carries amount, currency and basis; the date fields match `date_kind` |
| `profile.json` | `destination`, `country_codes`, `updated_at` and `categories`: one entry per required category, each `{value, source, url, retrieved_at, reason, valid_from, valid_to}` | `trip.py profile set` (`references/destination-profile.md`) | all 17 categories present; each has a source and a read date; `unknown` carries a reason; `fx`, `entry`, `passport_validity`, `tax_refund`, `payments` past their TTL are errors, not labels |
| `skeleton.json` | `shape` (`single_base` · `multi_city` · `open_jaw`), `entry`, `exit`, `stops[{place, nights, arrival_day_light, tz}]`, `legs[{from, to, mode, minutes, tz_offset, travel_day, arrival_anchor}]` | skeleton step (`references/route-skeleton.md`) | shape and stop count agree; the first stop's arrival day is light; every leg has a time zone offset and names real stops; 2 nights per stop, 3 after a leg of 120 min or more; a leg of 180 min or more is marked a travel day and carries no anchor; the last night is not the departure day |
| `sources.jsonl` | one evidence line per claim — see below | research and compose steps (`tripdesk/evidence.py`) | see below |
| `cards/<sha>.json` | one page's card plus its allow-listed fields, keyed by the SHA-256 of the normalised page text | quarantine pipeline (`tripdesk/cards.py`) | one card per page; no raw page text on disk; a flagged card carries no fields |
| `options.json` | `alternatives[]`: an `id`, a `total`, and evidence ids | shortlist step | 2–4 alternatives, each with a total price (amount, currency, `as_of`, terms, `total_included`) and at least one resolvable evidence id |
| `plan.json` | `days[]` (`date`, `variants{chill, balanced, active}` with `items[]`, `weather_alternate`); `legs[]` (`from`, `to`, `tz_offset`, `arrival_date`, price); `budget{total, unknown_spend}`; `pitch[]` (`sentence` + evidence ids) | compose step | all three variants present with items; every day has a weather alternate, and anything it swaps with is a day in the plan; every item cites an existing evidence id; every inter-city leg has a zone offset and an arrival date; the budget has a total and a non-empty unknown-spend line; every pitch sentence cites an id |
| `pricecards.md` | prepared searches for sites that forbid automation: the site, what to look up, what to record — so the owner reads the price themselves | research step | each card names the site and the number to capture. Judgement; `check` does not open it |
| `stays.json` | the lodging comparison: every candidate with its kind and basis, the totals for this party over these nights, the verdict, what the preferences ruled out and what the cheaper option gave up | `trip.py stay <slug> --candidates file.json` (`references/lodging.md`) | a candidate without a basis is refused rather than compared; the file is what the plan's **Where to sleep** table and its lodging budget line both come from. Judgement; `check` does not open it |
| `PROVENANCE.md` | the trip's provenance note: what was read and when, what is `owner-read`, what is blocked, what stays unknown | compose step | every claim maps to an id in `sources.jsonl`. Judgement; `check` does not open it |
| `trip.html` | the rendered artifact — self-contained (`references/output-format.md`) | render step (`trip.py render`) | sources and read dates carried inline. Judgement; `check` does not open it |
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
| `price` | requires `as_of` and `currency`; a status other than `read` may not carry one |

The log refuses the wrong set, an empty claim, a claim with no link and no source, a
price with no date or no currency, and any price on a blocked read. `check` adds the
freshness warnings: a fetched price past 24 h, an owner-read price past 72 h, a
blocked read the plan must show as blocked, and evidence lines nobody cited.

## What the checker enforces, and what it cannot

`python3 skills/trip-planner/scripts/trip.py check <slug>` exits **0** ok, **1**
refused, **2** usage or bad input. It enforces:

- citations: every option, day item and pitch sentence resolves to an existing id;
- prices dated, currency-labelled and complete, and never carried by a blocked read;
- days with all three variants and a weather alternate;
- legs with time zone offsets and arrival dates;
- every required profile category present, sourced and dated;
- a budget total and an unknown-spend line.

It cannot enforce whether a fact is **true**. It cannot tell that hours were omitted
or invented, that a venue is open, or that a number came from the page it claims. A
green check means the plan is complete, cited and labelled — never that it is
correct. Two consequences worth stating plainly: a stale-but-present date passes, and
`pricecards.md`, `PROVENANCE.md`, `trip.html` and `media/` are outside the checker
entirely, so their quality is the writer's judgement and nobody else's.

## `watch.json`, the pre-departure watch

Optional. Written by the user, or by the planner with the user's yes, and read by a
host-side watcher that lives outside this app: a trip workspace is the source of
truth, and the watcher has no opinion of its own.

| Key | Meaning |
|---|---|
| `departure_date` | the date the T-48 h and T-24 h checkpoints count back from |
| `options[]` | what to re-check: `id`, `label`, `url`, and the `fields` that matter (a price, an availability line) |
| `options[].lane` | `http` (default) or `browser`. Use `browser` for a page that renders its prices client-side or answers a plain fetch with a challenge, with `site` naming the pack whose recipe reads it (`google-flights`, `skyscanner`, `booking`) |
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
challenge (Booking.com). Those use `"lane": "browser"` with the site's pack, which is
how the SJ monitor in this workspace already reads its operator's site. Measured on
the acceptance trip: with the plain lane both sources reported `blocked` on every
run; with the browser lane both read a price (€174 and €356) and nothing was
invented. The browser lane's marker check is what stops a mismatch: the flight
option requires the page to still say `taxes + fees for 2 adults`, so a one-adult
price can never be compared against a two-adult plan.
