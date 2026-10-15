# Provenance — every claim carries its source

The plan is only as good as what stands behind each line. This file is the contract
for that, and `trip.py check` enforces the mechanical parts of it.

## One line per claim

`data/trips/<slug>/sources.jsonl`, one JSON object per line:

| Field | Meaning |
|---|---|
| `id` | `src_0001`… — what the plan and the artifact cite |
| `claim` | the assertion in one sentence |
| `url`, `source` | where it came from; at least one must exist or the line cannot be written |
| `kind` | `fetched` (we read it) · `owner-read` (the user read it in their own browser) · `official-doc` (a government or operator document) |
| `trust` | `classified` (a tool-less classifier looked at the page) · `heuristic-only` (no model was available — weaker) · `not-applicable` |
| `status` | `read` · `partial` · `blocked` · `unavailable` |
| `retrieved_at` | ISO timestamp of the read |
| `valid_from`, `valid_to` | for rules that change on a date |
| `price` | `{amount, currency, as_of, total_included[], terms, verify_yourself}` |

## The rules that make it real

1. **No claim without a link.** A claim with no `url` and no `source` cannot be
   recorded at all — not "unverified", *not written*. This is what makes the
   artifact's appendix complete rather than decorative.
2. **A blocked read never becomes a number.** A page behind a bot check, a login or
   an outage is recorded as `blocked` with the URL and the reason, and it carries no
   price. The plan says "could not read — check here", with the link.
3. **`owner-read` is never rendered as `fetched`.** When the user reads a price in
   their own browser (which is the honest route for sites that forbid automation),
   it is recorded as owner-read, with the day they read it. It is often the *better*
   number — logged-in, member rates, real baggage — and it must stay distinguishable.
4. **Freshness is per fact type, and the tighter bound wins**: fetched price 24 h,
   owner-read price 72 h, advisory 7 days, venue facts 14 days, background 30 days.
   Past the bound: re-check or label. Never silently reuse. A line says which it is
   (`record --fact venue|advisory|background`), which is what lets `check` apply the
   bound; a stamp dated ahead of today is refused rather than counted as fresh.
5. **Total cost, not headline.** A price line carries what it includes; a fare quoted
   without bags, seats and transfers is labelled as not comparable — and `check` warns
   when a price line in the spine says nothing about what it covers.
6. **Currency and date, always.** A number with no currency is not a price. A
   converted figure shows the rate and its date, and the original stays visible.

## In the artifact

Every row carries its source link and read date inline; the closing **Sources &
evidence** section lists every line, grouped by kind, so `owner-read` and `fetched`
are visibly separate. `trip.py sources <slug>` prints the same list for the chat.

## The pitch

The closing narrative — what was researched, what is recommended and why, what was
rejected and on what grounds, what is uncertain — cites evidence ids sentence by
sentence. No sentence without one. If a recommendation cannot be sourced, it is
written as a judgement call, labelled as one, and separated from the sourced facts.

## Known limits, stated rather than hidden

The tools cannot see: the user's card FX spread, ATM fees, a hotel's willingness to
upgrade, an airline's schedule change after the plan is written, or anything behind a
login the user did not authorize. Each of those becomes an `unknown spend` line, a
pre-departure re-check, or a named gap — never silence.
