# Partner memory — Mode F

This file owns what gets remembered and how remembering improves the next plan. It
is loaded at the start of every plan (to read) and after the date (to write). This
is where the desk compounds: without it, every plan starts from zero.

`assets/templates/partner.md` and `assets/templates/debrief.md` hold the formats.
This file holds the judgment.

---

## 1. Why this exists

Generic ideas are free and available everywhere. The thing a planner can do that a
search engine cannot is apply what it already knows about one specific person.

**Without memory:**

> 19:00 wine bar, 20:30 dinner, 22:00 walk along the river.

**With one remembered detail:**

> 19:00 wine bar — they have the Vinho Verde you liked in May.
> 20:30 dinner. 22:00 walk down Rua das Flores, the tiled street.

Same plan, same budget. What changed for the person receiving it is that it was
evidently built for them rather than for anyone. That is the entire product of this
file, and it costs one line of recall.

---

## 2. What to record

Eight categories. Format: one line, dated where the date matters.

| Category | Format | Example |
|---|---|---|
| Specific likes | `- <thing>, <why it matters for planning>` | `- tiled facades — will detour for them` |
| Specific dislikes | `- <thing>, <the consequence>` | `- loud rooms — stops talking, wants to leave` |
| Dietary / access | `<field>: <value>` | `dietary: vegetarian, eats fish sometimes` |
| What worked | `- <ISO date>  <what, and why it landed>` | `- 2026-05-17  the walk mattered more than the wine` |
| What fell flat | `- <ISO date>  <what, and the real reason>` | `- 2026-02-14  rooftop — too loud, left early` |
| Dates that matter | `- <ISO date>  <what it is>` | `- 2026-09-12  anniversary` |
| Venues used | recorded automatically by `plan.py log` | |
| Pacing | `<field>: <value>` | `slack: prefers unhurried; early over rushed` |

**Record the reason, not just the verdict.** "No rooftops" gets misapplied — the
next rooftop might be quiet. "Too loud to talk" is a filter you can actually use,
and it correctly rules out a loud basement too.

---

## 3. What never to record

Hard list. No exceptions, no judgment call:

- **Health details** of any kind.
- **Finances** — income, debt, what they can or cannot afford.
- **Third-party secrets** — anything about their family, friends, or colleagues.
- **Anything told in confidence.**
- **Anything the person would be unhappy to read.**
- **Any inference the user did not state.** If the user says "she was quiet on
  Tuesday", that is not "she is unhappy in the relationship". Record the fact if it
  helps planning, and nothing beyond it.
- **Anything you found by looking them up.** You do not look them up
  (`references/ethics.md` §1).

**The test, before writing any line:** would this person be fine reading this file?
If the answer is no, or "it depends", it does not go in.

This is a preferences file. It is not a dossier, and the difference is not
cosmetic — a file that reads like surveillance is a betrayal of the person it is
about, even if every line in it is true.

---

## 4. The debrief

Five questions, from `plan.py debrief`. **Not the same night** — ask the next day,
or when the user raises it.

| Question | What the answer is really telling you |
|---|---|
| What worked, specifically? | Which part they mentioned afterwards. That is the signal, not which part cost most. |
| What would you not repeat? | A filter for next time — get the reason. |
| Was the pacing right? | Too rushed, too slack, one stop too many. |
| What did it actually cost? | Whether the budget model is wrong. |
| Anything new about what they like? | New lines for §2. |

Worked debrief:

> **User:** It went well. The walk was the bit she talked about after — she took
> photos of the tiles. Dinner was fine but the room was warm and we left before
> dessert. Came to about €95.

Three lines to record:

```bash
python scripts/plan.py log --slug lisbon-2026-08-14 --outcome good --spent 95 \
    --note "the tiled walk was what she mentioned; dinner room too warm" --repeat

python scripts/plan.py partner set \
    --likes "tiled streets, takes photos of them" \
    --avoid "warm rooms"
```

Note what was *not* recorded: nothing about her mood, nothing inferred about why
they left early beyond the stated reason.

---

## 5. Using memory in a plan

Four ways a remembered detail improves a plan:

1. **A named specific in a stop line.** "the Vinho Verde you liked in May" — the
   single highest-value use.
2. **A hard filter.** "loud rooms" eliminates candidate venues before verification,
   which saves work as well as improving the result.
3. **A structural choice.** "prefers unhurried" means two stops and more slack,
   not three stops.
4. **A callback.** Returning to something from a past plan on purpose, and saying
   so: "same viewpoint as March, before it got busy."

And the one way memory ruins a plan: **repeating a venue by accident.**

```bash
python scripts/plan.py recall --city Lisbon
```

This lists past plans and, at the end, **venues already used more than once**.
Reusing one is fine with a reason ("they asked to go back", "it is the anniversary
place"). Reusing one without noticing is exactly what makes a plan stop feeling
thought-about — which is the failure this whole file exists to prevent.

---

## 6. The recall step, every plan

Before asking the user anything, read `state/partner.md` and
`state/history.jsonl`, in that order, and extract five things:

1. **Constraints** — dietary, access, alcohol, hard end time. These are hard.
2. **The do-not-repeat list**, with reasons.
3. **Venues already used**, so you do not re-suggest one.
4. **Pacing preference** — stop count and slack.
5. **One specific** you can name in a stop line.

Half the intake in `references/intake.md` is usually already answered here. Asking
a question whose answer you have recorded is worse than not having recorded it.

---

## 7. Do-not-repeat handling

Record it with the reason, always:

```bash
python scripts/plan.py log --slug rooftop-feb --outcome poor \
    --note "too loud to hold a conversation; left after one drink" --never-again
```

Then write the reason into `partner.md` under **Never repeat**. A bare
do-not-repeat entry with no reason will be misapplied later — you will rule out a
quiet rooftop and keep suggesting loud basements.

Honour it as a filter at candidate-selection time, not at verification time. A
venue that fails the filter is never presented, not presented-then-withdrawn.

---

## 8. Ageing

Preferences change, and a year-old note stated as fact is a small insult.

- **Under six months:** treat as current.
- **Six to twelve months:** use it, but do not build the plan's centrepiece on it.
- **Over a year:** re-confirm rather than assume. "You liked X last summer — still
  true?" One question, and it also signals that you were paying attention.

Constraints are the exception: a dietary requirement or an access need does not age
out. Re-confirm preferences, not needs.

---

## 9. Privacy in practice

- `state/` is gitignored in this skill. It contains another person's preferences,
  constraints, and the addresses of places they have been.
- **Nothing here goes to an external service.** Not a web search, not an API, not a
  third-party tool. This includes "just the name" — a name plus a city plus a venue
  is identifying.
- **Never research the other person** to fill this file. Only what the user tells
  you (`references/ethics.md` §1).
- If the user asks you to delete something, delete it — do not archive it, do not
  ask why, and confirm what was removed.

---

## 10. A worked partner.md after a year

```markdown
# Partner notes

## Likes
- tiled facades and old shopfronts — will detour for them, takes photos
- Vinho Verde and lighter reds; dislikes heavy tannic wine
- markets, early, before the crowds
- being outside even in poor weather
- one good course over a tasting menu

## Avoid
- loud rooms — stops talking, wants to leave
- warm rooms — left before dessert on 2026-08-14
- tasting menus: too long seated
- anything with a dress code
- surprises that involve other people

## Constraints
dietary:        vegetarian, eats fish occasionally
accessibility:  none
alcohol:        fine, prefers one good glass to three
hard end time:  weeknights by 23:00

## Pacing
stops:          two, three only if the third is optional
slack:          unhurried; would rather arrive early than rush
conversation:   likes a walk between stops — that is where they talk

## What worked
- 2026-08-14  The tiled walk on Rua das Flores. Mentioned it, not dinner.
- 2026-05-17  Small wine bar then a walk. The walk was the part that landed.
- 2026-03-02  Early market, coffee, home by noon. Low effort, went well.

## Never repeat
- 2026-02-14  The rooftop. Too loud to hold a conversation, left after one
              drink. Not the venue's fault — wrong kind of room for us.

## Dates that matter
- 2026-09-12  anniversary
- 2026-11-04  their birthday
```

Read that file and the next plan writes itself: two stops, quiet room, a walk in
the middle, one vegetarian main confirmed, a glass of something light, home by 23:00
— and not the rooftop.
