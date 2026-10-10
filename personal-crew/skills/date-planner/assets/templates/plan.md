# Plan — the output format

What the user actually sees. One screen, executable tonight, no other tabs.

Full rules and six worked examples in `references/output-format.md`.

---

## The template

```
Plan — Friday 2026-08-14, Lisbon, ~€100 for two, mood: low-key
Assuming: you start from Baixa, ~2h30 of it, home by midnight. Say if not.

19:15  Meet at <name>, <street address>.
       Outside seating on a quiet street. €12 for two glasses.
       Open until 00:00 Fri (checked 2026-07-28).

19:50  Walk 12 min east along <street> — the tiled facades are worth the detour.

20:30  Dinner at <name>, <street address>.
       BOOK THIS — small room, fills by Wednesday. Kitchen closes 22:30.
       ~€58 for two with wine. Vegetarian: 4 mains (checked 2026-07-28).

22:30  <name>, <street address>. 8 min walk, open until 01:00, no booking.
       Optional — drop it if the evening has done its work.

If it rains        swap the walk for <indoor thing>, 4 min from dinner.
If it runs long    drop the last stop. Last metro from <station> is 01:00.
You handle         book dinner today, ask for the window table.
                   You pay dinner, they get the first round.
Unverified         <anything> — call <phone> to confirm.

Why this and not something else: one anchor, two walks, and 25 minutes of slack
before the booking. It survives a slow kitchen, which a three-booking evening
would not.

Cheaper alternative: skip the restaurant, eat at <place> (~€30), and spend the
walk time at <place> instead.
```

---

## The rules

**Times are absolute and real.** Every arrival, every walk, every closing time.
Run `plan.py check <slug>` — it does the arithmetic humans get wrong.

**Addresses inline.** A plan without street addresses is a list of names.

**Verification inline, with the date.** `open until 00:00 Fri (checked
2026-07-28)`. Never in a footnote, never implied. Gate 2 has no override.

**The unverified block is mandatory when anything is unverified.** Exact wording:
`⚠ unverified — call first`. Never present an unverified venue as verified.

**The fallback block is not optional.** Rain, overrun, and a return trip. In most
cities rain is a coin flip, and `plan.py check` makes a missing rain plan an ERROR
for every outdoor stop.

**"You handle" settles the boring things in advance.** Who books, who pays, how
each of you gets home. Decided now, not at the table.

**One tradeoff line.** Why this plan and not another. This is what makes it a plan
rather than a search result.

**One alternative, in one line.** A different mood or budget, so the user has a
real choice instead of take-it-or-leave-it. One, not three.

**Warmth comes from the specific.** "the tiled facades are worth the detour" does
the work. "an unforgettable evening" does none.

---

## What not to write

No emoji headers. No "Get ready for a magical night!" No adjective stacking
("charming, intimate, cozy"). No four stops. No "a cozy little spot" — name it or
drop it. No relative dates. Nothing you did not verify.

If it could be any city, it is not a plan.

---

## Before presenting

```bash
python scripts/plan.py check <slug>          # Gate 3 — must exit 0
```

Then show the plan and ask. `plan.py approve --slug <slug>` refuses without
`--approved`, and refuses if `check` found an ERROR. `--force` (only when the
user asks) passes every ERROR except VERIFY001: Gate 2 has no override. Editing the plan
afterwards revokes the approval, because approval covers **that plan, once.**
