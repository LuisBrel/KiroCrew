# Output format — Mode E

This file owns what the user actually sees. It is loaded once the plan is composed
and checked, immediately before presenting. The six worked plans in §5 are the
most valuable part: copy their shape rather than inventing one.

`assets/templates/plan.md` holds the bare template. This file holds the rules and
the examples.

**The venues in every example below are fictional and marked as such.** They exist
to teach the format. A real plan uses real, verified places
(`references/verification.md`).

---

## 1. The format rules

| Rule | Why |
|---|---|
| One screen | If it scrolls, the user reads half of it |
| Absolute times on every line | "early evening" cannot be executed |
| Street address for every venue | A name alone is a search task, not a plan |
| Verification inline with its date | `open until 00:00 Fri (checked 2026-07-28)` |
| Money per stop, and a total | A budget checked only at the end is not a budget |
| Fallback block, always | Rain, overrun, and the return trip |
| "You handle" block | Who books, who pays, how each gets home |
| Unverified block when anything is | Never present unverified as verified |
| One tradeoff line | Why this plan and not another |
| One alternative, one line | A real choice, not take-it-or-leave-it |

Banned: emoji headers, "unforgettable", "magical", adjective stacks ("charming,
intimate, cozy"), "a cozy little spot" (name it or drop it), relative dates, and
any venue you did not check.

**Warmth comes from a specific detail, not from enthusiasm.** "the tiled facades
are worth the detour" does the work that "a wonderful evening awaits" cannot.

---

## 2. The annotated template

```
Plan — Friday 2026-08-14, Lisbon, ~€100 for two, mood: low-key      ← 1
Assuming: you start from Baixa, ~3h, home by midnight. Say if not.  ← 2

19:15  Meet at <name>, <street address>.                            ← 3
       Outside seating on a quiet street. €12 for two glasses.       ← 4
       Open until 00:00 Fri (checked 2026-07-28).                    ← 5

19:50  Walk 12 min east along <street> — the tiled facades are       ← 6
       worth the detour.

20:30  Dinner at <name>, <street address>.                           ← 7
       BOOK THIS — small room, fills by Wednesday.                    ← 8
       Kitchen closes 22:30. ~€58 for two with wine.
       Vegetarian: 4 mains (checked 2026-07-28).                      ← 9

22:30  <name>, <street address>. 8 min walk, open until 01:00.
       Optional — drop it if the evening has done its work.           ← 10

If it rains        swap the walk for <indoor thing>, 4 min away.      ← 11
If it runs long    drop the last stop. Last metro <station> 01:00.    ← 12
You handle         book dinner today, ask for the window table.       ← 13
                   You pay dinner, they get the first round.
Unverified         <name> — call <phone> to confirm Sunday hours.     ← 14

Why this and not something else: one anchor, two walks, 28 minutes    ← 15
of slack before the booking. It survives a slow kitchen.

Cheaper: skip the restaurant, eat at <place> (~€30), spend the        ← 16
walk time at <place> instead.
```

1. Date, city, budget, party size, mood. The header answers "is this my plan?"
2. Assumptions, only if you made any. Numbered if more than two.
3. Time, verb, name, address. Always this order.
4. What it is actually like, in one clause. This is the line that makes it a plan.
5. Hours **for that weekday**, with the check date.
6. The bridge is a stop, not dead time. Give it a reason.
7. The anchor.
8. Booking instruction in caps, with the lead time. `plan.py` warns without it.
9. The constraint, addressed by name. Silence here is the constraint failing.
10. The close is explicitly optional. Say so.
11–12. The fallback block. Both are required; `plan.py` makes a missing rain plan
    an ERROR for any outdoor stop.
13. The boring decisions, settled now.
14. Anything unverified, with the phone number. Never omit this block silently.
15. The tradeoff. One sentence.
16. One alternative.

---

## 3. The tradeoff line

Every plan states why *this* plan. It is the difference between a plan and a
search result. Eight worked examples:

- "One anchor and 28 minutes of slack, so a slow kitchen does not cost you the
  last stop."
- "Everything is inside six walkable blocks, so nothing depends on transport."
- "The expensive part is the dinner and nothing else, which is where the money
  shows."
- "Two stops instead of three, because you said you were tired on Thursday."
- "The museum is first because it closes at 18:00; the rest of the evening has no
  deadline."
- "Both venues take walk-ins, so a late start costs nothing."
- "It ends at a metro station, so neither of you is negotiating a taxi at 01:00."
- "Nothing here needs booking, which is the tradeoff for a Tuesday decided at
  16:00."

**Bad tradeoff lines:** "It has a great mix of food and culture!" (no tradeoff),
"This will be a lovely evening" (not a tradeoff), silence (the user cannot tell
what you optimised).

---

## 4. The alternative

One line, one alternative, for a different mood or budget. Not three — three
options is the work handed back to the user.

```
Cheaper:  skip the restaurant, eat at <place> (~€30), longer walk instead.
Livelier: swap the wine bar for <place> — louder, but there is music Friday.
Shorter:  dinner only, 20:30–22:00, home by 22:30.
```

---

## 5. Six worked plans

All venues fictional and illustrative. Timings satisfy
`references/plan-craft.md`: ≥15 min slack between stops, ≥25 before a booking.

### 5.1 First date, small budget

```
Plan — Thursday 2026-08-20, Porto, ~€40 for two, mood: low-key
First date, so: public places, separate arrivals, a clear end time.

18:45  Meet at Café Vinte, Rua das Flores 88.
       Small, bright, easy to talk in. Coffee and pastry ~€9 for two.
       Open until 20:00 Thu (checked 2026-08-13).

19:20  Walk 10 min down to the river along Rua de São João.
       Downhill the whole way, so it is an easy walk in either direction.

19:45  Adega do Cais, Rua da Ribeira 12. No booking, walk-ins only.
       Standing room, small plates ~€24 for two with a glass each.
       Open until 23:00 Thu (checked 2026-08-13).

If it rains        stay at Café Vinte and skip the river; Adega is 3 min
                   from a covered arcade at Rua Mouzinho.
If it goes well    Praça da Ribeira is 2 min further and open air.
If it does not     Café Vinte to Adega is a natural end point at 20:30.
You handle         nothing to book. Split the bill, or offer and mean it.
                   Metro from São Bento runs until 01:00.

Why this and not something else: two stops, no booking, and each one is
leavable. About €40 with tips, and neither of you is committed past an hour.

Livelier: swap Adega for Bar Ponte (Rua da Alfândega 5) — louder, music
from 21:00, about €10 more.
```

### 5.2 Long-term couple, milestone anniversary

```
Plan — Saturday 2026-09-12, Lisbon, ~€180 for two, mood: celebratory

19:00  Rooftop at Hotel Marés, Rua do Século 40. Book the terrace.
       Sunset is 19:44 (2026-09-12). Two glasses ~€26.
       Open until 01:00 Sat (checked 2026-09-05).

20:15  Walk 9 min through Bairro Alto to dinner.

20:45  Taberna Setenta, Travessa do Norte 7. BOOK NOW — one seating
       Saturdays, fills three weeks out. Tasting menu €120 for two.
       Kitchen closes 23:00. Vegetarian menu on request when booking
       (checked 2026-09-05).

23:10  Optional: Miradouro de Santa Catarina, 6 min walk, open air,
       free. Quiet after 23:00.

If it rains        the Marés terrace has a covered half — say so when
                   booking. Skip the miradouro.
If it runs long    the miradouro is the drop.
You handle         book Taberna today and mention the anniversary; they
                   do a small thing for it. You pay dinner.
                   Taxi home from Rua do Século, ~€8.

Why this and not something else: one booking, not two, and the sunset is
timed rather than hoped for. The miradouro is free and cuttable, and it
sits 25 minutes after a two-hour dinner ends, so a long dinner cannot
break the plan.

Quieter: skip the rooftop, book Taberna at 20:00, and walk after.
```

### 5.3 Rainy weeknight

```
Plan — Wednesday 2026-11-05, Lisbon, ~€60 for two, mood: restorative
Rain forecast all evening, so nothing here is outdoors.

19:00  Livraria Sete, Rua Nova 22. Bookshop with a back café.
       Two hours is normal here; nobody hurries you. ~€14 for two.
       Open until 22:00 Wed (checked 2026-11-01).

20:15  Covered arcade the whole way — 5 min, no umbrella needed.

20:35  Cantina Rossi, Rua Nova 4. Walk-ins Wed. Pasta and a glass each
       ~€40. Kitchen closes 22:30 (checked 2026-11-01).

If it clears       Jardim do Torel is 8 min away and worth it.
If it runs long    nothing to drop; both places are on one street.
You handle         nothing to book. Umbrella anyway.
                   Metro Avenida until 01:00.

Why this and not something else: both stops are on the same covered
street, so the weather cannot change the plan. About €60 with tips. Two
stops on a weeknight, home by 22:30.

Livelier: Bar Meia (Rua Nova 30, same street) has music from 21:30.
```

### 5.4 Cultured Sunday, Monday-closure trap avoided

```
Plan — Sunday 2026-08-16, Madrid, ~€70 for two, mood: cultured
Deliberately Sunday: Museo Pardo closes Mondays, and Sunday entry after
17:00 is free (checked 2026-08-10).

17:00  Museo Pardo, Calle Alcalá 210. Free Sun 17:00–19:00.
       LAST ENTRY 18:30 — arrive by 17:15 to have real time.
       Two hours is enough for the second floor only; do not try it all.

19:00  Walk 12 min through Retiro's north gate. Open until 22:00 Aug.

19:30  Bodega Once, Calle Prado 11. No booking Sundays.
       Sherry and small plates ~€45 for two.
       Kitchen closes 23:00 (checked 2026-08-10).

If it rains        the Retiro walk becomes a 6 min taxi (~€7).
If the museum is   Sunday free entry queues; if it is over 20 min, skip
   busy            to Bodega early and go back another day.
You handle         nothing to book. Bring ID for the free entry.
                   Metro Retiro until 01:30.

Why this and not something else: Sunday free entry and a walk through a
park that is open late, rather than a Monday when the museum is shut.
The queue is the only real risk and there is an escape from it.

Cheaper: the museum is already free — swap Bodega for Mercado Prado
(~€22 for two).
```

### 5.5 Celebratory dinner needing a booking

```
Plan — Friday 2026-10-02, Lisbon, ~€140 for four, mood: celebratory
Four people, so the booking is the whole plan.

20:00  Casa Duarte, Rua Sul 15. BOOK NOW for four — they hold one large
       table and it goes a week out. Say it is a birthday.
       Set menu €96 for four, wine ~€28, plus tip. Kitchen closes 23:00.
       One vegetarian main, confirmed for four (checked 2026-09-25).

22:30  Optional: Bar Onze, 4 min walk, no booking, open until 02:00.

If someone is late they will seat three and add the fourth; tell them
                   when booking.
If it rains        both are indoors; the 4 min walk is arcaded.
You handle         book today. Decide the bill split BEFORE the night —
                   four people and one bill is where evenings sour.
                   Metro Baixa until 01:00; two are cycling.

Why this and not something else: one booking, one bill decision made in
advance, and a second stop that nobody has to attend. With four people,
the failure mode is coordination, not the venue.

Cheaper: Casa Duarte's à la carte is about €70 for four if you skip the
set menu.
```

### 5.6 Repair mood

```
Plan — Tuesday 2026-08-11, Lisbon, ~€20 for two, mood: repair
A conversation, not an evening out. Quiet, leavable, no third parties.

18:30  Jardim do Príncipe, entrance on Rua Alta. Benches on the west
       side are away from the path. Free, open until 21:00 Aug
       (checked 2026-08-06).

19:35  Café Norte, Rua Alta 3, 4 min walk. Quiet on Tuesdays, tables
       far apart. Tea or coffee ~€8 for two.
       Open until 22:00 Tue (checked 2026-08-06).

If it rains        go straight to Café Norte; the garden is the cuttable
                   part.
If it ends early   Rua Alta runs straight to the metro. Either of you can
                   leave without it being a scene.
You handle         nothing to book. No alcohol on purpose.

Why this and not something else: two quiet places, four minutes apart,
with an obvious exit from both. Nothing here is a gesture, and nothing
here requires either of you to perform.

A plan cannot resolve the conversation, and it should not try to. It can
make the conversation possible: quiet, private, and easy to leave.
```

---

## 6. A bad plan, diagnosed

```
✨ Your Perfect Lisbon Date Night! ✨

Start your magical evening with cocktails at a trendy rooftop bar with
stunning views! Then head to a charming, intimate little spot for dinner
— the food is amazing. Afterwards, take a romantic stroll along the
river before finishing at a cozy wine bar for a nightcap. An
unforgettable evening awaits!
```

1. **Emoji header.** Nobody executes a plan that opens with sparkles.
2. **No venue names.** "a trendy rooftop bar" is a search query.
3. **No addresses.** Four unnamed places in an unnamed part of the city.
4. **No times.** The whole plan is unschedulable.
5. **No hours.** Nothing was verified, and it does not admit that.
6. **Four stops.** `plan.py` blocks this — a packed plan cannot absorb a delay.
7. **No costs.** The budget cannot be checked.
8. **No rain plan** for an outdoor stroll. ERROR in `plan.py`.
9. **Adjective stacking**: magical, trendy, stunning, charming, intimate, amazing,
   romantic, cozy, unforgettable. Nine adjectives, zero facts.
10. **No tradeoff, no alternative.** Nothing to choose between.
11. **Could be any city.** Which means it is not a plan.

---

## 7. Presenting it

One line before the plan, then the plan:

> Friday in Lisbon, low-key, about €100. One booking — dinner, today.

Do not narrate your research. Do not list what you rejected. Do not apologise for
what is unverified — say it in the unverified block and give the phone number.

**The approval ask is a real decision, not a formality.** Show:

- the plan as above
- the total, and what is not included
- exactly what needs booking, by whom, by when
- anything unverified
- the exact text of any message to the other person

Then ask. `plan.py approve` refuses without `--approved` and refuses if `check`
found an ERROR; `--force` (only when the user asks) passes every ERROR except
VERIFY001, because Gate 2 has no override. Editing afterwards revokes approval — it covers **that
plan, once.**

---

## 8. Variants

**A whole day.** Same rules, but three blocks (morning, afternoon, evening) with
an explicit gap between them, and one anchor per block at most. State when the day
could end early.

**Two cities.** The travel leg is a stop with its own verification: the actual
train, the actual time, booked or not.

**A hard end time.** Put it in the header, work backwards from it, and mark the
stop that gets dropped first.

**Forwardable version.** Three lines the user can send to the other person:

```
Friday 19:15, Bar A on Rua X — then dinner at 20:30 nearby. Home by
midnight. I booked dinner.
```

No prices in the forwardable version. The other person does not need the budget.

---

## 9. Checklist

- [ ] Every stop has a time, a name, and a street address
- [ ] Every venue has hours for that weekday plus a check date
- [ ] Two or three stops, never four
- [ ] Every cost stated, and a total inside the budget
- [ ] Rain fallback for every outdoor stop
- [ ] Return trip named with its last service
- [ ] Who books, who pays, how each gets home
- [ ] Unverified block present if anything is unverified
- [ ] One tradeoff line, one alternative
- [ ] No emoji, no adjective stacks, no relative dates
