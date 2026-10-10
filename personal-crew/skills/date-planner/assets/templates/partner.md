# Partner notes — template

Copy to `state/partner.md`. This is a **preferences file, not a dossier.** Record
what helps planning and nothing else. Rules in `references/ethics.md` §5.

Read this file first, every time, before asking the user anything. Half the intake
is usually already answered here.

---

## The test before writing any line

Would this person be fine reading this file? If not, it does not go in.

**Record:** specific likes and dislikes, dietary and access constraints, what
worked and why, what fell flat and why, dates that matter, venues already used,
pacing preferences.

**Never record:** health details, finances, third-party secrets, anything told in
confidence, or any inference about them the user did not state themselves.

Never research them to fill this in. Only what the user tells you.

---

## The file

```markdown
# Partner notes

## Likes
- tiled facades and old shopfronts — will detour for them
- natural wine, dislikes heavy reds
- being outside, even in poor weather
- markets, especially early

## Avoid
- loud rooms; cannot hear across a table and stops talking
- tasting menus — too long, too much sitting
- anything requiring a dress code
- surprises that involve other people

## Constraints
dietary:        vegetarian, eats fish occasionally
accessibility:  none
alcohol:        fine, prefers one good glass to three
hard end time:  weeknights by 23:00

## Pacing
stops:          two, three if the third is optional
slack:          prefers unhurried; would rather arrive early than rush
conversation:   likes a walk between stops — that is where they talk

## What worked
- 2026-05-17  The small wine bar in <area>, then the walk along <street>.
              The walk was the part they mentioned afterwards, not the wine.
- 2026-03-02  Early market, coffee, home by noon. Low effort, went well.

## Never repeat
- 2026-02-14  The rooftop place. Too loud, could not talk, we left early.
              Not the venue's fault — wrong kind of room for us.

## Dates that matter
- 2026-09-12  anniversary
- 2026-11-04  their birthday
```

---

## Keeping it current

```bash
python scripts/plan.py partner set --likes "tiled facades" --avoid "loud rooms"
python scripts/plan.py partner set --worked "the walk mattered more than dinner"
python scripts/plan.py log --slug <slug> --outcome good --spent 88 \
    --note "the walk was the best bit" --repeat
```

Ask the debrief questions (`plan.py debrief --slug <slug>`) — but **not the same
night.**

**Ageing.** Preferences change. Anything older than a year is re-confirmed rather
than treated as fact: "you liked X last summer — still true?"

**Venue repeats.** `plan.py recall` flags venues already used more than once.
Reusing one needs a reason ("they asked to go back"), or the plan stops feeling
thought-through — which is the whole point of this file.
