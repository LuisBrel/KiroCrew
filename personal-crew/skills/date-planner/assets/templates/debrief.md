# Debrief — Mode F

Ask afterwards, record what you learn. This is where the desk compounds: a plan
that references something from three months ago is the whole point.

**Not the same night.** Ask the next day, or when the user brings it up.

---

## The five questions

1. **What worked, specifically?** Not "it was nice" — which part they mentioned
   afterwards. That is the signal.
2. **What would you not repeat?** Venue, pacing, timing, or the whole shape.
3. **Was the pacing right?** Too rushed, too much slack, one stop too many.
4. **What did it actually cost?** Compare against the estimate — a repeated
   underestimate means the budget model is wrong, not that they overspent.
5. **Anything new to remember about what they like?**

---

## Recording it

```bash
python scripts/plan.py log --slug lisbon-2026-08-14 --outcome good --spent 88 \
    --note "the walk along the tiled street was the part they mentioned" --repeat

python scripts/plan.py partner set \
    --worked "the walk mattered more than the restaurant" \
    --likes "tiled facades"
```

`--outcome` is one of `great`, `good`, `mixed`, `poor`, `cancelled`.
`--repeat` marks it worth doing again. `--never-again` marks it not — and then
**write the reason** in `partner.md`, because a do-not-repeat with no reason gets
misapplied later ("no rooftops" when the real problem was noise).

---

## What the answers are for

| Answer | Where it goes | What it changes next time |
|---|---|---|
| what worked | `partner.md` → What worked | the shape of the next plan |
| what to avoid | `partner.md` → Never repeat, with the reason | a hard filter on venues |
| pacing | `partner.md` → Pacing | stop count and slack |
| real cost | `history.jsonl` via `--spent` | the budget estimate |
| new preference | `partner.md` → Likes / Avoid | venue selection |

---

## The privacy test, before writing any line

Would this person be fine reading this file? If not, it does not go in. No health
details, no finances, no third-party secrets, no inference the user did not state.
`references/ethics.md` §5.

---

## Reading it back

```bash
python scripts/plan.py recall --city Lisbon
```

Shows past plans, outcomes, and — the useful part — **which venues have already
been used more than once.** Reusing one needs a reason. Repetition is what makes a
plan stop feeling thought-about, which is exactly what this file exists to prevent.

**Ageing.** Preferences change. Anything older than a year gets re-confirmed
rather than treated as fact: "you liked X last summer — still true?"
