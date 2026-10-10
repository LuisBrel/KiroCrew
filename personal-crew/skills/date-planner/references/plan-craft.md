# Plan craft — the arc and the arithmetic

This file owns **Mode D: Compose** — turning verified candidates into one
itinerary with real clock times, and doing the timing and money arithmetic that
`scripts/plan.py check` will grade. Load it after Mode C (verification) has
produced venues with hours, and before Mode E (`references/output-format.md`)
turns the result into text the user reads. Every number here matches the
constants in `scripts/plan.py`; where this file adds a number the script cannot
check, it says so.

---

## 1. The arc: Anchor, Opener, Bridge, Close, Fallback

Build the evening as five named parts. Fill them in this order — **Anchor
first, always** — because the anchor is the only part with a time you do not
control.

| Part | What it is for | Duration | Field it becomes in the plan JSON |
|---|---|---|---|
| **Anchor** | The one fixed point the evening is built around. Usually dinner, a show, a timed entry. | 75–110 min | a stop with `booked: true` (or a hard `last_entry`) |
| **Opener** | Low commitment, easy to be early for, easy to cut. A drink, a coffee, a viewpoint. | 20–40 min | the stop before the anchor |
| **Bridge** | The travel between two stops. Chosen, not left over. | 5–20 min | `travel_next` + `travel_mode` on the earlier stop |
| **Close** | Unhurried and optional. The part that can be extended or dropped without the plan reading as failed. | 30–60 min | the stop after the anchor, `booked: false` |
| **Fallback** | The same arc when it rains, the anchor falls through, or energy dies. | n/a | `rain_alternative` per stop, plus plan-level `fallback` |

**The anchor does not have to be booked. It has to be fixed.** A gallery with a
last entry, a screening at 20:40, or a kitchen that stops at 22:30 is an anchor.
Repair and low-key evenings often have no reservation at all — that is a
feature, because nothing is holding either person to a chair.

**The Bridge is part of the plan, not dead time.** A 12-minute walk with nothing
said about it is a gap the user has to improvise through. Write the route and
one concrete thing on it.

WRONG — the bridge as filler:
```
19:50  Head over to dinner (about 15 min).
```
RIGHT — the bridge as a stop-sized decision:
```
19:50  Walk 12 min east along Rua X — the tiled facades on the north side are
       the reason to go this way instead of down the main street.
```
Diagnosis: "head over" gives the user nothing to do or say for twelve minutes;
"about 15 min" is also an unverified travel estimate, which Gate 2 forbids.

---

## 2. The five structural rules

| Rule | Reason | Concrete failure when broken | Script |
|---|---|---|---|
| **Two to three stops. Never four.** | Four stops means every leg is on a deadline; one slow kitchen breaks all of them. | The 21:10 stop is reached at 21:55, the last stop is cut anyway, and the evening felt like a tour. | `STOP001` **ERROR** at 4+ stops (`MAX_STOPS = 3`) |
| **Slack is a feature.** | 15 minutes of nothing is where the conversation happens and where a delay is absorbed. | Dinner runs 15 min long, so arriving at the close is a jog, and the plan now feels like admin. | `TIME002` **WARN** under 15 min (25 before a booked stop) |
| **One anchor only.** | Two reservations is a schedule, and a schedule cannot bend. | The 22:30 second booking means leaving dinner mid-dessert to keep it. | `STOP002` **WARN** at 2+ `booked` stops |
| **Start easy, end optional.** | The first stop must tolerate someone being 20 min late; the last must tolerate being skipped. | The evening opens with the booking, so a late arrival costs the table and starts the night with an apology. | none — structural, you must self-enforce |
| **Name the exit.** | Every plan states how it ends and how it could end early. On a first date this is a safety feature, not a convenience. | 23:40, no one knows if this is over, and the last metro left at 01:00 with nobody having checked. | `TIME008` **WARN** when `return_trip` is empty |

---

## 3. The timing arithmetic, step by step

Do these six steps in order, with a calculator, in minutes. Do not estimate.

**Notation.** `A` = anchor arrival (fixed). `buf(x)` = 25 if stop `x` has
`booked: true`, otherwise 15. `t(x→y)` = verified travel minutes between them.

```
Step 1  A          := the anchor's fixed arrival time. Take it from the booking,
                      the seating, or (kitchen_close - 45). Never invent it.
Step 2  backwards  opener_end   = A - buf(anchor) - t(opener→anchor)
                   opener_start = opener_end - opener_duration
                   then round opener_start DOWN to the previous :00/:15/:30/:45
Step 3  forwards   anchor_end   = A + anchor_duration
                   close_arrive = anchor_end + t(anchor→close) + buf(close)
                   then round close_arrive UP to the next :00/:15/:30/:45
                   close_end    = close_arrive + close_duration
Step 4  cutoffs    A + 45            <= kitchen_closes      (each dining stop)
                   arrive + 15       <= last_entry          (each timed stop)
                   stop_end          <= closes              (every stop)
Step 5  window     close_end                <= hard_end
                   close_end - opener_start <= 300 minutes
Step 6  money      sum(cost) + 0.10 x sum(cost of food/drink stops) + transit
                                            <= budget
```

Rounding is deliberate: earlier for the opener, later for the close. Rounding
the other way is how a 15-minute buffer becomes 12.

### Default durations — copy these, do not invent

| Kind | Minutes | Kind | Minutes |
|---|---|---|---|
| `coffee` | 30 | `culture` (museum, gallery) | 75 |
| `drinks` | 35 | `show` | printed runtime + 15 |
| `dinner` | 90 | `activity` | 75 |
| `lunch` | 75 | `walk` | 20 |
| `dessert` | 45 | `outdoor` (viewpoint, park) | 30 |

Two adjustments, and no others: celebratory dinner 110, repair dinner 75.

### Travel sanity bounds

Travel time must be **verified** for the actual hour and mode
(`references/verification.md`). Use this table only to catch a returned number
that is wrong, not to produce one:

| Mode | Plausible range | Add |
|---|---|---|
| walk | 11–14 min per km | nothing |
| metro / tram | 3 min per stop + 10 min door-to-door overhead | +5 min waiting after 22:00 |
| taxi / rideshare | as returned | +5 min for pickup |
| any leg, party of 3+ | as returned | +5 min (general mode; see `references/general-mode.md`) |

If a number you were given sits outside these ranges, re-check it before using
it. A 40-minute walk described as 10 is a named failure mode in SKILL.md.

### Worked RIGHT: Lisbon, Friday 2026-08-14, low-key, EUR 100 for two

Venue names are the fixture placeholders from `scripts/plan.py`. A real plan
names real verified venues.

| Step | Calculation | Result |
|---|---|---|
| 1. Anchor | Restaurant B seating, booked | **A = 20:30** |
| | check kitchen: 20:30 + 45 = 21:15 vs kitchen_closes 22:30 | 75 min spare, passes |
| 2. Backwards | 20:30 − 25 (booked buffer) = 20:05 | |
| | 20:05 − 12 (walk from Bar A) = 19:53 | opener must end by 19:53 |
| | 19:53 − 35 (drinks default) = 19:18 → round down | **Bar A 19:15–19:50** |
| | actual slack: 20:30 − (19:50 + 12) = **28 min** | ≥ 25, passes |
| 3. Forwards | 20:30 + 90 = 22:00 | anchor ends 22:00 |
| | 22:00 + 8 (walk to Cafe C) + 15 = 22:23 → round up | **Cafe C 22:30–23:15** |
| | actual slack: 22:30 − (22:00 + 8) = **22 min** | ≥ 15, passes |
| 4. Cutoffs | Bar A ends 19:50 vs closes 00:00 | passes |
| | Restaurant B ends 22:00 vs closes 23:30 | passes |
| | Cafe C ends 23:15 vs closes 01:00 (next day) | passes |
| 5. Window | 23:15 vs hard_end 23:30 | 15 min spare, passes |
| | 23:15 − 19:15 = **240 min** vs 300 | passes |
| 6. Money | 12 + 58 + 9 = 79 stops | |
| | tips 79 × 0.10 = 7.90 (all three are food/drink) | |
| | transit 6.00 | |
| | **92.90** vs budget 100 | passes |

`plan.py check` on this plan printed `0 ERROR, 0 WARN` and exited 0 on 2026-07-28,
when its venues were verified. Run later, META003 and VERIFY002 warn that the
date and the verifications have aged; that is the checker working.

### The same evening done WRONG — three errors

| Time | Stop | | |
|---|---|---|---|
| 19:15 | Bar A, drinks, 35 min, EUR 12, walk 12 to next | | |
| **19:50** | **Restaurant B, dinner, booked, 90 min, EUR 58, walk 8 to next** | | **ERROR 1** |
| 21:45 | **Miradouro D, outdoor, 40 min, free, no rain alternative** | | **ERROR 2** |
| | **budget stated as EUR 70** | | **ERROR 3** |

```
ERROR TIME001    stop 2 (Restaurant B)  arrives 19:50 but Bar A ends 19:50 and
                                        travel is 12 min - short by 12 min
ERROR WEATHER001 stop 3 (Miradouro D)   outdoor with no rain alternative
ERROR MONEY001   plan                   estimated 83.00 (stops 70.00 + tips 7.00
                                        + transit 6.00) vs budget 70.00
```

**Error 1 — the bridge was absorbed into thin air.** The model wrote dinner at
the minute drinks ended. It did two things wrong at once: it forgot to add the
12-minute walk, and it forgot that a booked stop needs 25 minutes of buffer on
top. Correct arrival is 19:50 + 12 + 25 = 20:27, rounded up to **20:30**. This
is the single most common timing error; Step 2 exists to prevent it.

**Error 2 — an outdoor stop with no rain plan.** `Miradouro D` is `kind:
outdoor` and `rain_alternative` is empty, so the script blocks. Section 7 is the
fix, and note that the fix is a named nearby indoor venue, not the phrase "if
it rains, go inside".

**Error 3 — the budget was set to the sum of the menu prices.** EUR 12 + 58 = 70
is what the venues charge. What the evening costs is 70 + 7.00 tips + 6.00
transit = 83.00, which is 18.6% over, past the 10% tolerance, so an ERROR rather
than a WARN. Either state the budget as 100 or drop a stop; do not state 70 and
hope.

---

## 4. Buffers

| Situation | Minimum slack after travel | Script |
|---|---|---|
| Between any two stops | **15 min** | `TIME002` WARN below it |
| Immediately before a stop with `booked: true` | **25 min** | `TIME002` WARN below it |
| Arrival earlier than the previous stop can be left | negative slack | `TIME001` **ERROR** |

Slack is measured **after** travel: `slack = arrive − (previous_end +
travel_next)`. Exactly 15 passes. Zero is a WARN, not an ERROR — back-to-back
with no gap is legal arithmetic and a bad plan.

Why 25 before a booking and 15 otherwise: a held table is the only part of the
evening where being late costs something to a third party, and the 10 extra
minutes cover the one thing that reliably runs over, which is paying at the
previous stop.

**When the buffer will not fit, cut in this order.** Never reduce the buffer.

1. Shorten the opener toward its floor of 20 minutes.
2. Choose a different opener within 10 travel minutes of the anchor.
3. Drop the close. (It is the optional stop by construction.)
4. Drop the opener and meet at the anchor 10 minutes early.
5. Move the anchor to a later seating, and redo Steps 2–5 from scratch.

Never do any of these: shrink a buffer to 10 minutes "because it is a short
walk"; cut dinner below 75 minutes; write "we can be quick at the bar"; leave
`travel_next` at 0 for a leg that has travel. The last one is silent — the
script cannot detect a travel time you never entered.

---

## 5. Pacing by mood

Mood governs structure, not just venue choice. Nine moods; definitions and what
each fails at are in `references/moods.md`. `plan.py` accepts these nine plus
`general`.

| Mood | Stops | Slack between stops | Anchor | Structural rule specific to it |
|---|---|---|---|---|
| **low-key** | 2–3 | 15–25 | booked or not | Nothing with a queue or a dress code. |
| **romantic** | **2** | **25–35** | booked | Fewest stops, most slack. A third stop is the mistake here. |
| **adventurous** | 3 | 20 | unbooked, or a timed activity | Plan a stop that might not work, and write the branch if it does not. |
| **cultured** | 2–3 | 20 | timed entry — check `last_entry` and closing day | Anchor first and hard; everything else moves around it. |
| **playful** | 2–3 | 15 | unbooked | Nothing precious or expensive; the plan must survive being abandoned. |
| **celebratory** | 3 | 25 | booked, 110 min, confirmed by phone | Under-booking is the failure. Book, and record `book_lead`. |
| **restorative** | **2** | 30 | unbooked | Total span under 180 min and one travel leg only. |
| **long-distance** | 1–2 | n/a | a shared start time in **both** timezones | Write both local times; the anchor is the call, not a venue. |
| **repair** | **2** | 20 | unbooked, leavable, no alcohol focus | Both stops must be walk-out-able. No third parties, no spectacle. See `references/ethics.md`. |

### Three variations of the Lisbon evening

All three pass `plan.py check` with 0 ERROR, 0 WARN.

**Romantic** — two stops, wider slack, longer at the table:
```
19:30  Bar A          40 min  EUR 14   walk 12  ->  ends 20:10, available 20:22
20:50  Restaurant B  110 min  EUR 66   BOOKED       slack 28, kitchen 22:30 (100 spare)
       ends 22:40. Span 190 min. Total 14+66 = 80, tips 8.00, transit 6 = 94.00.
```
The third stop was removed, not shortened. Cafe C at 23:10 would have been
legal and would have converted the best part of the evening into a transition.

**Adventurous** — three stops, the anchor is an activity with a last entry:
```
18:45  Market stall M  50 min  EUR 24  metro 18  ->  ends 19:35, available 19:53
20:20  Activity A      75 min  EUR 40  BOOKED        slack 27, last entry 20:45
22:05  Bar C           60 min  EUR 18  closes 01:00  slack 20
       ends 23:05. Span 260 min. Total 82, tips (24+18) x 0.10 = 4.20, transit 6 = 92.20.
```
Tips apply to the market stall and the bar, not to the activity — `TIP_RATE`
touches `dinner`, `lunch`, `drinks`, `coffee`, `dessert` only. Adventurous also
carries a written branch: "if Activity A is full at the door, Bar C moves to
20:30 and the evening is two stops."

**Repair** — two stops, nothing booked, both leavable, an early end:
```
18:30  Cafe P   45 min  EUR 9   walk 8  ->  ends 19:15, available 19:23
19:40  Rest. Q  75 min  EUR 34  not booked   slack 17, kitchen 22:00
       ends 20:55. Hard end 22:00. Span 145 min. Total 43, tips 4.30, transit 6 = 53.30.
```
Nothing is booked on purpose: a reservation is a reason to stay in a
conversation that should be leavable. The plan says so in one line rather than
leaving the user to notice.

---

## 6. The boring decisions, settled in advance

Six lines. They go **into the plan text**, not into the model's head. A weak
model skips this section because it feels like admin; it is the part that
prevents the two arguments an evening can actually have, about money and about
getting home.

Copy this block and fill it:

```
Books        <who> books <venue> by <ISO date>; <one thing to ask for>.
Pays         <who> pays <which stop>; <who> takes <which stop>.
Home         <who> gets home how, and the cost. Last service: <mode> <HH:MM>.
If late      Over <N> min: <what gets dropped>, not delayed. <who> texts <who>.
Ends         <which stop> is the natural end. <what makes it obvious>.
Early out    <how either person leaves at any point without it reading as a
             failure>.
```

RIGHT:
```
Books        You book Restaurant B today (Thu) - small room, fills by Wednesday.
             Ask for the window table.
Pays         You pay dinner; let them get the dessert stop if they offer.
Home         Both walk, 15 min. After 00:30 the taxi rank at Rua Z is ~EUR 9.
             Last metro Baixa-Chiado 01:00 (checked 2026-07-28).
If late      Over 20 min: skip Bar A and go straight to Restaurant B at 20:30.
             The booking is the thing that cannot move.
Ends         Cafe C is the natural end - leaving after coffee needs no reason.
Early out    Either of you can end it after dinner; the close was never fixed.
```

WRONG:
```
Logistics    Book ahead, split the bill, and figure out transport on the night.
             Play it by ear!
```
Diagnosis: "book ahead" names no date and no person, "split the bill" is the
decision being avoided rather than made, "figure out transport on the night"
is the thing this section exists to prevent, and the exclamation mark is the
tone SKILL.md bans.

**"If late" defaults**, so the model does not have to invent one: over 20
minutes, the opener is dropped and both go to the anchor. Over 45 minutes on a
booked anchor, whoever is present calls the venue. Over 45 with no booking, the
plan collapses to the anchor only.

---

## 7. Weather

**Every stop with `kind: outdoor`, `kind: walk`, or `outdoor: true` needs a
non-empty `rain_alternative`.** `WEATHER001` is an **ERROR**, so the plan cannot
pass Gate 3 without one.

The script only checks that the field is non-empty. These three requirements it
cannot check, so you enforce them:

1. **Within 6 walking minutes** of the outdoor stop it replaces. A fallback
   across town is a different evening.
2. **Indoors, and open at the same hour on the same weekday.** A 21:00
   fallback that closes at 20:00 on Fridays is not a fallback.
3. **Verified, with its own source and retrieval date.** Gate 2 covers
   fallbacks; they are the stops most likely to be used and least likely to be
   checked. See `references/verification.md`.

Also: a fallback must not be a second booking. That converts one anchor into
two the moment it is used.

RIGHT — a `rain_alternative` string that is usable at 21:40 in the rain:
```
"rain_alternative": "Covered market opposite, 3 min walk, open to 23:00 Fri
 (checked 2026-07-28), no booking"
```
WRONG — passes `WEATHER001`, helps nobody:
```
"rain_alternative": "find somewhere indoors nearby"
```
Diagnosis: this satisfies the non-empty check and satisfies nothing else. It
names no venue, no distance, no hours, and no source — so at 21:40 in the rain
the user is doing the work the plan existed to do. Writing a placeholder to get
a script to exit 0 is worse than the ERROR, because the ERROR was honest.

One line in the presented plan, in this shape:
`If it rains   swap the miradouro for the covered market opposite, 3 min.`

---

## 8. Failure modes and what the plan should already contain

| What happens | What the plan must already contain | Written where |
|---|---|---|
| **The anchor falls through** (booking lost, venue shut) | One named alternative of the same kind within 10 travel minutes, verified, no booking needed. Same arrival time. | plan-level `fallback` |
| **One person is 30 minutes late** | The "If late" line from section 6: over 20 min the opener is dropped, not delayed. The anchor absorbs nothing. | plan text, `If late` |
| **The queue is an hour** | Either the stop is booked, or a named second choice within 5 minutes' walk. An unbooked popular anchor without one is a plan with a coin flip in it. | stop `note` |
| **The energy dies early** | The close is unbooked and unpaid, so dropping it costs nothing. Plus the "Early out" line. | `booked: false` on the last stop |
| **It rains** | A verified indoor `rain_alternative` within 6 min for every outdoor stop, per section 7. | `rain_alternative` |
| **The bill is double the estimate** | A budget that already carries 10% tips and transit, plus the named line of what is not included (a second bottle, a taxi both ways). | `budget`, `transit_cost`, plan text |
| **The evening runs 40 minutes long** | 15 minutes of spare against `hard_end` and a stated last service, so running long is a choice rather than a discovery. | `hard_end`, `return_trip` |

Every row is something to write *before* presenting the plan. None of them is a
thing to handle on the night.

---

## 9. Money

The estimate must include all four of these. Amounts, price bands, and
city-level figures are in `references/budget.md` — do not invent them here.

| Component | How it enters the check |
|---|---|
| The stops themselves | `cost` per stop. `0` for free; **blank is `MONEY003` WARN** |
| Tips | automatic: **10%** of every `dinner`, `lunch`, `drinks`, `coffee`, `dessert` stop, unless the plan sets `tips_expected: false` |
| Transit, both directions | plan-level `transit_cost` — including getting home |
| The second drink / the thing not on the plan | add it to the relevant stop's `cost`, not as a footnote |

`estimated = sum(cost) + 0.10 × sum(food & drink cost) + transit_cost`

| Result | Severity |
|---|---|
| estimated ≤ budget | clean |
| budget < estimated ≤ budget × 1.10 | `MONEY001` **WARN** |
| estimated > budget × 1.10 | `MONEY001` **ERROR** |
| no budget stated | `MONEY002` WARN — ask, or write the assumption at the top of the plan |

**A budget that ignores the tail is not a budget.** The tail is tips, transit
home, and the drink nobody planned; on the Lisbon evening it is 13.90 on 79.00,
or 18%. A user told "about EUR 79" and charged EUR 93 was given a wrong number,
not a rounded one. The `MONEY001` ERROR in section 3 is exactly this arithmetic
being skipped.

Two things to state in the presented plan even when the check passes: what the
estimate excludes, and which single stop is the one to cut if the night gets
expensive.

---

## 10. Running the check

```bash
python scripts/plan.py check state/plans/<slug>.json
python scripts/plan.py check <slug>            # a bare slug also works
python scripts/plan.py explain TIME002         # rationale for one rule
```

| Exit | Meaning | What to do |
|---|---|---|
| **0** | no findings, or only WARNs and you passed `--warn-ok` | proceed to Mode E |
| **1** | at least one ERROR, **or** at least one WARN without `--warn-ok` | fix, or justify — see below |
| **2** | no such plan file, bad slug, or unreadable JSON | fix the path, then re-run |

Gate 3 requires exit 0. That means **a WARN blocks too**, until you have
written the reason it is acceptable and re-run with `--warn-ok`.

- **An ERROR needs a fix in the plan**, not a sentence in the output. There is
  no wording that makes a negative buffer walkable.
- **A WARN needs a stated reason in the presented plan**, in the user's view,
  before `--warn-ok` is used. "22 min of slack instead of 25 because the walk is
  covered and the venue holds tables 15 min" is a reason. "Should be fine" is
  not, and neither is passing `--warn-ok` silently.

### Reading the timeline

`check` prints a timeline under the findings. The slack figure in parentheses is
the same number `TIME002` grades — arrival minus (previous end + travel):

```
  Timeline
    19:15-19:50  Bar A                                (+0 min slack)
        walk 12 min ->
    20:30-22:00  Restaurant B               BOOKED    (+28 min slack)
        walk 8 min ->
    22:30-23:15  Cafe C                               (+22 min slack)
```

Read it in this order: the slack column first (that is where TIME001/TIME002
live), then the last end time against `hard_end`, then the estimated total line
above the findings.

Past midnight the timeline and the findings agree: a stop arriving at 00:30
after a 23:15 end prints `00:30+1` and its real slack (fixed 2026-10-02; before
that the timeline showed a slack near −1365).

Do not hand-edit `state/plans/<slug>.json`. Use `plan.py add-stop --replace N`
so any prior approval is revoked, which is what Gate 4 requires. Approval covers
one exact plan; editing after approval resets `approved` to false and the script
says so.

`add-stop` files a stop arriving before 06:00 (`00:30`) after the evening ones,
the same convention `normalize_cutoff` uses, so an arc that runs past midnight is
sequenced and checked correctly (fixed 2026-10-02; before that it was filed
first and drew a false TIME005). A close still runs on the other person's
energy, not the checker's: keep it short.

---

## 11. Plan-craft checklist

Run this before Mode E. Every box is a number or a named string, not a judgment.

1. [ ] The anchor was placed first, and its time came from a booking, a seating,
       or `kitchen_closes − 45` — not from a guess.
2. [ ] Stop count is 2 or 3. Never 4.
3. [ ] Exactly one stop has `booked: true`, or none.
4. [ ] Every gap: `arrive − (previous_end + travel_next) ≥ 15`, and `≥ 25`
       before the booked stop.
5. [ ] Every leg has a verified `travel_next` and a `travel_mode`. No leg is
       silently 0.
6. [ ] Each dining stop is seated at least 45 min before `kitchen_closes`.
7. [ ] Each timed stop arrives at least 15 min before `last_entry`.
8. [ ] Every stop ends before its `closes`.
9. [ ] `close_end ≤ hard_end`, and `close_end − opener_start ≤ 300` minutes.
10. [ ] Every `outdoor`/`walk` stop has a `rain_alternative` that names a venue,
        a walk time ≤ 6 min, its hours, and a source.
11. [ ] Money: every stop has a `cost` (0 counts), `transit_cost` covers the
        return trip, and estimate + 10% tips ≤ budget.
12. [ ] The six boring decisions are written out: books, pays, home, if late,
        ends, early out.
13. [ ] `return_trip` names the last service with its time and check date.
14. [ ] `plan.py check` exits 0 — and if any WARN was accepted, the reason is
        written in the plan the user reads, not just in the shell.
