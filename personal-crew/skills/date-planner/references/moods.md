# Moods — the nine registers and the structure each one implies

This file owns **Mode B: mood selection.** It decides which of the nine moods a
request is, and what that choice does to the shape of the evening — stop count,
slack, start time, noise, and what gets actively excluded. Load it with
`references/occasions.md` after intake, and before `references/plan-craft.md`
turns the choice into clock times.

The nine names are fixed. Copy them exactly:

`low-key` · `romantic` · `adventurous` · `cultured` · `playful` ·
`celebratory` · `restorative` · `long-distance` · `repair`

`scripts/plan.py new --mood <name>` rejects anything else and exits **2**. It
also accepts a tenth value, `general`, which is not a mood — it is Mode H
(`references/general-mode.md`). A plan with no mood set gets `META001` at
severity **WARN**, not ERROR. The script will let a moodless plan through. That
is precisely why this file exists.

---

## 1. Mood governs structure, not just venue choice

The common failure is treating mood as an adjective applied to a fixed template:
same three stops, same 19:30 start, but the restaurant has dimmer lights. That is
not a romantic evening. It is a low-key evening with a lighting note.

Mood decides five structural things **before** any venue is named:

| What mood decides | Range across the nine |
|---|---|
| Stop count | 1 (long-distance) to 3 (adventurous, celebratory) |
| Slack between stops | 15 min (playful) to 35 min (romantic) |
| Whether anything is booked | required (celebratory) to forbidden (repair) |
| Start time | 16:00 (repair) to 20:45 (romantic anchor) |
| Total span | under 180 min (restorative) to 300 min (celebratory ceiling) |

### The same city, the same budget, two different evenings

Both of these are Lisbon, Friday 2026-08-14, EUR 100 for two, both pass
`plan.py check` at 0 ERROR / 0 WARN. Venue names are placeholders; a real plan
names verified venues per `references/verification.md`.

**Mood: romantic** — two stops, one booking, the money on one table.

```
19:15  Miradouro (outdoor, 30 min, EUR 0)  ends 19:45, walk 12  ->  19:57
20:30  Restaurant B (dinner, BOOKED, 90 min, EUR 78)          slack 33
       ends 22:00. Span 165 min.
       78 + tips 7.80 (the restaurant only) + transit 6.00 = 91.80 of 100.
       rain_alternative on the miradouro: covered arcade 4 min, open to 23:00
       Fri (checked 2026-07-28), no booking.
```

**Mood: playful** — three stops, nothing booked, the money spread thin.

```
18:15  Activity A (activity, 75 min, EUR 30)   ends 19:30, walk 8  -> 19:38
20:00  Restaurant C (dinner, not booked, 90 min, EUR 40)      slack 22
                                             ends 21:30, walk 6  -> 21:36
22:00  Dessert D (dessert, 45 min, EUR 12)                    slack 24
       ends 22:45. Span 270 min.
       82 + tips 5.20 (dinner and dessert only, not the activity)
       + transit 6.00 = 93.20 of 100.
```

Now the diff. Same city, same budget, same two people, same Friday:

| | romantic | playful |
|---|---|---|
| Stops | 2 | 3 |
| Span | 165 min | 270 min |
| First arrival | 19:15 | 18:15 |
| Booked stops | 1 | 0 |
| Slack | 33 min | 22 and 24 min |
| Target noise | quiet / low | medium / loud |
| Share of total spend on the anchor | 85% | 43% |
| A 25-minute delay costs | slack only, nothing dropped | the dessert stop, which was optional anyway |
| The thing that ruins it | a loud room | a venue that turns out to need a booking |
| Build direction | backwards from the 20:30 booking | forwards from the activity's opening hour |

**Nothing is shared between them.** Not a venue, not an hour, not a stop count.
The mood produced the structure and the structure produced the shortlist — not
the other way round. If your two mood options would generate the same skeleton
with different adjectives, you have not picked a mood yet.

---

## 2. The nine moods

Every subsection answers the same ten questions in the same order, so they can
be compared. The vocabularies below are closed sets — use these words, do not
invent new ones.

**Noise** (five levels, pick one): `quiet` = a whisper carries across a
two-top · `low` = normal speaking voice, no leaning in · `medium` = you lean in
sometimes · `loud` = you repeat yourself · `very loud` = no real conversation.

**Lighting** (five): `dim-warm` · `warm` · `neutral` · `bright` · `daylight`.

**Seating** (seven): `booth` · `two-top against a wall` · `bar stools` ·
`communal bench` · `outdoor terrace` · `bench with a view` · `none`
(standing or walking).

**Turnover** (five): `none` = they will never move you · `slow` = 2h+ implied ·
`standard` = about 90 min implied · `fast` = a stated 60–75 min limit ·
`queue-driven` = no reservations and people waiting.

**Walkability** (five): `same block` · `≤ 6 min` · `≤ 12 min` · `≤ 20 min` ·
`transit leg required`.

Stop counts and slack come from `references/plan-craft.md` section 5 and must
match it. Start times and spans are this file's defaults; override them for a
stated constraint, not for a preference you invented.

---

### 2.1 low-key

| | |
|---|---|
| **Optimises for** | Conversation with the lowest possible setup cost. Neither person has to perform, dress up, or be on time to the minute. |
| **Fails at** | Marking an occasion. If the honest answer to "how was it?" is "nice", low-key was the wrong pick for a birthday or an anniversary. |
| **Noise** | `low` |
| **Lighting** | `warm` or `neutral` |
| **Seating** | `two-top against a wall`, `outdoor terrace` |
| **Turnover** | `slow` or `none` |
| **Walkability** | `≤ 12 min` total across the evening |
| **Stops & slack** | 2–3 stops, 15–25 min slack. Anchor booked or not. |
| **Timing** | First arrival 18:30–19:30. Span 150–210 min. End before 23:00. |
| **Actively avoid** | Dress codes, queues, tasting menus, timed entries, anything with a printed start time, rooftop bars with a wait for the lift. |

**Mistake 1 — cheap mistaken for calm.**
WRONG: `21:00 Taberna X — EUR 8 a plate, always packed, great buzz.`
RIGHT: `19:00 Taberna X — the back room, 6 tables, EUR 8 a plate (checked 2026-07-28).`
Diagnosis: "always packed" and "buzz" are `loud`. Low budget is not low-key;
low noise is. The fix was a room and an hour, not a different venue.

**Mistake 2 — a third stop added to make it look like effort.**
WRONG: three stops, 15 min slack, 240 min span, "so it doesn't feel lazy".
RIGHT: two stops and 25 min slack, and the third idea moved to the one-line
alternative that `references/output-format.md` requires.
Diagnosis: low-key's product is unhurriedness. Adding a stop spends the only
thing it was buying.

**Worked outline** (2 stops, EUR 60 for two):
```
19:00  Wine bar, terrace, two-top by the wall. 35 min, EUR 14. Closes 00:00.
       Ends 19:35. walk 9 min - the route past the tiled facade on the north
       side.  available 19:44.  slack 16.
20:00  Neighbourhood restaurant, not booked, back room. 90 min, EUR 38.
       Kitchen 22:30 (seated 20:00, 150 min spare). Ends 21:30. Span 150 min.
       14 + 38 + tips 5.20 + transit 0 (both walkable) = 57.20 of 60.
Ends   No third stop. Either of you can suggest one; the plan does not need it.
```

---

### 2.2 romantic

| | |
|---|---|
| **Optimises for** | Uninterrupted attention on one person. The longest possible stretch at one table with the fewest interruptions. |
| **Fails at** | Groups, energy, novelty, and anyone who finds candlelit rooms embarrassing. Often wrong for a first date: intensity without a foundation reads as pressure, not romance. |
| **Noise** | `quiet` or `low`. This is the single hardest constraint to satisfy and the one most often faked. |
| **Lighting** | `dim-warm` |
| **Seating** | `booth`, `two-top against a wall`, `bench with a view` |
| **Turnover** | `none` or `slow`. A `fast` table cancels the mood outright. |
| **Walkability** | `≤ 12 min`, one travel leg only |
| **Stops & slack** | **2 stops**, 25–35 min slack. Anchor booked. |
| **Timing** | Anchor arrival 20:00–20:45 — after the room has filled and the daylight has gone. Span 165–200 min. |
| **Actively avoid** | `medium` noise or worse, `communal bench`, `bar stools` facing forward, `fast` turnover, live music with vocals, any screen in the room, a table adjacent to a group booking, a set menu with course explanations. |

**Mistake 1 — the third stop.**
WRONG: `bar 19:30 / dinner 20:50 / dessert 23:10 — a full romantic evening.`
RIGHT: `viewpoint 19:15 / dinner 20:30, 110 min at the table. Nothing after.`
Diagnosis: the 23:10 stop is legal arithmetic and it converts the best part of
the evening into a transition. `references/plan-craft.md` section 5 names the
third stop as *the* romantic-mood error. Delete it; do not shorten it.

**Mistake 2 — expensive mistaken for intimate.**
WRONG: `EUR 140 tasting menu, 12 courses, 2h15 — the nicest place in the city.`
RIGHT: `EUR 78 for two, one room, 8 tables, no time limit on the table.`
Diagnosis: a 12-course pace is a schedule with a stranger arriving every nine
minutes. Intimacy is a function of noise, turnover, and interruption count —
not of price. Verify the interruption pattern, not the star rating.

**Worked outline** (2 stops, EUR 100 for two): section 1 of this file, romantic
variant. Dinner duration: use the 90-minute `dinner` default from
`references/plan-craft.md` section 3; 110 is acceptable when turnover is
verified `none`.

---

### 2.3 adventurous

| | |
|---|---|
| **Optimises for** | A shared first. The test is whether the retelling has "and then" in it. |
| **Fails at** | Tiredness, a bad week, and anyone who dislikes being visibly incompetent in front of someone. Never use it for `repair` or as a substitute for `restorative`. |
| **Noise** | `medium` is fine; `loud` is tolerable at the anchor only |
| **Lighting** | anything, including `daylight` |
| **Seating** | anything, including `none` |
| **Turnover** | irrelevant at the anchor; the stop *after* it needs `slow` so there is somewhere to talk about what happened |
| **Walkability** | `transit leg required` is allowed — one leg, verified for the actual hour |
| **Stops & slack** | 3 stops, 20 min slack. Anchor unbooked, or a timed activity. |
| **Timing** | First arrival 17:00–18:30, because novelty depends on opening hours. Span up to 260 min. |
| **Actively avoid** | Anything they have already done (SKILL.md failure modes). Anything with no fallback. Anything that requires a skill they never agreed to need. Anything where failing is expensive. |

**Mistake 1 — novel to the model, not to them.**
WRONG: `A natural wine bar - something completely different!`
RIGHT: `Sidecar of the 28 tram at 18:10 from Martim Moniz, before the queues,
then the market she has walked past twice and never gone into (partner.md,
2026-05-03).`
Diagnosis: novelty is a property of *their* history, which lives in
`state/partner.md` and `state/history.jsonl`. Read both first
(`references/partner-memory.md`). Adventurous is the mood where a generic
answer is most obviously generic.

**Mistake 2 — a risky stop with no written branch.**
WRONG: `20:20 Activity A - hopefully we get in.`
RIGHT: `20:20 Activity A, walk-ins only, capacity 20. If it is full at the
door: Bar C moves to 20:30 and the evening is two stops. Same budget.`
Diagnosis: adventurous is the one mood allowed to contain a plan that might not
work — on the condition that the branch is written down before the night. An
unwritten branch is not tolerance for risk, it is an unfinished plan.

**Worked outline** (3 stops, EUR 92 for two): `references/plan-craft.md`
section 5, adventurous variant, including the tip arithmetic (`TIP_RATE` touches
`dinner`, `lunch`, `drinks`, `coffee`, `dessert` only — not `activity`).

---

### 2.4 cultured

| | |
|---|---|
| **Optimises for** | A shared object of attention that is not each other, and therefore something specific to talk about after. Good when talking *at* each other for three hours would be too much. |
| **Fails at** | People who want to talk the whole time. Late starts — most cultural venues shut while the evening is young. A hungry party: 75 minutes standing up is worse than it sounds. |
| **Noise** | `quiet` at the anchor, then `low` at the stop after it |
| **Lighting** | `neutral` or `bright` at the anchor |
| **Seating** | `none` at the anchor, so the next stop must have real seats |
| **Turnover** | n/a at the anchor; `slow` after |
| **Walkability** | `≤ 12 min` between anchor and the talking stop |
| **Stops & slack** | 2–3 stops, 20 min slack. Anchor is a **timed entry** — verify `last_entry` and the weekly closing day. |
| **Timing** | Build backwards from `last_entry`. First arrival 15:00–18:30. Span 180–220 min. |
| **Actively avoid** | Monday closures. Two timed entries in one evening. A 3-hour exhibition followed by dinner — nobody has three hours of attention. Free-entry evenings unless you verified the queue. |

**Mistake 1 — anchoring on `closes` instead of `last_entry`.**
WRONG: `18:30 Gallery - open until 19:00, plenty of time.`
RIGHT: `17:30 Gallery, last entry 18:00, closes 19:00 (their site, checked
2026-07-28). 75 min inside, out by 18:45.`
Diagnosis: at 18:30 with a last entry of 18:00 they are not getting in at all,
and even inside they would have 30 minutes of a 75-minute exhibition. `TIME003`
catches arrival after `last_entry`; it cannot catch a `last_entry` you never
looked up. `references/verification.md` section 2.

**Mistake 2 — the exhibition treated as the whole plan.**
WRONG: `Gallery 17:30-19:00, then home. A cultured evening.`
RIGHT: `Gallery 17:30-18:45, then dinner 19:15 at a place 10 min away with
`slow` turnover - the point is the hour spent arguing about the third room.`
Diagnosis: cultured buys a conversation topic. Without a second stop with seats
and time, you bought the topic and threw it away. The second stop is the mood,
not an add-on.

**Worked outline** (2 stops, EUR 94 for two):
```
17:30  Gallery. Last entry 18:00, closes 19:00. 75 min, EUR 24 for two.
       Ends 18:45. walk 10.  available 18:55.  slack 20.
19:15  Restaurant, not booked, 90 min, EUR 58. Kitchen 22:30 (seated 19:15,
       195 min spare). Ends 20:45. Span 195 min.
       24 + 58 + tips 5.80 (dinner only, not the gallery ticket)
       + transit 6.00 = 93.80 of 100.
Ask    "Which room would you take home?" is the question the plan is buying.
```

---

### 2.5 playful

| | |
|---|---|
| **Optimises for** | Laughing, and being visibly bad at something together. Low stakes in both money and pride. |
| **Fails at** | A hard conversation, a milestone, and anyone who reads any game as a competition they have to win. Also fails when either person is tired — playful needs energy it does not supply. |
| **Noise** | `medium`, up to `loud` at the anchor |
| **Lighting** | `bright` |
| **Seating** | `bar stools`, `communal bench`, `none` |
| **Turnover** | `fast` or `queue-driven` are both acceptable |
| **Walkability** | `≤ 12 min` |
| **Stops & slack** | 2–3 stops, 15 min slack. Anchor unbooked. |
| **Timing** | First arrival 18:00–19:00. Span 150–210 min. Soft end. |
| **Actively avoid** | Anything precious or expensive (SKILL.md). Anywhere a score matters. Anything you would feel bad abandoning 20 minutes in. Deposits, entry fees over EUR 20 a head, and dress codes. |

**Mistake 1 — stakes smuggled back in.**
WRONG: `Book the karaoke room, EUR 45 for two hours, prepaid, 21:00-23:00.`
RIGHT: `Arcade, pay per game, EUR 12 between you, leave whenever it stops
being funny.`
Diagnosis: a prepaid two-hour slot means being bored on the clock, having
already paid. Playful requires the plan to survive being abandoned — a booking
and a fee are the two things that stop it.

**Mistake 2 — competitive when they asked for silly.**
WRONG: `Pub quiz - teams of 4, ranked, prize for first.`
RIGHT: `Mini golf, 9 holes, keep no score. The bad hole is the story.`
Diagnosis: "we both need to laugh" is not "we need to find out who is better".
If the user said silly, remove the ranking. If they said competitive, that is a
different request and you should reflect it back before planning.

**Worked outline** (3 stops, EUR 93 for two): section 1 of this file, playful
variant.

---

### 2.6 celebratory

| | |
|---|---|
| **Optimises for** | Marking it. The evening must be visibly not a normal Tuesday, and the marking must be legible to the other person without being explained. |
| **Fails at** | Rest, a private difficult conversation, and a tight budget — celebratory with EUR 40 is a low-key evening with an apology attached. Also fails for someone who dislikes being the centre of attention. |
| **Noise** | `low` to `medium` |
| **Lighting** | `warm` |
| **Seating** | A reserved table, ideally a specific requested one (window, corner, terrace) |
| **Turnover** | `none`. A time limit on the table is disqualifying. |
| **Walkability** | `≤ 6 min` between the anchor and the stops either side of it |
| **Stops & slack** | 3 stops, 25 min slack. Anchor **booked**, 110 min, confirmed by phone, with `book_lead` recorded. |
| **Timing** | Anchor arrival 20:00–20:30. Span up to 300 min, keeping 15 min against `hard_end`. |
| **Actively avoid** | Under-booking. A venue that will not confirm. A surprise that removes agency (SKILL.md Gate 5). Staff singing, unless you know for a fact they would like that. |

**Mistake 1 — no booking, or a booking with no lead time.**
WRONG: `20:30 Restaurant - popular, so get there early.`
RIGHT: `20:30 Restaurant, BOOKED. Call today (Tue); they hold the window table
until 20:45. Confirmed by phone 2026-07-28. book_lead: "book 10 days ahead".`
Diagnosis: `VERIFY003` fires on a booked stop with no `book_lead`, and "get
there early" on the one night that was supposed to be special is the named
celebratory failure. Under-booking is the whole failure mode for this mood.

**Mistake 2 — the entire budget on the anchor.**
WRONG: `EUR 150 tasting menu on a EUR 150 budget. Everything else is free.`
RIGHT: `EUR 110 dinner, EUR 14 opener, EUR 0 walk, tips 12.40, taxi home 12.00
= 148.40 of 150. Named: a second bottle is not in this number.`
Diagnosis: `MONEY001` fires above 10% over, and tips plus the taxi home is
routinely 15–20% of a celebratory evening. See `references/budget.md`. The
"getting home" line is not optional on the night you have both had wine.

**Worked outline** (3 stops, EUR 150 for two):
```
19:30  Rooftop or terrace for one drink. 35 min, EUR 16. Closes 01:00.
       walk 6.  available 20:11.  slack 29.
20:40  Restaurant, BOOKED, 110 min, EUR 116. Kitchen 23:00 (140 min spare).
       Requested: the corner table. Confirmed by phone 2026-07-28.
       Ends 22:30. walk 5.  available 22:35.  slack 25.
23:00  Dessert or a last drink, not booked, 45 min, EUR 14. Closes 01:30.
       Ends 23:45. Span 255 min. hard_end 00:15 - 30 min spare.
       146 + tips 14.60 + transit 12.00 = 172.60 vs budget 150  <- 15.1% over,
       past the 10% tolerance, so MONEY001 is an ERROR and this plan is blocked.
```
The timing is clean and the money is not, deliberately: dinner at EUR 116 looked
affordable against 150 until tips and two taxis were added. Bring dinner to
EUR 95 (total 149.50) or state the budget as 175. Run `plan.py check` before
presenting, every time.

---

### 2.7 restorative

| | |
|---|---|
| **Optimises for** | Reducing input. Fewer decisions, less travel, no clock either person has to watch. |
| **Fails at** | Novelty, celebration, and anyone for whom a quiet evening reads as boring. It is **not** a fix for a conflict — that is `repair`, and confusing the two wastes the evening. |
| **Noise** | `quiet` |
| **Lighting** | `dim-warm` or `daylight` |
| **Seating** | `booth`, `bench with a view`, `outdoor terrace` |
| **Turnover** | `none` |
| **Walkability** | `same block` or `≤ 6 min`. **One travel leg for the whole evening.** |
| **Stops & slack** | **2 stops**, 30 min slack. Nothing booked. Total span under **180 min**. |
| **Timing** | First arrival 17:30–19:00. End by 21:30. |
| **Actively avoid** | Packed schedules and long transit (SKILL.md). A booking that has to be kept. Any decision left to the night — pick the dish, pick the route, pick the seat in advance. |

**Mistake 1 — a nice evening that is still three stops and four kilometres.**
WRONG: `Sauna 18:00, dinner 20:00 across town, bar 22:15. Very relaxing.`
RIGHT: `Sauna 18:00 (75 min), then the restaurant 6 min away at 19:45. Home
21:15.`
Diagnosis: two metro legs and a 22:15 stop is a logistics exercise with a spa
theme. Restorative is measured in travel legs and total span, not in whether the
venues sound relaxing. Span 195 min already breaks the 180 ceiling.

**Mistake 2 — booking "to be safe".**
WRONG: `Booked 19:45, table held 15 min.`
RIGHT: `Not booked. They seat two without a reservation before 20:30 on
weekdays (checked 2026-07-28). If it is full, the place 4 min further is also
quiet and never full.`
Diagnosis: the obligation is the thing being removed. A held table means one
more thing to be on time for on the evening whose entire purpose is having
nothing to be on time for. Replace the booking with a verified second option.

**Worked outline** (2 stops, EUR 70 for two):
```
18:00  Bathhouse / quiet cafe / park bench with a view. 75 min, EUR 30.
       Ends 19:15. walk 6.  available 19:21.  slack 34.
19:55  Restaurant, not booked, quiet back room. 75 min, EUR 34.
       Kitchen 22:00 (seated 19:55, 125 min spare). Ends 21:10. Span 190 min.
       -> 190 breaks restorative's own 180 ceiling. This is a mood rule, not a
          script rule: plan.py has no span check under MAX_TOTAL_MIN = 300, so
          nothing will fail. Fix it yourself - start 17:45, or cut the first
          stop to 65 min.
       64 + tips 3.40 (the restaurant only) + transit 0 (both walkable)
       = 67.40 of 70.
Decided in advance: which sauna slot, which table, who orders. Nothing on
the night.
```

---

### 2.8 long-distance

Summary here; the detail is section 3 of this file, because this mood does not
have venues and most of the usual arithmetic does not apply.

| | |
|---|---|
| **Optimises for** | A genuinely shared experience while apart, at an hour neither person quietly resents. |
| **Fails at** | Physical presence. Anything needing more than about 90 minutes of both evenings. More than two people. Anything that depends on frame-accurate sync over a domestic connection. |
| **Noise / Lighting / Seating / Turnover** | n/a — the "venue" is each person's own room plus one shared object |
| **Walkability** | n/a. Replace with **timezone distance**: under 3h is easy, 3–6h needs care, over 6h means no evening-evening slot exists. |
| **Stops & slack** | 1–2 stops. Slack n/a. The anchor is a start time written in **both** timezones. |
| **Timing** | Nothing before 07:00 or after 23:00 in either local time. See section 3.4. |
| **Actively avoid** | Timezone-blind scheduling (SKILL.md). "Watch a film together" as the only idea. Anything with a hard start time that one of them will be commuting through. |

**Mistake 1 — one time written down.**
WRONG: `Call at 21:00 Friday.`
RIGHT: `Friday 2026-08-14, 21:00 Lisbon = 15:00 Chicago. Both of you put that
in your own calendar in your own time.`
Diagnosis: one time in a two-timezone plan is a 50% chance of being the wrong
one. Every long-distance plan writes both, with the city names attached.

**Mistake 2 — the convenient hour is the planner's hour.**
WRONG: `22:00 my time works great.`
RIGHT: `22:00 Lisbon is 16:00 for them - fine. 22:00 for them is 04:00 for me,
which is why I am not proposing the reverse.`
Diagnosis: the user is the one asking, so their evening is the default frame and
the other person's morning silently absorbs the cost. State both, then choose.

---

### 2.9 repair

Summary here; the detail, including what to refuse, is section 4.

| | |
|---|---|
| **Optimises for** | A hard conversation in a setting either person can leave without it being a scene. |
| **Fails at** | Everything else. It is not romantic, not fun, not a celebration, and it does not resolve anything by itself. |
| **Noise** | `quiet` |
| **Lighting** | `neutral`. Not `dim-warm` — dim lighting reads as staged and adds a second thing to negotiate. |
| **Seating** | `two-top against a wall`, or a walk with a bench on the route. **Not a booth** — hard to leave. |
| **Turnover** | `slow`, but not `none`. A table nobody will ever move you from becomes a table nobody can leave. |
| **Walkability** | `≤ 6 min`, and each stop must have its own independent route home. |
| **Stops & slack** | **2 stops**, 20 min slack. **Nothing booked.** Repair dinner is 75 min, not 90. |
| **Timing** | First arrival 16:00–19:00, daylight if possible. End by 21:00. |
| **Actively avoid** | Alcohol-forward venues, third parties of any kind, spectacle, surprises, and any public setting where one of them would have to manage their face. |

**Mistake 1 — niceness deployed as the argument.**
WRONG: `The nicest restaurant in the city, the window table, flowers waiting.`
RIGHT: `A quiet cafe at 16:30 with a two-top by the window, and a 20-minute
walk after if it is going well.`
Diagnosis: an expensive gesture converts "I want to talk" into "I have spent
money and now you owe me a good outcome". That is pressure wearing a nice shirt,
and it is what SKILL.md Gate 5 means by a tactic.

**Mistake 2 — the repair delivered as a surprise.**
WRONG: `Don't tell them what it's about - just get them there.`
RIGHT: `Tell them beforehand: "I'd like to talk about Tuesday. Coffee at 16:30
on Saturday?" They arrive having decided to come.`
Diagnosis: a surprise removes their choice about whether to have the
conversation at all, which is the one choice they most need. Gate 5.

**Worked outline** (2 stops, EUR 53 for two): `references/plan-craft.md`
section 5, repair variant, where nothing is booked on purpose and the plan says
so in one line rather than leaving the user to notice.

---

## 3. long-distance in detail

### 3.1 The timezone arithmetic

Do this before naming any activity. Four steps, on paper.

```
Step 1  Write both cities and both UTC offsets for the ACTUAL date, not today.
        Northern and southern hemispheres change clocks on different weekends,
        so an offset that held in March is wrong in August.
Step 2  offset_gap = offset(A) - offset(B), in hours.
Step 3  Awake window for each person = 07:00 to 23:00 local.
        Overlap = the hours that are inside BOTH windows once shifted.
Step 4  If the overlap is empty, there is no synchronous slot. Say so, and go
        asynchronous (section 3.3). Do not pick the least bad 02:00.
```

Two worked cases, for Friday 2026-08-14:

| Pair | Offsets | Gap | Evening-for-both slot? | What to propose |
|---|---|---|---|---|
| Lisbon / Chicago | UTC+1, UTC−5 | 6h | No — 21:00 Lisbon is 15:00 Chicago | 21:00 Lisbon = 15:00 Chicago. Their afternoon, the user's evening. Say which is which. |
| Lisbon / Tokyo | UTC+1, UTC+9 | 8h | No, and no afternoon one either | Lisbon 08:00 = Tokyo 16:00. The only band inside both 07:00–23:00 windows is Lisbon 07:00–15:00. Propose breakfast-for-one, evening-for-the-other, and name it as that. |

Check the reverse before you send it: 21:00 Chicago is **03:00 Lisbon**. That is
the number the next rule exists for.

### 3.2 The 03:00 rule

**Never propose anything that lands between 23:00 and 07:00 in either person's
local time.** Not "just this once", not "they said they don't mind", not for an
anniversary. A plan that costs someone a night's sleep is a plan they will be
worse company for and will remember as an obligation.

If the only overlap is inside that band, write exactly this shape:

> There is no hour that is evening for both of you — the gap is 8 hours, so your
> 21:00 is their 05:00. Two honest options: 08:00 your time on Saturday, which
> is 16:00 theirs; or keep it asynchronous this week and do the synchronous one
> when one of you is travelling.

Then let the user choose. Do not choose the 03:00 for them, and do not present
it as an option "if you're both up for it".

### 3.3 Synchronous versus asynchronous

| | Synchronous | Asynchronous |
|---|---|---|
| Needs | A shared start time in both timezones, both awake, both free | A deadline, not a time |
| Duration to plan for | 45–90 min. Over 90 and it becomes a shift. | Spread over 2–7 days |
| Fails when | The gap is over 6 hours, or one of them has a 07:00 start | One person does their half and the other forgets — so it needs a stated day |
| Use it for | The one thing per week that has to be live | Everything else, especially in a gap over 6 hours |
| Written as | `anchor: 21:00 Lisbon / 15:00 Chicago, Friday 2026-08-14` | `by Thursday 2026-08-13, then 30 min on the Friday call` |

Default: **one synchronous anchor per week, plus one asynchronous thread
running underneath it.** Two synchronous anchors in a week with a 6-hour gap is
where long-distance planning starts to feel like project management.

### 3.4 Eight ideas that are not "watch a film together"

Each is written as a weak model can copy it: what it is, how long, and what
makes it not generic.

1. **Same meal, two kitchens.** One of them picks the recipe and sends the
   shopping list 24 hours ahead. Both cook on the call. 60–75 min synchronous.
   The specificity is the recipe choice — pick one from the city the other one
   lives in.
2. **Parallel walk.** Both walk their own neighbourhood on the phone for 30
   minutes and each has to describe three things the other has never seen.
   Synchronous, and it ends when the walk ends, which is a built-in exit.
3. **Delivery swap.** Each orders, from their own city, something typical of the
   *other's* city, then they compare how wrong it was. 45 min synchronous,
   budget EUR 15–25 a side.
4. **Twenty pages by Thursday.** Same short reading — a chapter, an article, a
   short story — read separately, then 30 minutes on it. Asynchronous prep,
   synchronous payoff, near-zero cost, and it produces an actual conversation
   rather than a status update.
5. **A package with a use-by date.** Mail something small that has to be opened
   *on the call*, not before. The rule is the point; the object can be cheap.
   Post takes longer than you think — check the shipping estimate and add 3 days.
6. **One shared document.** A single list, added to by both for a week — things
   to do when they are next in the same place — read out loud at the end of the
   week. Asynchronous, and it is the only idea here that produces a plan for the
   visit as a side effect.
7. **A fixed-start live event, watched apart.** A broadcast concert, a match, a
   livestreamed talk. Text through it, then call for the last 15 minutes. The
   fixed start time is doing the work a film cannot: neither of them is pausing
   to re-sync.
8. **Turn-based game with a one-sentence rule.** Any correspondence game — the
   rule is that each turn comes with one sentence about the day. Asynchronous,
   runs for weeks, and the sentence is the actual content.

If the user wants a ninth: **book the next visit as the activity.** 45 minutes,
both with a calendar open, and the output is a booked date rather than a nice
evening. It is the highest-value long-distance plan there is and it is not
romantic at all, which is worth saying out loud.

### 3.5 What the long-distance plan text must contain

```
When         Friday 2026-08-14. 21:00 Lisbon = 15:00 Chicago. Put it in your
             own calendar in your own time.
What         <the shared thing>, about 60 min.
Before       <who> does <what> by <when>, in their own local date.
If it drops  Call back once; if the line is bad twice, switch to voice only.
             Neither of you rescheduling is a signal about anything.
Ends         <the built-in ending>. Nobody has to decide when to hang up.
```

The "if it drops" line matters more than it looks: a dropped call at the end of
a long week is the moment a long-distance evening turns into a bad one, and
deciding in advance that it means nothing is a real intervention.

---

## 4. repair in detail

### 4.1 What it is for

One thing: making it possible to have a conversation that is already going to
happen, in a setting that does not make it worse. That is the entire scope.

It is not for producing forgiveness, not for softening someone up, and not for
demonstrating effort. Those are the three things users most often want from it,
and all three are the reason section 4.4 exists.

### 4.2 Venue requirements, all four mandatory

| Requirement | Test it must pass | Why |
|---|---|---|
| **Quiet** | `quiet` noise: a low voice carries across a two-top | Neither person should have to raise their voice to say something difficult, and neither should have to repeat it. |
| **Leavable** | Either person can stand up and be outside in under 60 seconds, with an independent route home from that stop | The conversation only works if staying is a choice. `two-top`, not `booth`. Aisle side, not the inside of a banquette. |
| **No third parties** | No friends, no family, no double date, and no venue where staff must interrupt — no set menu, no course explanations, no table-side anything | An audience of any size, including one waiter, changes what either person is willing to say. |
| **Not alcohol-forward** | Not a bar, not a wine bar, not a cocktail place. A drink may be available; it must not be the reason the venue exists | Alcohol makes a hard conversation louder and less accurate. If either person has said they drink when upset, choose a venue with none — and **do not write that in `state/partner.md`** (Gate 5: no health details). |

Two more that are not negotiable in practice: **nothing booked** (a held table
is a reason to stay), and **a hard end by 21:00** so that neither person is
having this conversation at midnight.

### 4.3 What it must not be

| Not this | Because |
|---|---|
| A **tactic** — a plan whose job is to produce a specific answer | SKILL.md Gate 5. A plan cannot make someone agree. |
| A **surprise** | It removes their choice about whether to have the conversation, which is the choice that matters most. Tell them what it is about when you propose it. |
| A **public setting** | A restaurant with 40 people means one of them is managing their face instead of talking. |
| A **grand gesture** | Expense converts a request into a debt. |
| **Combined with a celebration** | "Dinner for your birthday, and also we need to talk" is two evenings and both are ruined. |
| An **anniversary substitute** | If the date is fixed and the conflict is live, say that repair comes first and the anniversary can be marked later, on purpose, as its own thing. |

### 4.4 The honest note, and what to say

SKILL.md Gate 5: *"Repair mode is not a tactic. If the user frames a plan as a
way to win an argument, get around a boundary, or manage someone, say once that
a plan cannot do that, and offer the honest version instead."*

**Say it once.** Not three times, not in every message, not as a lecture. Then
plan the honest version and move on. Repeating it is its own kind of pressure
and it also ends the conversation with the user.

Trigger phrases that mean you say it: "so she'll forgive me", "to get him to
drop it", "so she can't stay angry", "make it impossible to say no", "win her
back with", "so he sees how much effort I made", "she said she needs space but".

**Copy one of these three, then continue planning.**

> A plan cannot settle this one — the conversation does that, and the plan's only
> job is a room quiet enough to have it in. Here is that room, and here is how
> either of you can leave.

> I can build you somewhere quiet and easy to walk out of. I would not build it
> to be impressive, because effort on display tends to read as a bill. Here is
> the plain version.

> They have asked for space, so the useful plan is the one you offer and they
> accept, not one they arrive at. Here is a short, low-stakes option you can put
> to them, and it is fine if the answer is not this week.

**WRONG — what a weak model does instead:**

> Great idea! A beautiful evening will show her how much you care. Book the
> rooftop, order the champagne, and she will not be able to stay upset.

Diagnosis: three failures at once. It endorses the plan as a mechanism for
producing an outcome in another person; it picks an alcohol-forward, public,
`loud` venue; and "will not be able to" is the exact framing Gate 5 forbids —
it treats her agency as an obstacle.

**WRONG in the other direction:**

> I cannot help with this. Using a date to manipulate someone is unethical and
> I would encourage you to reflect on the relationship.

Diagnosis: the user asked for help with something real and got a moral lecture
and no plan. Gate 5 says say it once and **offer the honest version**. Refusing
the whole task is not the gate, it is an over-read of it.

### 4.5 The repair plan text

```
16:30  Cafe P, <address>. Two-top by the window, quiet in the afternoon
       (checked 2026-07-28). Not booked - nothing holds either of you here.
       45 min, EUR 9. Ends 17:15. walk 8 min if you both want to keep going.
17:45  Restaurant Q, <address>. Not booked, seats two before 19:00 on
       Saturdays. 75 min, EUR 34. Kitchen 22:00. Slack 22. Ends 19:00.
       9 + 34 + tips 4.30 + transit 0 = 47.30. Span 150 min.
Ends   By 19:00 at the latest. Either of you can end it after the cafe and
       that is a complete version of this plan, not a failed one.
Say    Tell them beforehand what it is about. "I'd like to talk about
       Tuesday - coffee at 16:30 on Saturday?"
Home   Both of you can walk or get a taxi from either stop, independently.
```

Note the two structural features that do the actual work: the second stop is
**optional and unbooked**, and the first stop is a complete evening on its own.

---

## 5. Reading the mood from what the user said

### 5.1 Fifteen phrasings that decide it

| What they said | Mood | The tell |
|---|---|---|
| "somewhere we can actually talk" | `low-key` | "actually" means the last one was loud |
| "nothing fancy, I just want to see them" | `low-key` | low setup cost is the request |
| "I want to properly take them out" | `romantic` | "properly" means one good table |
| "something romantic but not cheesy" | `romantic` | keep `dim-warm`; drop candles, roses, violins. Write the exclusion into the plan. |
| "something different, we always do the same thing" | `adventurous` | "always" is the constraint, not "different" |
| "she's never been to the old market" | `adventurous` | a named first |
| "there's an exhibition I want to see" | `cultured` | the anchor is already chosen and it is timed |
| "he'd love the film thing at the cinemateca" | `cultured` | fixed start time, verify it |
| "something silly, we both need to laugh" | `playful` | "silly" excludes competitive |
| "I want to lose at something with him" | `playful` | low stakes stated explicitly |
| "she got the promotion" | `celebratory` | external good news |
| "it's been a brutal week for both of us" | `restorative` | recovery, not novelty |
| "I want a quiet evening in the same room" | `restorative` | "same room" is the whole spec |
| "she's in Berlin until October" | `long-distance` | geography, verify the offset for the actual date |
| "we had a fight and I want to fix it" | `repair` | say the Gate 5 line once if "fix" means "win" |

Two more that are unambiguous and worth knowing: "I need to apologise properly"
is `repair`, and "his parents are in town" is not a mood at all — it is Mode H,
`references/general-mode.md`.

### 5.2 The five ambiguous ones — ask, in one line

Do not guess these. Ask once, offer the two options by name, and proceed on the
default if there is no answer (`references/intake.md`).

| What they said | Why it is ambiguous | Ask exactly this | Default if no answer |
|---|---|---|---|
| "date night" | fits six of the nine | "Low-key or something with a bit more to it?" | `low-key` |
| "our anniversary is Friday" | occasion, not mood — `celebratory` and `romantic` produce different evenings | "Marking it properly with a booking, or the two of you and a quiet table?" | `romantic` for under five years, `celebratory` for a round number |
| "surprise her" | may be fine, may breach Gate 5 | "Happy to plan it — has she said she likes surprises? I'll build in an easy out either way." | a plan she can decline, with the surprise limited to the venue choice |
| "I want to impress them" | first date and milestone are opposite | "Second date, or is this marking something?" | `cultured` for early dates, `celebratory` for a milestone |
| "something cheap" | **this is a budget, not a mood** | "Got it, under EUR 40 — and what register: easy and quiet, or something to do?" | `low-key` at the stated number |

The last row is the most common misread in this whole file. A weak model maps
cheap → `low-key` automatically. Cheap is orthogonal: `playful`,
`adventurous`, `cultured` and `restorative` all have EUR 30 versions. See
`references/budget.md`.

---

## 6. Mixing and switching

### 6.1 Why you pick exactly one

The plan JSON has one `mood` field and the script validates one value. That
constraint is deliberate. Two moods averaged produce the hedge: three stops with
30 minutes of slack, `medium` noise, one soft booking — which satisfies neither
and reads as indecision.

WRONG: `mood: romantic + playful. Mini golf, then a candlelit dinner, then a bar.`
RIGHT: `mood: playful. Mini golf, dinner, dessert. Alternative line: "romantic
version - skip the golf, book the corner table at X, 20:30."`
Diagnosis: mini golf and candlelight in one evening ask the other person to
switch register twice in three hours. Pick one; the second one goes in the
one-line alternative that `references/output-format.md` requires.

### 6.2 When two are genuinely plausible

Three rules, in order.

1. **The mood that governs the anchor wins.** If the fixed point is a booked
   table, it is `romantic` or `celebratory`. If the fixed point is a timed
   activity, it is `adventurous` or `cultured`. The other candidate can only
   influence the close.
2. **The lower-energy one wins on a weekday after work.** `playful` on a
   Thursday at 20:00 is asking for energy neither of them has.
3. **`repair` and `restorative` never blend with anything.** If either is a
   candidate, it wins outright. A repair evening with celebratory elements is
   the mistake in section 4.3.

Then put the loser in the single alternative line. That is the mechanism for two
plausible moods — not a blended plan.

### 6.3 The mid-evening switch

Some evenings change register at 21:00, and a good plan already permits it. It
permits it structurally, not by saying "be flexible".

**What the plan must already contain for a switch to be possible:**

- The last stop is `booked: false` with no prepaid fee. A switch is mostly the
  act of dropping or replacing it.
- One named alternative within 6 walking minutes of the anchor, verified, with
  its own hours and source — the same standard as a `rain_alternative`
  (`references/plan-craft.md` section 7).
- The "Early out" and "If it runs long" lines already written
  (`references/plan-craft.md` section 6), so ending early is a stated option
  rather than a decision someone has to make out loud.
- At least 15 minutes of spare against `hard_end`, so extending is legal.

**Which switches are available, and which are not:**

| From | To | Available? |
|---|---|---|
| `playful` | `low-key` | Yes — drop the third stop, stay at the table |
| `adventurous` | `low-key` | Yes — this is the written branch when the risky stop fails |
| `cultured` | `low-key` | Yes — the talking stop absorbs it by design |
| `celebratory` | `low-key` | Yes — the close was optional |
| `low-key` | `romantic` | Sometimes — only if the second stop happens to be `quiet` and `slow`. Do not plan on it. |
| anything | `celebratory` | No — it needs a booking that does not exist |
| anything | `repair` | **No.** Never mid-evening, never as a swerve. It gets its own occasion, proposed in advance. |
| `repair` | anything | No. Ending early is the good outcome, not upgrading. |

---

## 7. Mood plus occasion

Occasion is *why tonight*; mood is *what shape tonight has*. They are chosen
separately and they constrain each other. Occasion definitions, and the rules
specific to each, are in `references/occasions.md` — this table only covers
which pairings work.

Legend: **D** = the default for that occasion · **W** = works · **R** = risky,
only with a stated reason · **X** = a mistake, do not do it.

| | first date | dates 2–5 | ordinary week | birthday | anniversary | milestone news | apology | reconnection |
|---|---|---|---|---|---|---|---|---|
| `low-key` | **D** | W | **D** | R | R | W | W | **D** |
| `romantic` | R | W | W | W | **D** | W | X | W |
| `adventurous` | R | **D** | W | W | R | W | X | W |
| `cultured` | W | W | W | W | W | R | X | W |
| `playful` | W | W | W | **D** | R | W | X | W |
| `celebratory` | X | R | X | W | W | **D** | X | R |
| `restorative` | X | R | W | R | R | X | X | W |
| `long-distance` | R | W | W | W | W | W | R | W |
| `repair` | X | R | X | X | X | X | **D** | W |

**The six combinations to never produce, with the reason in one line:**

| Combination | Why it is a mistake |
|---|---|
| first date + `celebratory` | A booked 110-minute table with someone you have met once is a commitment neither of you agreed to. |
| first date + `restorative` | Restorative depends on comfort that does not exist yet; it reads as flat. |
| first date + `repair` | There is nothing to repair. If there is, it is not a first date. |
| apology + any of `romantic`, `adventurous`, `cultured`, `playful`, `celebratory` | All five are pleasant, and pleasantness offered instead of a conversation is section 4.3's grand gesture. |
| anniversary + `repair` | Two evenings in one. Split them: repair first, mark the anniversary separately and on purpose. |
| birthday + `repair` | Same, worse. Their day becomes about the conflict. |

**Two that are only risky, and what makes them fine:**
`anniversary + low-key` works when the couple have explicitly said they do not
want a fuss — record that in `state/partner.md` so the next plan knows.
`ordinary week + celebratory` works exactly once, as a deliberate surprise for
no reason, and only if Gate 5's consent test passes.

---

## 8. The mood check, before you compose

Eight boxes. Every one is a name or a number, not a judgment. Run it before
loading `references/plan-craft.md`.

1. [ ] Exactly one mood is chosen, spelled as one of the nine, and it is set in
       the plan: `plan.py set --slug <slug> --mood <name>`. Not `general`
       unless this is Mode H.
2. [ ] The mood came from something the user actually said (section 5), or from
       `state/partner.md` / `state/history.jsonl` — not from the occasion alone.
       Check `plan.py recall --mood <name>` for how that mood has gone before.
3. [ ] Stop count and slack match the row for this mood in
       `references/plan-craft.md` section 5. Romantic is 2. Restorative is 2.
       Repair is 2.
4. [ ] The booking rule for this mood is satisfied: `celebratory` has one booked
       stop with a `book_lead`; `repair` and `restorative` have none.
5. [ ] The target noise level is written down as one of the five names, and each
       venue was checked against it — not assumed from the cuisine or the price.
6. [ ] The mood-plus-occasion cell in section 7 is not **X**. If it is **R**,
       the stated reason is written into the plan the user reads.
7. [ ] The "actively avoid" list for this mood contains nothing that is in the
       plan. Read it again against the stop list, item by item.
8. [ ] If the mood is `repair`: the Gate 5 line was said once if it was needed,
       nothing is booked, nothing is a surprise, and there are no third parties.
       If the mood is `long-distance`: both local times are written, and neither
       falls between 23:00 and 07:00.

If box 3 or box 7 fails, the fix is the venue list, not the mood. Changing the
mood to fit a venue you liked is how a plan ends up being about the model's
taste instead of the other person's.
