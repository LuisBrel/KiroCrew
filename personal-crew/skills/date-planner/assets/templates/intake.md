# Intake — the six inputs

Gate 1. Ask **once**, compactly, with your best guess as a default so the user can
just say "yes". Six questions in a row is worse than one good guess.

Read `state/partner.md` and `state/history.jsonl` **first** — half of this is
usually already answered.

Full phrasing and defaults in `references/intake.md`.

---

## The six inputs

| # | Input | Why the plan breaks without it | Default to offer |
|---|---|---|---|
| 1 | **City / area, and where you start from** | a plan across town is a different plan | the city from the last plan |
| 2 | **Date and time window** | day of week decides closures; Monday and Sunday are traps | the next Friday evening, absolute date |
| 3 | **Budget**, for how many, including travel or not | a budget ignoring tips and transit is not a budget | the median of past plans |
| 4 | **Mood** — one of the nine | mood governs structure, not just venue | low-key |
| 5 | **Constraints** — dietary, access, sober, kids, noise, hard end time | a constraint that fails at the table is the plan failing | whatever is in `partner.md` |
| 6 | **Who this is for**, and the relationship stage | a first date and a 12th anniversary have opposite rules | from `partner.md` |

---

## The single intake message

Under 60 words, defaults pre-filled, one question mark.

> Lisbon, this Friday 2026-08-14, around €100 for two, low-key — same as last
> time? And is there anything to avoid this week?

If the user gives only "plan a date": ask that once, then **proceed under stated
assumptions** rather than blocking. Write them at the top of the plan:

> Assuming: Lisbon, Friday 2026-08-14, ~€100 for two, low-key, home by midnight.
> Say if any of that is wrong.

---

## The nine moods

`low-key` · `romantic` · `adventurous` · `cultured` · `playful` · `celebratory` ·
`restorative` · `long-distance` · `repair`

Definitions and what each one fails at: `references/moods.md`. Pick one
deliberately — it sets venue type, noise level, timing, and how much talking the
plan requires.

---

## What not to ask

- Anything you can look up.
- Anything already in `partner.md`.
- **Anything about the other person's private life.** Never research them — no
  social media, no employer, no location. Only what the user tells you
  (`references/ethics.md` §1).

---

## First date

Standard practice, for both people: a public place, each arriving under their own
steam, a stated end time, someone knowing where they are, no home addresses. Build
it into the plan rather than mentioning it as a warning.

---

## Recording it

```bash
python scripts/plan.py new --slug lisbon-2026-08-14 --city Lisbon \
    --date 2026-08-14 --budget 100 --party 2 --mood low-key \
    --hard-end 23:59 --transit-cost 6 \
    --constraint vegetarian --start-from Baixa
```

Every flag maps to an input above. Relative dates are rejected — a stored plan
outlives the conversation, and day-of-week is exactly what closures depend on.
