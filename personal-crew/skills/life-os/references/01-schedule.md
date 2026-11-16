# Schedule and alert states

The machine copy is `config/plan.json`; `lifeos.py plan` prints it. This file
explains the intent and the variants that are easy to get wrong.

## Alert state — computed, never chosen

| State | Condition | What changes |
|---|---|---|
| **GREEN** | sleep ≥ 6.5 h **and** stress ≤ 5 | the full day |
| **YELLOW** | sleep 5.5–6.4 h **or** stress 6–7 | wake 06:00, 90-min AM block, 10 pages, 10 min German, 35-min 17:10 block, 20-min A-series only, 10 min violin |
| **RED** | sleep < 5.5 h **or** stress ≥ 8, or a fight with his girlfriend | wake 07:15, walk still mandatory with no audio, 5 pages, 5 min German, one worked example, 2 sets of push-ups, 5 min muted violin, 21:00 lights out |

RED wins over YELLOW when both fire. A RED day is **not** a zero day: the 08:15
walk always happens, and one worked example always gets solved.

## Weekday shape (GREEN)

| Block | What |
|---|---|
| 05:00–05:15 | Spinal decompression on the bench and mat: −10° traction 12 breaths, cat-cow + 90/90 openers, couch stretch 90 s/side, 30° prayer, glute bridges + dead bugs |
| 05:15–05:45 | Shower, full dress, potatoes in the oven, eggs boiling, tupperware packed |
| 05:45–08:15 | IU block 1: three 45-min sprints, 5-min breaks, phone in another room |
| 07:55–08:10 | Meal 1 |
| 08:15–08:55 | Walk 3.1 km (solo audio Mon/Fri; with girlfriend Tue–Thu) |
| 09:00–17:10 | Office. Two 20-min micro-study blocks in lulls |
| 13:30–14:15 | Lunch + **20 pages** of a non-academic book, phone in backpack |
| 15:30–15:50 | German: 10 min Anki + 10 min Nicos Weg / Easy German |
| 16:45–17:00 | Meal 3 (the pre-study metabolic bridge) |
| 17:10–18:00 | IU block 2: five Sweller worked examples |
| 18:35–19:20 | Lift (Mon Upper A, Tue Lower A, Thu Upper B) |
| 19:25–19:50 | Violin, unmuted |
| 20:00–21:15 | Meal 4, partner time, phone docked at 21:15 |

## Variants that must not be flattened

- **Mon:** leaves at 17:10, studies at home 17:45–18:30, lifts 18:35.
- **Tue/Wed/Thu:** studies at the office desk 17:10–18:00 while waiting, then
  commutes home with his girlfriend. No headphones on the return.
- **Wed:** therapy 20:00–21:00. Violin 18:40–19:05, dinner 19:10. If therapy moves
  to Tue/Thu 20:00, dinner moves to 19:25 and violin after 20:30 uses the mute.
- **Fri:** violin class 19:00–20:00. Either Lower B at 17:45 after leaving the
  office, or 45 min of IU recall on Friday and Lower B on Saturday 11:30 — never both
  and never neither.

## Weekend

- **Saturday:** 07:30 wake, mobility, breakfast, 08:30–11:30 three-hour IU block
  or mock exam, 11:30–12:15 Lower B if it did not happen Friday, 12:30–19:00 out
  with his girlfriend, 19:00–19:30 violin, date night, 22:30 bed.
- **Sunday:** 08:00 wake, slow breakfast, 09:30–11:30 consolidation + Anki,
  11:30–12:00 violin, 12:00–16:00 lazy with his girlfriend, 16:00–17:30 AI sandbox,
  17:30–18:15 batch prep and Monday bag, 21:30 bed.

## What "in the block" means

`lifeos.py status` returns the current block if one is running, else the next one.
Answer from that, not from the clock in your head — the engine already knows the
timezone (Europe/Madrid) and the day type.

## The two failure hours

- **16:30–19:00:** the glycemic drop. Meal 3 at 16:45 is the shield; if it was
  skipped, say so and keep dinner simple instead of ordering delivery.
- **21:15–23:00:** the phone. Dock it, then stop talking about the day.
