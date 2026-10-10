# State schema

This file documents the date-planner state store so a model can query it without
reading `scripts/plan.py`. Load it when writing to state, reading history, or
interpreting a `check` result.

It is transcribed from the script. If the two ever disagree, the script is the
truth and this file is the bug.

---

## 1. Layout

```
state/
├── partner.md          hand-edited preferences (assets/templates/partner.md)
├── history.jsonl       one record per completed plan, append-only
├── ideas.jsonl         candidate venues and ideas not yet used
└── plans/<slug>.json   one file per plan, rewritten in place
```

`state/` is gitignored. It holds another person's preferences, constraints, and the
addresses of places they have been (`references/ethics.md` §5).

Create it once:

```bash
python scripts/plan.py init
```

---

## 2. The plan JSON

`plans/<slug>.json`. Slug is lowercase-with-hyphens, 2–61 characters.

### Plan-level fields

| Field | Type | Required | Notes |
|---|---|---|---|
| `slug` | string | yes | matches the filename |
| `created_at` | ISO timestamp | yes | `2026-07-28T09:00:00` |
| `city` | string | **yes** — ERROR without it | a plan with no city cannot be verified |
| `area` | string | no | neighbourhood |
| `date` | ISO date | yes | `2026-08-14`. Day of week drives every closure check |
| `mood` | one of the 10 | warns if unset | see §3 |
| `occasion` | string | no | |
| `party` | int | yes | default 2 |
| `budget` | number or null | warns if null | per plan unless stated otherwise |
| `currency` | string | no | default `EUR`. Never converted |
| `transit_cost` | number | no | **both directions** |
| `tips_expected` | bool | no | default true; adds 10% to food and drink |
| `hard_end` | `HH:MM` | no | the plan must finish by this |
| `constraints` | array of strings | no | each must be addressed by a stop, or META004 warns |
| `start_from` | string | no | where the user begins |
| `return_trip` | string | warns if empty | how the evening ends and whether last service runs |
| `fallback` | string | no | plan-level fallback prose |
| `stops` | array | yes | see below |
| `approved` | bool | yes | Gate 4. Set only by `approve --approved` |
| `approved_at` | ISO timestamp | when approved | |
| `status` | string | yes | `draft` · `approved` · `done` |

### Stop fields

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | string | yes | |
| `kind` | one of the 11 | yes | see §3. `outdoor` and `walk` require a rain plan |
| `address` | string | strongly | a name without an address is a search task |
| `arrive` | `HH:MM` | **yes** | 24-hour |
| `minutes` | int | **yes** | how long you are there |
| `cost` | number or null | warns if null | **use 0 for free, not blank** |
| `travel_next` | int | yes if not last | minutes to the next stop |
| `travel_mode` | string | no | `walk` · `metro` · `taxi` · `drive` |
| `booked` | bool | no | more than one booked stop warns |
| `book_lead` | string | warns if booked and empty | e.g. `book by Wednesday` |
| `opens` | `HH:MM` | no | arriving before it is an ERROR |
| `closes` | `HH:MM` | no | ending after it is an ERROR |
| `last_entry` | `HH:MM` | no | arriving after it is an ERROR |
| `kitchen_closes` | `HH:MM` | no | seated under 45 min before it warns |
| `verified` | ISO date | **yes** — ERROR without it | Gate 2 |
| `source` | string | **yes** — ERROR without it | URL, or `phone 2026-07-28` |
| `unverified_ok` | bool | no | downgrades VERIFY001 to a WARN; the output must then label it |
| `outdoor` | bool | no | forces the rain-plan requirement |
| `rain_alternative` | string | required if outdoor | ERROR without it |
| `note` | string | no | |

**The hours fields exist so a check can run.** Leaving `closes`,
`kitchen_closes`, `last_entry`, `verified` or `source` blank does not make the plan
pass — it makes it fail, or it silently skips the check that would have caught the
problem. That is the point.

### A complete valid plan

This one passes `check` with zero findings.

```json
{
  "slug": "lisbon-friday",
  "created_at": "2026-07-28T09:00:00",
  "city": "Lisbon",
  "date": "2026-08-14",
  "mood": "low-key",
  "party": 2,
  "budget": 100.0,
  "currency": "EUR",
  "transit_cost": 6.0,
  "tips_expected": true,
  "hard_end": "23:30",
  "constraints": ["vegetarian"],
  "return_trip": "last metro Baixa-Chiado 01:00, checked 2026-07-28",
  "approved": false,
  "status": "draft",
  "stops": [
    {
      "name": "Bar A", "kind": "drinks", "address": "Rua X 1",
      "arrive": "19:15", "minutes": 35, "cost": 12.0,
      "travel_next": 12, "travel_mode": "walk", "booked": false,
      "closes": "00:00", "verified": "2026-07-28",
      "source": "https://example.com/a",
      "note": "quiet street, outside seating"
    },
    {
      "name": "Restaurant B", "kind": "dinner", "address": "Rua Y 2",
      "arrive": "20:30", "minutes": 90, "cost": 58.0,
      "travel_next": 8, "travel_mode": "walk", "booked": true,
      "book_lead": "book by Wednesday", "closes": "23:30",
      "kitchen_closes": "22:30", "verified": "2026-07-28",
      "source": "https://example.com/b", "note": "vegetarian: 4 mains"
    },
    {
      "name": "Cafe C", "kind": "dessert", "address": "Rua Z 3",
      "arrive": "22:30", "minutes": 45, "cost": 9.0,
      "travel_next": 0, "closes": "01:00", "verified": "2026-07-28",
      "source": "https://example.com/c"
    }
  ]
}
```

---

## 3. Closed sets

**Moods** (10): `low-key` `romantic` `adventurous` `cultured` `playful`
`celebratory` `restorative` `long-distance` `repair` `general`

**Kinds** (11): `dinner` `lunch` `drinks` `coffee` `activity` `culture` `outdoor`
`walk` `show` `dessert` `other`

**Outcomes** (5): `great` `good` `mixed` `poor` `cancelled`

Anything outside these is rejected with exit 2. The sets are closed so that
`recall` output is comparable across months.

---

## 4. history.jsonl

One record per `plan.py log`. Append-only.

```json
{"id": "H1", "logged_at": "2026-08-15T10:00:00", "slug": "lisbon-friday",
 "city": "Lisbon", "date": "2026-08-14", "mood": "low-key", "occasion": "",
 "outcome": "good", "venues": ["Bar A", "Restaurant B", "Cafe C"],
 "kinds": ["drinks", "dinner", "dessert"], "spent": 95.0,
 "note": "the tiled walk was what she mentioned", "repeat": true,
 "never_again": false}
```

`repeat` means worth doing again. `never_again` means do not — and the **reason**
goes in `partner.md`, because a bare do-not-repeat gets misapplied
(`references/partner-memory.md` §7).

`spent` against the plan's estimate is how you find out the budget model is wrong.

---

## 5. partner.md

Hand-edited markdown, with the section headings from
`assets/templates/partner.md`: Likes · Avoid · Constraints · Pacing · What worked ·
Never repeat · Dates that matter.

**Keep the headings stable** — `plan.py partner set` inserts under them by name.

```bash
python scripts/plan.py partner set --likes "tiled facades" --avoid "loud rooms"
python scripts/plan.py partner set --worked "the walk mattered more than dinner"
```

It will not insert a duplicate line.

---

## 6. ideas.jsonl

Candidate venues and ideas surfaced but not yet used. Append-only, free-form
beyond `id` and `created_at`. Useful for the "somewhere we keep meaning to go" case,
and read during Mode B so a good candidate is not rediscovered from scratch.

---

## 7. Dates and times

- **Dates:** ISO only — `2026-08-14`. Relative dates (`Friday`, `next weekend`) are
  **rejected with exit 2**, deliberately: a stored plan outlives the conversation
  that wrote it, and day-of-week is exactly what every closure check depends on.
- **Times:** `HH:MM`, 24-hour, zero-padded or not (`9:15` and `09:15` both parse).
- **Timestamps:** `2026-07-28T09:00:00`.
- **Past midnight:** a closing time earlier than the arrival is treated as the next
  day, so `closes: "01:00"` on a 22:30 stop is 25:00. Cutoffs
  (`last_entry`, `kitchen_closes`) only wrap if they are before 06:00 — otherwise
  "last entry 19:00, you arrive 19:15" is the failure being checked for.
  The timeline prints `01:00+1` for a next-day time.

---

## 8. Subcommand reference

| Command | Required flags | Writes | Exit |
|---|---|---|---|
| `init` | — | the store | 0 |
| `new` | `--slug --city --date` | `plans/<slug>.json` | 0, or 2 if it exists (use `--force`) |
| `add-stop` | `--slug --name --arrive --minutes` | the plan; **revokes approval** | 0 / 2 |
| `set` | `--slug` | the plan; **revokes approval** | 0 / 2 |
| `check` | a slug or path | nothing | **0** clean · **1** findings · 2 unreadable |
| `approve` | `--slug --approved` | `approved: true` | **0** · **1** if `check` has ERRORs · **2** without `--approved` |
| `log` | `--slug --outcome` | `history.jsonl`; status → `done` | 0 / 2 |
| `recall` | — | nothing | 0 |
| `debrief` | `--slug` | nothing | 0 |
| `partner set` | one of `--likes/--avoid/--never/--worked` | `partner.md` | 0 |
| `explain` | a rule id | nothing | 0 / 2 |
| `self-test` | — | a temp dir | 0 / 1 |

Add `--root PATH` **before** the subcommand to use a store elsewhere.

**Two refusals worth knowing:**

- `approve` without `--approved` exits **2** and prints what to show the user. This
  is Gate 4 made mechanical; it cannot be reasoned past.
- `approve` on a plan with ERROR findings exits **1** and names them.
- Any `add-stop` or `set` after approval sets `approved: false` and says so.
  Approval covers **that plan, once.**

---

## 9. The rule ids

| Rule | Meaning |
|---|---|
| `TIME001` | a stop starts before the previous one plus travel has finished |
| `TIME002` | slack under 15 min (25 before a booked stop) |
| `TIME003` | arrival after last entry, too close to it, or before opening |
| `TIME004` | seated under 45 min before the kitchen closes, or after it |
| `TIME005` | the plan runs past `hard_end` |
| `TIME006` | over 300 minutes end to end — a day out, not an evening |
| `TIME007` | a stop ends after the venue closes |
| `TIME008` | no `return_trip` recorded |
| `STOP001` | more than 3 stops |
| `STOP002` | more than one booked stop |
| `STOP003` | no stops |
| `VERIFY001` | no `verified` date or no `source` — Gate 2, no override |
| `VERIFY002` | verification over 14 days old, or dated in the future |
| `VERIFY003` | booked with no `book_lead` |
| `MONEY001` | over budget (WARN inside 10%, ERROR beyond) |
| `MONEY002` | no budget stated |
| `MONEY003` | a stop with no cost — use 0 for free |
| `WEATHER001` | an outdoor stop with no `rain_alternative` |
| `META001` | no mood, or an unknown one |
| `META002` | no city |
| `META003` | the date is in the past |
| `META004` | a constraint no stop addresses |

`python scripts/plan.py explain TIME002` prints the rationale for any of them.

---

## 10. Common queries

```bash
# What have we done in this city?
python scripts/plan.py recall --city Lisbon

# What worked, and what must never be repeated?
python scripts/plan.py recall --limit 20        # then read partner.md

# Is this plan sound?
python scripts/plan.py check <slug>

# What is still unverified?
python scripts/plan.py approve --slug <slug> --approved   # lists them on success

# Which venues have we already used more than once?
python scripts/plan.py recall                   # the tail of the output
```

---

## 11. Privacy

Everything here is about a real other person. `state/` is gitignored; nothing in it
goes to a web search, an API, or any external service — including "just the name",
because a name plus a city plus a venue is identifying.

On a deletion request: delete it, do not archive it, do not ask why, and confirm
what was removed.
