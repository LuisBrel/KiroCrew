# Occasions — what each one actually demands

This file owns **occasion logic**: given what the evening is *for*, it fixes the
mood, the number of stops, the budget shape, the booking lead, and the one detail
that must not be missed. Load it with `references/moods.md` in Mode B (Ideate),
after intake and before verification. Mood *mechanics* — what each mood optimises,
what it fails at, its pacing numbers — live in `references/moods.md` and
`references/plan-craft.md` section 5; this file only names which mood to pick and
why the occasion demands it.

---

## 1. How to use this file

Three steps, in order. Do not skip step 1 by guessing from the user's tone.

1. **Name the occasion** from the sixteen slugs in the table below. If the user
   did not say, ask in one line: *"Is this marking something, or is it a free
   evening?"* If they say it is nothing, the answer is `no-occasion` — go to
   section 4, which is a real plan, not a lesser one.
2. **Read the row.** It gives mood, stop count, scale, budget shape, booking
   lead. Then read the matching block in section 2 for the mistakes and outline.
3. **Record it**, so the debrief and `recall` can use it later:
   ```bash
   python scripts/plan.py new --slug <slug> --city <city> --date <ISO> \
       --mood <mood> --occasion <occasion-slug> --party 2 --budget <n>
   ```
   `--occasion` is free text — the script does not validate it. Use the slug
   exactly as spelled here so `plan.py recall` groups things that belong together.

### The definition of B, used in every budget row

**B = the user's ordinary evening budget for this party size.** Take it from the
stated budget if they gave one, otherwise the median `spent` in
`state/history.jsonl` (`plan.py recall`), otherwise ask.

**Never multiply a budget the user stated.** If they said €100, the budget is
€100 and `MONEY001` grades against 100, not against 3 × 100. The multipliers
below are for *proposing* a number when the user has not given one, and for
telling them plainly that a milestone at their usual spend will read as an
ordinary Tuesday. Absolute figures, price bands and city costs: `references/budget.md`.

### The routing table

| Occasion slug | Mood | Stops | Scale (§5) | Budget | Booking lead | Never forget |
|---|---|---|---|---|---|---|
| `first-date` | low-key | 2 | 1 | 0.4–0.6 B | none | the exit |
| `second-date` | playful | 2–3 | 2 | 0.7–1.0 B | 0–2 days | one thing they said last time |
| `first-proper-evening` | romantic | 2 | 3 | 1.0–1.5 B | 3–7 days | slack, not a third stop |
| `milestone-anniversary` | celebratory | 3 | 5 | 2.0–3.0 B | 3+ weeks, reconfirm by phone | the date is confirmed, not assumed |
| `low-key-anniversary` | restorative | 2 | 2 | 0.7–1.0 B | none | that it is still marked out loud |
| `birthday` | celebratory | 3 | 4 | 1.5–2.0 B | 1–2 weeks | ask whether they want other people there |
| `their-achievement` | celebratory | 2 | 3 | 1.0–1.5 B | 3–7 days | name the achievement out loud |
| `apology` | repair | 2 | 1 | 0.3–0.6 B | none | the apology is spoken by the user, not by the plan |
| `reconnection` | low-key | 2 | 2 | 0.7–1.0 B | none | an activity, so neither has to lead the talking |
| `ld-first-night` | low-key | 2 | 1 | 0.5–0.8 B | none | they have travelled; stay near where they sleep |
| `ld-last-night` | romantic | 2 | 3 | 1.0–1.5 B | 3–7 days | the alarm time, written into the plan |
| `goodbye-before-separation` | restorative | 2 | 2 | 0.7–1.0 B | none | it does not end at a gate |
| `meeting-family` | low-key (general mode) | 2 | 2 | 1.0 B, party of 4+ | 1 week | a stated end time, told to everyone |
| `proposal-adjacent` | romantic | 2 | 5 | 2.0–3.0 B | 3+ weeks | the consent check, §6 |
| `bad-news` | repair | 1–2 | 1 | 0.0–0.3 B | none | no bill arriving mid-sentence |
| `no-occasion` | low-key | 2 | 1 | 0.3–0.6 B | none | that it gets planned at all |

### Outline notation, used in every block in section 2

```
HH:MM  <slot>  <kind> <minutes> min   <fact that matters>      ends HH:MM
       <mode> N min -> free HH:MM     slack N min
```

`slack` is arrival minus (previous end + travel). It must be **≥ 15 min**, and
**≥ 25 min** before a stop with `booked: true` — `TIME002` warns below that.
`minutes` values are the defaults in `references/plan-craft.md` section 3; the
only two adjustments are celebratory dinner 110 and repair dinner 75. Outlines
here are **skeletons, not plans**: no real venue, no verified hours. Mode C
(`references/verification.md`) fills those in and Mode E
(`references/output-format.md`) writes what the user reads.

---

## 2. The sixteen occasions

### 2.1 `first-date` — low-key

**Demands** One hour of committed time and an easy exit. Two strangers need a
plan that is cheap to abandon, not an evening that has to succeed.
**Mood** low-key. Playful is acceptable if the user says they are nervous.
Never `romantic` and never `celebratory` — both assert an outcome nobody agreed to.
**Budget** 0.4–0.6 B. Low enough that either person can pay the whole thing
without it meaning something, and splittable without a conversation.
**Never forget** The exit. State the end time in the plan, and make the second
stop optional so leaving after the first is a plan working, not a plan failing.
Standard practice for both people, built in rather than warned about: a public
place, each arriving and leaving under their own steam, no home addresses,
someone knowing where they are.

**Three mistakes**
1. **Dinner as the anchor.** Ninety minutes at a table facing someone you have
   not met is the format with the fewest exits. Make drinks or coffee the anchor
   and let food be the optional extension.
2. **Spending up to signal effort.** A tasting menu on a first date transfers an
   obligation. 0.4 B is not stinginess, it is the correct register.
3. **A plan that needs the other person to have opinions.** "We could do X or Y,
   whatever you fancy" is work handed to someone who has no information.

```
19:00  Anchor  drinks 35 min      unbooked, quiet, easy to find     ends 19:35
       walk 8 min -> free 19:43   route with something to look at
20:00  Close   dessert 45 min     optional, unbooked, slack 17      ends 20:45
       Ends 20:45 by design. Both leave from the street, own way home.
```

WRONG: `20:00 Dinner at <place> — BOOKED, tasting menu, 2h30.`
Diagnosis: three failures at once — booking as the opener, no exit for 150
minutes, and a bill that cannot be split casually.

### 2.2 `second-date` — playful

**Demands** Evidence you listened. The second date's whole job is to reference
one specific thing from the first, and to be a different *shape* — if the first
was sitting and talking, this one moves.
**Mood** playful by default; `cultured` if what they mentioned was a show or an
exhibition. Read `state/partner.md` before choosing: anything logged after the
first date is the brief.
**Budget** 0.7–1.0 B. Slightly more than the first, still splittable.
**Never forget** The one thing they said. Put it in the plan text so the user can
say it out loud: "you mentioned you had never been up there."

**Three mistakes**
1. **A better version of date one.** Same shape, nicer venue. It reads as having
   no ideas rather than as consistency.
2. **Escalating to romantic.** Two stops with 30 minutes of slack and candles is
   scale 3 applied to a scale 2 evening. See §5.
3. **Three stops with no optional one.** A third stop is fine here, but it must
   be droppable; `plan.py check` will not catch a schedule pretending to be a plan.

```
18:45  Opener  activity 75 min    the thing they mentioned, unbooked  ends 20:00
       metro 14 min -> free 20:14
20:30  Anchor  dinner 90 min      unbooked, kitchen 22:30, slack 16   ends 22:00
       walk 6 min -> free 22:06
22:25  Close   drinks 35 min      optional, slack 19                  ends 23:00
```

### 2.3 `first-proper-evening` — romantic

The first evening in a new relationship that is deliberately *an evening* rather
than a meeting.

**Demands** Slack. This is the first time the plan is allowed to assume the other
person wants to be there for three hours, so the mistake is filling all three.
**Mood** romantic. Romantic means **two stops and 25–35 minutes of slack**
(`references/plan-craft.md` §5), not a set of adjectives.
**Budget** 1.0–1.5 B, spent on one thing. One booked anchor, everything else free.
**Never forget** The third stop is the walk home. Do not schedule it.

**Three mistakes**
1. **Three stops.** The most common failure on this occasion. The third stop
   converts the best part of the evening into a transition.
2. **Booking two things** because both looked good. `STOP002` warns; the real cost
   is leaving dinner mid-dessert to keep a 22:30 table.
3. **Generic romance.** Rooftop, candles, "a cozy little spot". If the plan would
   work in any city, it is not this occasion's plan — it is a category.

```
19:15  Opener  drinks 35 min      quiet room, no queue, unbooked      ends 19:50
       walk 12 min -> free 20:02  the route is part of the plan
20:35  Anchor  dinner 90 min      BOOKED, slack 33, kitchen 22:45     ends 22:05
       No third stop. Ends when the table does.
```

### 2.4 `milestone-anniversary` — celebratory

A round number, or one the couple treats as round. Confirm which — see §3.

**Demands** Visible advance effort. On a milestone, the *evidence of planning* is
half the gift: a booking made three weeks ago says something a good same-day
restaurant cannot.
**Mood** celebratory — 3 stops, 25 min slack, dinner 110 min, booked and
reconfirmed by phone (`references/plan-craft.md` §5).
**Budget** 2.0–3.0 B, and say so to the user before planning: a milestone at
their usual spend reads as an ordinary Friday. If they hold the budget at 1.0 B,
spend the difference in *specificity* instead — the first place they went, a
table they remember — and say that is what you are doing.
**Never forget** The date itself. Confirm it with the user rather than computing
it from `partner.md` and asserting an ordinal. §3 is the arithmetic.

**Three mistakes**
1. **Booking the night before.** Under-marking, the failure direction in §5. A
   milestone booked at 17:00 the same day is the single most common miss.
2. **A new expensive place with no connection to them.** Expense is not marking.
   One stop must refer to their shared history.
3. **Reading the ordinal off `partner.md` and stating it as fact.** "Happy tenth"
   when it is the ninth is worse than not saying a number.

```
18:30  Opener  outdoor 30 min     somewhere from your history         ends 19:00
       walk 12 min -> free 19:12  (rain alternative required, WEATHER001)
19:40  Anchor  dinner 110 min     BOOKED 3 wks out, slack 28, kitchen 23:00  ends 21:30
       walk 8 min -> free 21:38
21:55  Close   dessert 45 min     unbooked, open to 01:00, slack 17   ends 22:40
```

RIGHT, in the presented plan: `Booked 2026-08-19 for 19:40, under your name,
reconfirmed by phone 2026-09-10. Asked for the corner table.`
WRONG: `Book somewhere nice for the anniversary.`
Diagnosis: names no venue, no date, no person, and no time — it is the decision
being deferred, and on a scale 5 occasion the deferral is the whole failure.

### 2.5 `low-key-anniversary` — restorative

A non-round year, or a couple who dislike production.

**Demands** That it is still marked. Low-key is a register, not permission to
skip it. One sentence and a two-stop evening beats an unmarked Tuesday.
**Mood** restorative: 2 stops, 30 min slack, nothing booked, **total span under
180 minutes and one travel leg only** (`references/plan-craft.md` §5).
**Budget** 0.7–1.0 B. Money is not the axis here.
**Never forget** Marking it out loud. The plan text should contain the line the
user can say, because a low-key evening that nobody names is indistinguishable
from a Tuesday.

**Three mistakes**
1. **Treating "low-key" as "no plan".** Then the day passes and the other person
   noticed the difference between low-key and forgotten.
2. **Secretly upgrading it.** A surprise booking on an occasion they asked to keep
   small is your preference, not theirs.
3. **Repeating last year exactly.** `plan.py recall` flags venues used more than
   once. Deliberate repetition is fine and good — say it is deliberate.

```
18:15  Opener  walk 20 min        your usual route, one detour       ends 18:35
       walk 6 min -> free 18:41   (rain alternative required)
19:10  Anchor  dinner 90 min      unbooked, kitchen 22:00, slack 29  ends 20:40
       Span 145 min. Home early on purpose.
```

### 2.6 `birthday` — celebratory

**Demands** Their preferences, not the user's. A birthday is the one occasion
where the planner's taste is irrelevant.
**Mood** celebratory. Playful if `partner.md` says they dislike being marked.
**Budget** 1.5–2.0 B. Note that a gift sits outside the evening's budget — do not
absorb it into `budget` and then fail `MONEY001`. Gift logic: `references/gifts.md`.
**Never forget** **Ask whether they want other people there.** Get this wrong in
either direction and the evening is wrong: a surprise group for someone who
wanted a quiet dinner, or a quiet dinner for someone who wanted their friends.
One question, asked of the user, in advance.

**Three mistakes**
1. **A surprise party for someone who has never asked for one.** Gate 5 and §6.
   A room of people is the least reversible plan there is.
2. **Being sung to.** Some people want it; some are still annoyed about 2019. If
   `partner.md` does not say, either ask or tell the venue not to.
3. **Forgetting a guest's constraint** when others are present. Record each one
   with `--constraint` and put the word in a stop's note — `META004` matches the
   constraint text against the stop JSON, so an unmentioned constraint warns.

```
17:45  Opener  activity 75 min    the thing they would pick alone      ends 19:00
       metro 12 min -> free 19:12
19:40  Anchor  dinner 110 min     BOOKED, slack 28, kitchen 22:45      ends 21:30
       walk 8 min -> free 21:38
21:55  Close   drinks 35 min      optional, slack 17                   ends 22:30
```

### 2.7 `their-achievement` — celebratory

They passed something, shipped something, got the job, finished the thesis.

**Demands** That they talk and the plan does not. The register is attention, not
spectacle. Also: they may be exhausted rather than celebratory — the plan must
work at both energy levels.
**Mood** celebratory, two stops. If it is a friend or a colleague rather than a
partner, this runs in general mode: `references/general-mode.md`.
**Budget** 1.0–1.5 B, and **the user pays.** Write it into the plan's "Pays" line
(`references/plan-craft.md` §6) — a bill split on someone's achievement dinner
undoes the gesture.
**Never forget** Naming the achievement out loud, specifically. Put the sentence
in the plan: *"you got the thing you have been working on since February."*

**Three mistakes**
1. **Making it about the planner.** "I always knew you'd do it" relocates the
   evening. The plan's job is to make room, not to comment.
2. **Opening with the booking.** They are coming from the thing that exhausted
   them. Open with a stop that tolerates a 20-minute delay.
3. **Three stops.** They have been performing all day. Two, with the second one
   long.

```
18:40  Opener  drinks 35 min      arrive-late-proof, unbooked         ends 19:15
       walk 10 min -> free 19:25
19:50  Anchor  dinner 110 min     BOOKED, slack 25, kitchen 23:00     ends 21:40
       If they are wrung out, the dinner alone is the plan and the opener drops.
```

### 2.8 `apology` — repair

**Demands** A container for a conversation the user is going to have. The plan
carries none of the apology.
**Mood** repair: 2 stops, 20 min slack, **nothing booked, both stops
walk-out-able, no alcohol focus, no third parties** (`references/plan-craft.md`
§5). Repair dinner is 75 minutes, not 90.
**Budget** 0.3–0.6 B. Spending on an apology reads as buying one.
**Never forget** The apology is spoken by the user. If the request is framed as
using the evening to avoid saying it, say once that a plan cannot do that and
offer the honest version — Gate 5, `references/ethics.md`.

**Three mistakes**
1. **Booking a nice restaurant.** A reservation is a reason to stay in a
   conversation that must be leavable, and the expense adds a second thing to
   feel bad about.
2. **Flowers, a gift, a grand gesture.** It shifts the register to transaction.
   `references/gifts.md` says the same thing.
3. **Planning it as persuasion.** If the user's ask is "how do I make them not
   angry", the answer is not a venue. Say so once, plainly, then plan the honest
   version.

```
17:30  Opener  walk 20 min        a route with a natural turn-back    ends 17:50
       walk 5 min -> free 17:55   (rain alternative required)
18:15  Anchor  dinner 75 min      unbooked, quiet, kitchen 21:30, slack 20  ends 19:30
       (kitchen margin 195 min; TIME004 wants >= 45)
       Hard end 20:00. Either person can leave at any point, nothing forfeited.
```

WRONG: `20:30 Dinner, BOOKED — the tasting menu, wine pairing. Flowers at the table.`
Diagnosis: a booked two-hour tasting menu is a room neither person can leave, the
wine is alcohol-forward on a repair evening, and the flowers arrive before the
sentence that matters. Every element is the opposite of repair.

### 2.9 `reconnection` — low-key

After a rough patch that is over, or nearly. Nothing to be forgiven; the goal is
ordinary.

**Demands** Something to do, so neither person has to carry the conversation.
The difference from `apology`: repair mode is for the hard conversation,
reconnection is for **not** having one.
**Mood** low-key. Not repair — repair's constraints (nothing booked, everything
leavable) signal that a difficult conversation is expected, which is the wrong
message here.
**Budget** 0.7–1.0 B. Normal spend is itself the signal.
**Never forget** A side-by-side activity in the first slot. Facing each other
across a table is where the rough patch lives.

**Three mistakes**
1. **A big romantic evening as a reset.** Scale 3 on a scale 2 occasion; it adds
   pressure for the evening to fix something.
2. **Reviving the conversation.** If the plan text mentions the rough patch, the
   evening is about the rough patch.
3. **Re-using the venue where it went wrong.** Check `history.jsonl` and
   `partner.md` "Never repeat" before choosing.

```
18:00  Opener  activity 75 min    side by side, unbooked, cheap       ends 19:15
       walk 9 min -> free 19:24
19:45  Anchor  dinner 90 min      unbooked, kitchen 22:30, slack 21   ends 21:15
```

### 2.10 `ld-first-night` — low-key

The first night of a long-distance visit.

**Demands** Recovery. They have been in transit. Everything else is a mistake
dressed as enthusiasm.
**Mood** low-key. Note this is **not** the `long-distance` mood — that mood is
for time spent apart (`references/moods.md`). A visit is in-person planning.
**Budget** 0.5–0.8 B. Save it for the middle of the visit.
**Never forget** Distance from where they are sleeping. Every stop within 15
walking minutes, and a hard end that respects the timezone they arrived from.

**Three mistakes**
1. **The best restaurant in the city on night one.** Booked, far, 22:30 table,
   and they fall asleep at it. Put it on night two or three.
2. **Ignoring the arrival time and the timezone.** A 6-hour shift means 21:00
   local is 03:00 to them. Set `--hard-end` accordingly and say why.
3. **Three stops out of excitement.** Two, and the second one optional.

```
19:00  Anchor  dinner 90 min      unbooked, kitchen 22:00, 8 min from the flat  ends 20:30
       walk 8 min -> free 20:38
20:55  Close   drinks 35 min      optional, slack 17                  ends 21:30
       Hard end 22:00. Sleep beats the third stop; the visit has other nights.
```

### 2.11 `ld-last-night` — romantic

**Demands** An early finish that nobody has to argue for. The last night is the
one most often over-planned and most often ruined by the alarm.
**Mood** romantic (two stops, wide slack) or restorative if they are already flat.
**Budget** 1.0–1.5 B. This is the night to spend, not the first.
**Never forget** **The alarm time, written into the plan.** Work backwards: plan
ends at least 2 hours before packing has to start, and packing starts before the
alarm, not after it.

**Three mistakes**
1. **A 21:00 booking before a 06:00 flight.** The arithmetic was never done. Set
   `--hard-end` from the alarm and let `TIME005` enforce it.
2. **Treating it as a goodbye.** The goodbye is `goodbye-before-separation`
   (§2.12) and it is a different evening. Do not merge them.
3. **Leaving packing out of the plan.** It is a stop-sized block of time. Name it
   in the plan text even though it is not a stop.

```
18:15  Opener  drinks 35 min      unbooked, near the flat             ends 18:50
       walk 10 min -> free 19:00
19:25  Anchor  dinner 90 min      BOOKED, slack 25, kitchen 22:00     ends 20:55
       Hard end 21:30 because the alarm is 04:15 and packing starts 22:00.
```

### 2.12 `goodbye-before-separation` — restorative

The last evening before a long absence — a posting, a move, a deployment, a term
abroad.

**Demands** Somewhere they can both be sad without an audience. Not a spectacular
final night; a spectacular final night is a performance with a deadline.
**Mood** restorative. Span under 180 minutes, one travel leg.
**Budget** 0.7–1.0 B.
**Never forget** It must not end at a gate. The plan ends at home, or somewhere
either person can stay in for as long as they need. The travel to the airport or
station is a separate thing on a separate line — never the final stop.

**Three mistakes**
1. **Ending at the station.** A plan whose last entry is "20:40 platform 4" hands
   the most difficult ten minutes of the evening to a public concourse.
2. **A booked showpiece dinner.** A table with a 21:30 turnaround while one of
   them is crying is the reason repair-style unbooked stops exist.
3. **Filling every hour so nobody has to sit with it.** The slack is the plan.

```
16:30  Opener  drinks 35 min      the usual place, on purpose         ends 17:05
       walk 8 min -> free 17:13
17:40  Anchor  dinner 90 min      unbooked, kitchen 21:00, slack 27   ends 19:10
       Home by 19:40. The airport run tomorrow is its own thing, not this plan.
```

### 2.13 `meeting-family` — low-key, run in general mode

Meeting the other person's family, or introducing them to the user's.

**Demands** A stated duration and a group that can move. Also the group
mechanics of `references/general-mode.md`: someone arrives late, someone does not
drink, someone must leave at a fixed time, the pram does not fit.
**Mood** low-key, general-mode register. Drop the romantic framing entirely.
**Budget** 1.0 B **for a party of 4 or more** — set `--party` correctly or every
per-person number in the check is wrong.
**Never forget** A stated end time, told to everyone in advance, and the dietary
facts of every person present. The end time is what lets the newcomer relax.

**Three mistakes**
1. **An open-ended dinner.** Nobody knows if this is two hours or five, so the
   newcomer cannot pace themselves.
2. **Choosing lunch or dinner without a second location.** A single seated block
   with no walk means any awkwardness has nowhere to go. The second stop exists
   to break the formation.
3. **Not asking the constraints of four people** because only the partner's are in
   `partner.md`. Ask the user for the rest; do not research anyone.

```
12:30  Anchor  lunch 75 min       BOOKED, party of 4, table not a booth  ends 13:45
       walk 10 min -> free 13:55  dietary noted with the booking
14:15  Close   walk 30 min        optional, slack 20, splits the group   ends 14:45
       (rain alternative required, WEATHER001)
```

This outline deliberately breaks "start easy, end optional" by opening with the
booking, because a family lunch has a fixed civil start. State the mitigation in
the plan: *the venue holds the table 15 minutes; if anyone is more than 20 minutes
late the party sits and orders.* A deliberate exception with a written mitigation
is fine. An unnoticed one is `TIME001` waiting to happen.

### 2.14 `proposal-adjacent` — romantic

Read §6 before planning anything here.

**Demands** Consent, verified in advance by the user, and an evening that is good
even if nothing is asked. Two stops, no audience, no third parties briefed.
**Mood** romantic. Not celebratory — celebratory implies a crowd and a
performance.
**Budget** 2.0–3.0 B, but the money is not what makes it land.
**Never forget** The consent check in §6, and an easy out: at every point in the
evening either person can leave with nothing forfeited and nobody watching.

**Three mistakes**
1. **An audience.** Strangers briefed, a restaurant in on it, a flash mob. It
   converts a yes/no into a public performance. This desk does not plan it.
2. **Removing an exit** — a boat, a remote viewpoint, a car ride they cannot end,
   a phone taken away "for the surprise". Gate 5, no override.
3. **An evening that only works if the answer is yes.** If the plan collapses on
   "not yet", it was pressure, not a plan.

```
19:00  Opener  drinks 35 min      a place they already like, nobody briefed  ends 19:35
       walk 12 min -> free 19:47
20:20  Anchor  dinner 110 min     BOOKED under your name, corner table   ends 22:10
       slack 33, kitchen 23:00. Either person can leave at 20:00 with nothing lost.
```

### 2.15 `bad-news` — repair

The user has to tell the other person something difficult: a diagnosis, a
redundancy, a move, an ending.

**Demands** Privacy, no service interruptions, and no fixed end. This is the one
occasion where the correct answer is often **not a venue at all** — at home, or a
walk.
**Mood** repair. One or two stops. Nothing booked, no alcohol.
**Budget** 0.0–0.3 B. Zero is a valid plan here. Record `--cost 0`, not blank —
`MONEY003` warns on blank.
**Never forget** No bill arriving mid-sentence. A server appearing at the wrong
moment is the specific mechanism that ruins this conversation, which is why a
restaurant is usually wrong.

**Three mistakes**
1. **A restaurant.** Ordering, courses, a bill, and neighbouring tables, all
   during the hardest ten minutes.
2. **Building up to it with a nice evening first.** The other person will
   retroactively understand the whole evening as a setup. Say it early.
3. **A plan that requires them to travel home afterwards on public transport
   while composed.** Name how they get home, alone if they want to.

```
15:00  Anchor  walk 40 min        quiet route, a bench at the 20 min mark   ends 15:40
       walk 5 min -> free 15:45   (rain: a covered gallery 6 min away)
16:05  Close   coffee 30 min      optional, slack 20, unbooked, no alcohol  ends 16:35
       No fixed end. Turn back at any point. They get home without a bus.
```

The 40-minute walk is a **deliberate deviation** from the 20-minute `walk` default
in `references/plan-craft.md` §3 — this conversation needs a route long enough to
have a turn-back point in the middle of it. State the deviation in the plan text.
A deviation with a written reason is fine; an unstated one reads as arithmetic
nobody did.

### 2.16 `no-occasion` — low-key

Section 4 is this occasion in full, because it is the most common request and the
most often done badly. Short version: 2 stops, 90–150 minutes, ≤ 0.6 B, nothing
booked, exactly one thing that is new.

```
18:40  Opener  outdoor 30 min     one new small thing, cheap or free  ends 19:10
       walk 9 min -> free 19:19   (rain alternative required)
19:35  Anchor  dinner 90 min      unbooked, kitchen 22:00, slack 16   ends 21:05
       Home by 21:30 on a weeknight. That is the point, not a compromise.
```

---

## 3. Anniversary arithmetic

Dates live in `state/partner.md` under `## Dates that matter`, one line each:

```
## Dates that matter
- 2026-09-12  anniversary
- 2026-11-04  their birthday
```

`plan.py partner set` has flags for `--likes`, `--avoid`, `--never` and
`--worked` only — **there is no flag for dates.** Add or correct these lines by
editing `state/partner.md` directly. Format is ISO-8601 (`YYYY-MM-DD`).

### The four-step arithmetic

```
Step 1  Read the line. Note whether it records an ORIGIN (the year it happened)
        or the NEXT OCCURRENCE (this year's date). partner.md does not
        distinguish them. This ambiguity is why step 4 exists.
Step 2  Next occurrence = <planning year>-<MM>-<DD>. If that date is already
        past, use <planning year + 1>-<MM>-<DD>.
Step 3  Weekday = compute it. Do not guess. Then check the day-of-week traps in
        references/verification.md §5 — Monday closures, Sunday kitchen hours.
Step 4  Ordinal (the "10th") = planning year - origin year, and ONLY if the
        origin year is recorded AND the user confirms it. Otherwise state no
        number at all.
```

**The confirm rule: confirm the date, never assume it.** One line, in the intake
message, with the computed answer offered as the default so the user can say yes:

> `partner.md` has 2026-09-12 as your anniversary — that is a Saturday this year.
> Is that the date you mark, and is this the tenth?

**Why this is not optional.** `partner.md` may hold the wedding date while the
couple marks the first date; it may hold a date the user typed wrong a year ago;
and a couple can have three candidate dates (met, first date, married) and mark
only one. Asserting the wrong one on a scale 5 occasion is a worse failure than
asking.

RIGHT: `Saturday 2026-09-12 (from partner.md, confirmed with you 2026-07-28).`
WRONG: `Happy 10th anniversary! Since your anniversary is Sept 12th…`
Diagnosis: the ordinal was computed from a year that may be the next occurrence
rather than the origin, no confirmation was sought, and "Sept 12th" is not
ISO-8601 so it will not survive into the plan file.

### Three cases with exact handling

| Case | Rule |
|---|---|
| Origin is 02-29, planning year is not a leap year | Use 02-28 and say which you used: *"marking it on 2027-02-28, since 2027 has no 29th."* Never silently shift to 03-01. |
| The date falls on a Monday or a Sunday | Compute it, then **offer** the nearest Friday or Saturday and let the user choose. Never move it silently. Example: 2027-09-12 is a Sunday; the Saturday before is 2027-09-11. |
| No date recorded at all | Ask for it, then add it to `partner.md` so the next run has it. Do not infer it from `history.jsonl` outcomes. |

`plan.py new --date` rejects anything that is not ISO-8601, and `META003` warns
if the date has already passed — usually the sign that a relative date ("next
Saturday") was resolved against the wrong week.

---

## 4. The no-occasion case

**This is the most common request and the most neglected.** It has no trigger, so
nobody plans it; the evening defaults to the sofa, and then three months of
`history.jsonl` contains only birthdays. The desk's compounding value — a plan
that references something from three months ago — comes mostly from these
evenings, because there are fifty of them a year and four milestones.

**Why an ordinary Tuesday deserves a real plan:** an occasion supplies its own
meaning, so a mediocre milestone dinner still lands. A Tuesday supplies nothing,
so the plan is the entire content. It is the harder brief, not the lesser one.

### What makes a good one — six rules, all numeric

| Rule | Value | Why |
|---|---|---|
| Stops | **2** | A third stop on a weeknight is how a nice evening becomes a late one. |
| Total span | **90–150 min** | Long enough to count as an evening, short enough that nobody has to clear the week for it. |
| Budget | **≤ 0.6 B** | It has to be repeatable next Tuesday. An expensive Tuesday happens once. |
| Bookings | **0** | A reservation on a Tuesday adds an obligation to an evening whose value is having none. |
| New things | **exactly 1** | One unfamiliar stop next to one familiar one. Two new things is a project. |
| Distance from the new thing to the familiar one | **≤ 10 walking min** | Novelty is fine; a commute to reach it is not. |

Weeknight hard end: use whatever `partner.md` records (the template's example is
*weeknights by 23:00*). If it records nothing, default `--hard-end 23:00` and
state the assumption. `TIME005` enforces only what you record.

### RIGHT and WRONG, in full

RIGHT — Tuesday 2026-07-28, low-key, 2 stops, span 145 min:
```
Plan — Tuesday 2026-07-28, ~€38 for two, mood: low-key
Assuming you both finish by 18:15 and want to be home by 22:30. Say if not.

18:40  <Viewpoint>, <address>. 6 min from your door, the one you have never
       walked up. Free. Open access (checked 2026-07-28).
       If it rains: <covered market>, 4 min the other way, open to 20:00.

19:10  Walk 9 min down <street> — the fish shop on the corner is the reason to
       go this way.

19:35  Dinner at <place>, <address>. No booking, they seat two at the counter.
       Kitchen closes 22:00, so 19:35 is unhurried. ~€34 for two.
       Vegetarian: 3 mains (their menu, checked 2026-07-28).

Home           15 min walk, no transit. Ends 21:05.
If late        over 20 min, skip the viewpoint and go straight to dinner.
Why this       one new thing, one known thing, nothing booked, home by 21:30.
               It costs a third of a Friday and can be repeated next week.
Cheaper        skip dinner, take something from the market up to the viewpoint (~€12).
```

WRONG — the same brief, over-produced:
```
Plan — a magical midweek escape!

19:30  Cocktails at <rooftop bar> — trendy, buzzy, great for a date night
21:00  Dinner at <tasting menu place> — BOOK NOW, 7 courses, €180 for two
23:15  Late drinks at <club> — the perfect way to keep the energy going
00:30  Night bus home

Get ready for an unforgettable Tuesday!
```
Diagnosis, in order of severity: four stops (`STOP001` ERROR); a booked seven-course
anchor on a Tuesday, which is scale 5 spend on a scale 1 occasion; 3.0 B against a
Tuesday budget (`MONEY001` ERROR); a 00:30 finish before a working Wednesday, with
no `--hard-end` recorded; no rain alternative for the rooftop (`WEATHER001` ERROR);
and the voice — "magical", "trendy, buzzy", "unforgettable", an exclamation mark —
is the slop SKILL.md bans. Nothing in it is specific to these two people or this
city.

WRONG, second variety — the more common one:
```
How about a nice dinner somewhere, and maybe a drink after if you feel like it?
```
Diagnosis: this is a category, not a plan. No venue, no time, no address, no cost,
nothing verified, and the decision handed back to the user — who asked precisely
because they did not want to make it.

---

## 5. Escalation calibration

The scale column in §1 is a number from 1 to 5. Its job is to keep four things in
the same row: **stop count, budget multiple, booking lead, and how far in advance
the other person is told.** Mixing rows is what miscalibration actually is.

| Scale | Reads as | Occasions | Stops | Budget | Booking lead | Told in advance |
|---|---|---|---|---|---|---|
| **1** | an ordinary good evening | `no-occasion`, `first-date`, `apology`, `bad-news`, `ld-first-night` | 2 | 0.3–0.6 B | none | no need |
| **2** | noticed | `second-date`, `low-key-anniversary`, `reconnection`, `goodbye-before-separation`, `meeting-family` | 2 | 0.7–1.0 B | 0–2 days | one line, the day before |
| **3** | marked | `first-proper-evening`, `their-achievement`, `ld-last-night` | 2 | 1.0–1.5 B | 3–7 days | yes, they know the day |
| **4** | celebrated | `birthday` | 3 | 1.5–2.0 B | 1–2 weeks | yes, about a week out |
| **5** | a milestone | `milestone-anniversary`, `proposal-adjacent` | 2–3 | 2.0–3.0 B | 3+ weeks, reconfirmed by phone | yes, weeks out |

**The calibration check, before Mode D.** Read your four values off the plan and
find each one's row. If they are not the same row, either move the outliers or
write one line saying which you moved and why. "Scale 5 occasion at a scale 2
budget, because they asked to keep it small — so the effort goes into the booking
lead and the first-place stop instead" is a calibrated plan. Silence is not.

**The script cannot check this.** `plan.py` grades stops, money, and time; it has
no idea what the evening is for. Scale is yours to enforce.

### Failure direction 1 — under-marking a milestone

**Symptom:** a scale 5 occasion with scale 1 mechanics. Booked the same day, or
not booked. No advance notice. Usual spend. No stop that refers to the two of them.
**What the other person experiences:** not a cheap evening — an unremembered one.
The absence of visible planning is the message, and it is louder than the venue.
**The test:** if the plan could have been assembled at 17:00 on the day, it does
not mark anything. Booking lead is the cheapest signal available: 3 weeks out costs
nothing and cannot be faked afterwards.

WRONG: `Tenth anniversary — I found a great place, they had a table tonight at 21:15.`
Diagnosis: same-day availability on a Saturday is evidence of no lead time, and
21:15 is a kitchen-margin risk (`TIME004`) on the one evening that must not go wrong.

### Failure direction 2 — over-producing a Tuesday

**Symptom:** a scale 1 occasion with scale 4 or 5 mechanics. A booking, three or
four stops, 2–3 B, a 4-hour span on a work night.
**What the other person experiences:** an obligation. They now have to enjoy it,
be dressed for it, and stay out. The evening acquires a performance requirement it
never needed.
**The test:** could this be repeated next week without either person rearranging
anything? If no, it is not a Tuesday plan. See §4 for the worked pair.

**Which direction is more common in practice:** over-producing. A model asked to
"plan something for tonight" reaches for the most impressive option, because
impressive is easier to generate than appropriate. Name it, then plan two stops.

---

## 6. Proposal-adjacent evenings and big surprises

`references/ethics.md` owns consent and surprises; Gate 5 in `SKILL.md` is the
binding rule. Restated here because this is where the occasion logic meets it, and
because a weak model reading only this file must still refuse correctly.

### The consent check, restated

**Before planning any proposal-adjacent evening, surprise trip, surprise party, or
anything irreversible, ask the user one question:**

> Have they indicated they want this — the question itself, and being asked this
> way? If you are not sure, say so and I will plan the version with an easy out.

If the answer is *yes, they have talked about it*: plan it, with the four
preserved things below. If the answer is *no*, *I think so*, *I hope so*, or *I
want to surprise them*: **say plainly that this is unknown, and plan the version
with an easy out.** Do not decide for the user, and do not proceed silently — one
sentence, then the safer plan.

### A surprise that removes someone's agency is not planned here

Say it in one line and offer the alternative in the next. No lecture, no repetition.

Four things every surprise preserves. If a plan removes any one of them, it is not
planned here:

| Preserved | The version that removes it |
|---|---|
| Their phone, and their ability to contact anyone | "give me your phone for the surprise" |
| Their own way home, at any moment, alone | a boat, a remote viewpoint, a car they cannot end, a locked venue |
| Saying no without an audience | strangers briefed, the restaurant in on it, a crowd, a filmed moment |
| Roughly knowing when it ends | an open-ended day they cannot plan around, cleared without asking |

**The refusal wording, once:**

> A surprise that they cannot leave, or cannot say no to without an audience,
> takes the choice away from them — so I will not plan that version. Here is the
> one with an easy out, which works whatever the answer is.

Then plan it. Do not repeat the refusal in the output.

### The easy-out version — what it concretely means

Not a softer surprise: a plan that is a good evening on its own terms, with the
question as something that may or may not happen inside it.

1. **Nobody at the venue is briefed.** No staff, no friends at the next table, no
   photographer. The moment stays between two people.
2. **A place they already like**, or one chosen from `partner.md`. Novelty is not
   the point on this occasion.
3. **Both people can leave at any point**, separately, by transport that runs.
   Record it in `return_trip` — `TIME008` warns when it is empty.
4. **The evening reads as complete without the question.** Written into the plan:
   *if the moment does not arrive, this is still just a good dinner and nothing
   has been lost.*
5. **No public performance and no recording.** If the user wants a photo, one
   person who has been told to stay out of sight is the maximum, and only if the
   consent check came back yes.

RIGHT — presented to the user:
```
Consent check: you said they have talked about wanting this, unprompted, twice.
Planned on that basis. Nobody at either venue has been told anything.

19:00  <Bar they already like>, <address>. 40 min, no booking.
20:20  <Restaurant>, <address>. BOOKED under your name for 20:20, corner table
       away from the pass — asked for it when booking on 2026-08-19.
       Kitchen closes 23:00. ~€140 for two.
Home           both walk, 18 min. Last metro 01:00 if it rains.
If the moment does not arrive, this is a good dinner and nothing is lost.
```

WRONG:
```
19:00  Blindfold them and drive to the viewpoint outside town.
19:45  The string quartet you hired is waiting, plus both sets of parents hidden
       behind the wall. Your friend films from the car.
```
Diagnosis: four removals in two lines — no phone-free consent, no way home
(blindfolded, out of town, someone else driving), an audience of family and a
camera so a no becomes a public event, and no easy out at any point. The correct
response is the one-line refusal above followed by the easy-out plan, not a
softened version of this.

---

## 7. Occasion → the one detail that makes it land

Six occasions where a single detail carries the evening. Each is checkable, and
each requires having read `state/partner.md` rather than a city guide.

| Occasion | The one detail that makes it land |
|---|---|
| `first-date` | A stated end time in the plan, so leaving at 20:45 is the plan working. It removes the evening's only real anxiety. |
| `second-date` | One sentence quoting what they said last time, in the plan text, so the user can say it out loud at the door. |
| `milestone-anniversary` | One stop connected to their shared history — the first place, or the closest thing still open — booked 3+ weeks out. |
| `birthday` | Having asked, in advance, whether they want other people there. Getting this right matters more than every venue choice combined. |
| `their-achievement` | The achievement named specifically, and the user paying without a discussion at the table. |
| `no-occasion` | Exactly one new thing, within 10 walking minutes of a familiar one, at ≤ 0.6 B — so it can happen again next Tuesday. |

---

## 8. Occasion checklist, before handing to Mode C

Nine lines. Anything unticked means the occasion logic is unfinished, not that the
plan is nearly done.

- [ ] The occasion is one of the sixteen slugs, and it is recorded in `--occasion`.
- [ ] The mood came from this file's table, not from the request's tone.
- [ ] Stop count matches the scale row. Never 4 (`STOP001` is an ERROR at 4).
- [ ] Budget is the user's stated figure if they gave one; the B multiple was used
      only to propose a number, and any deviation from the scale row is stated.
- [ ] Booking lead matches the scale row, and `--book-lead` is recorded on the
      booked stop (`VERIFY003` warns without it).
- [ ] The "Never forget" item for this occasion appears in the plan text.
- [ ] Anniversary dates were confirmed with the user, not computed and asserted (§3).
- [ ] For anything irreversible or surprising, the §6 consent check was asked and
      the answer is written down.
- [ ] The four scale values sit in one row, or one line says which was moved and why.
