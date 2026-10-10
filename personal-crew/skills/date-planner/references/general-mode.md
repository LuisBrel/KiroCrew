# General mode — Mode H

This file owns planning for friends, family, groups, visitors, colleagues, and
solo days. It is loaded whenever the request is not romantic. Same engine, same
verification, same timing arithmetic — different register and different logistics.

Drop the romantic framing **entirely**. No intimacy optimisation, no "just the two
of you", no atmosphere-over-practicality tradeoffs.

---

## 1. What changes and what does not

| Stays identical | Changes |
|---|---|
| Gate 2 verification — every venue, every time | The register: practical, not intimate |
| The timing arithmetic and the slack floors | Group logistics dominate the plan |
| The budget model, tips and transit | Who pays becomes a coordination problem |
| Two-to-three stops, one anchor | The anchor is often booking capacity, not quality |
| The fallback block | Add a "if someone drops out" line |
| `plan.py check` and Gate 4 | `partner.md` becomes a per-group preferences file |

The single biggest difference: **in romantic mode the risk is the venue; in general
mode the risk is the people.** A romantic plan fails because the restaurant was
loud. A group plan fails because two people arrived 40 minutes apart and one had to
leave at 21:00.

---

## 2. Triggering general mode

Use it when the request names: friends, a friend, family, parents, siblings, kids,
a group, colleagues, a work dinner, a visitor, "showing someone around", or a solo
day. Also when no relationship is implied at all ("what should I do Saturday").

**When it is ambiguous, ask.** Guessing romantic when they meant friends is an
awkward miss in a way the reverse is not.

> Is this a date, or something with friends? It changes the shape.

One line, then proceed. Do not interrogate.

---

## 3. Group logistics — the part that actually differs

Seven things that are always true of groups, and what each one means for the plan:

1. **Someone will be late.** → The first stop must tolerate a rolling arrival: no
   timed entry, no booking that gets released, no venue that seats only when the
   party is complete. Tell the booking that some will arrive later.
2. **Someone does not drink.** → The venue must have something worth ordering that
   is not alcohol, and the plan must not make drinking the activity.
3. **Someone has to leave at a fixed time.** → Name it in the plan, and put the
   thing they most want to be present for before it. Build the exit so leaving
   early is not an event.
4. **The booking needs a number.** → Group size is a hard constraint, not a
   preference. Many good places cannot seat six. Verify the maximum table size.
5. **The bill needs splitting.** → Decide the method before the night. Ask whether
   the venue splits cards; many do not, and that is a 20-minute problem at 23:00.
6. **One person picked, everyone else is a guest.** → The picker carries the
   responsibility for the choice. Give them the tradeoff line so they can defend it.
7. **Nobody knows the plan except the organiser.** → Produce a forwardable version:
   meeting point, time, and address, in three lines
   (`references/output-format.md` §8).

---

## 4. Group size bands

| Size | Stops | Booking | Venue type | Coordination overhead |
|---|---|---|---|---|
| 2 | 2–3 | easy | anything | none |
| 3–4 | 2–3 | usually fine | most places seat four | low — one message thread |
| 5–8 | **2** | **required**, and verify the table size | places with large tables, or book a section | high — assume one drops out |
| 9+ | **1–2** | required, often a deposit, sometimes a set menu | function room, long table, or a place with capacity | very high — nominate a second organiser |

Above four people, **cut a stop.** Moving eight people between venues takes 25
minutes, not 8, and it is where groups fragment.

---

## 5. By audience

### Friends
Goal: easy time together, low production. Register: casual. Dominant constraints:
schedules and money asymmetry. Avoid: anything requiring a reservation weeks out
for a plan made on Tuesday. Outline: one anchor everyone opted into, one cheap
thing before, and an explicit "we could keep going" close.

### Family visiting
Goal: they see something of your life, not just your city's landmarks. Register:
warm, practical. Dominant constraints: energy levels and meal timing — most
visitors want to eat earlier than you do. Avoid: a full day with no return-to-base
gap. Outline: one thing in the morning, a long lunch, a rest, then something
optional in the evening.

### Parents specifically
Goal: comfort and being able to talk. Dominant constraints: noise, seating,
walking distance, and an earlier evening than you would plan. Avoid: standing-only
venues, sharing plates if they dislike it, and a 25-minute walk described as
"just around the corner". Outline: a booked table at a reasonable hour, one short
walk, and somewhere to sit at the end. **Verify the walking distances honestly.**

### Showing someone your city
Goal: they see why you like it. Register: enthusiastic but specific. Avoid: the
top-five list they already read. Outline: one thing that is genuinely yours (the
bakery, the route, the viewpoint you actually go to), one thing that is famous and
worth it, and one meal that is not touristic. Say which is which.

### A solo day
This is not a lesser plan. Goal: something you would not do by default. Dominant
constraint: the drift into errands. Outline: one anchor with a time — a screening,
a market, an exhibition, a swim — and one thing to do afterwards that requires no
decision. Six ideas: a matinee alone; a long route walked deliberately; a
restaurant lunch at the bar; an exhibition on its last week; a library afternoon
with one thing to finish; a train to a nearby town with a return time chosen in
advance.

### A day with young children
Goal: everyone gets home without a crisis. See §6 — it is the most constrained
plan this desk produces.

### A work dinner
Goal: nothing goes wrong. Register: neutral. Dominant constraints: dietary
coverage, noise (people need to hear each other), and a defensible cost. Avoid:
anywhere hard to book, anywhere loud, anything with a minimum spend, and anything
alcohol-forward. Outline: one booked table, quiet room, broad menu, and a clear
end. **Do not plan a second stop for a work dinner** unless someone asks.

### Colleagues, informal
Goal: sociable without being an event. Constraints: some will not drink, some will
leave after one, and someone will bring a partner. Outline: one venue that
tolerates people arriving and leaving continuously. This is the one case where a
single stop is the right answer.

### A mixed group who do not know each other
Goal: conversation across the group, not two conversations. Dominant constraint:
seating geometry — a long table works, a row of bar stools does not. Avoid:
activities that split into pairs. Outline: one seated venue, a round table if
possible, and something in the room to talk about.

---

## 6. Children — the ten-item checklist

1. **Nap window** — verify it, plan around it, and treat it as a hard constraint.
2. **Food timing** — earlier than adults, and not dependent on a kitchen opening.
3. **Pram access** — steps, cobbles, lifts, and the width of the venue's door.
4. **Toilets, with a changing surface** — verify, do not assume.
5. **Noise tolerance in both directions** — the venue's tolerance of the child, and
   the child's tolerance of the venue.
6. **Total distance** — halve whatever you would plan for adults.
7. **A plan that survives being abandoned** — no non-refundable timed entry.
8. **Somewhere to sit that is not a restaurant**, mid-plan.
9. **Shade, or shelter** — an outdoor plan with neither fails in both weathers.
10. **The exit** — how you get home fast if it goes wrong, at any point.

A plan for a day with a small child has **one** anchor and nothing else scheduled.

---

## 7. Accessibility as a first-class constraint

When anyone in the group has a mobility, sensory, or dietary need, these eight are
**verified**, not assumed (`references/verification.md`):

1. Step-free entry — and whether the accessible entrance is the same entrance.
2. Step-free route to the table, the toilet, and the bar.
3. An accessible toilet, and whether it is locked or needs a key.
4. Table height and whether a wheelchair fits, rather than "we're accessible".
5. Noise level and whether there is a quieter room — for hearing aids and for
   sensory sensitivity.
6. Lighting, for lip-reading.
7. The specific dietary provision, by name, and whether it is a real dish or an
   afterthought. "We can do something" is not verified.
8. The distance from the nearest step-free transport, measured, not estimated.

"Accessible" on a website is a claim, not a fact. Call. And **ask the person what
they need** rather than deciding for them — they know their own requirements, and a
plan built on your guess about them is worse than a plan built on their answer.

---

## 8. The solo day, expanded

The failure mode is that it becomes errands. The fix is one thing with a time
attached, because a fixed time is what makes it a plan rather than an intention.
Anchor first, then one undemanding thing after. Nothing else.

---

## 9. Output differences

Add three lines to the standard format:

```
Meeting point      exact: the north entrance, not "outside the station"
Tell everyone      the forwardable three-line version, below
If someone drops   the booking is for six; four still works at the same table
```

And make the meeting point **precise**. "At the station" is where group plans lose
twenty minutes. Name the entrance, the corner, or the landmark.

---

## 10. What partner.md becomes

A preferences file per group or per person, with the same rules
(`references/partner-memory.md`, `references/ethics.md` §5):

```markdown
## Group: Thursday crowd
- 5 people, one does not drink, Ana leaves by 22:00
- long tables work, bar stools do not
- already used: Casa Duarte (twice), Bar Onze

## Parents
- earlier evenings, quiet rooms, short walks
- Dad does not eat fish
- 2026-05-12  the garden lunch worked; the walk after was too long
```

Same privacy test: would these people be fine reading this? Record what helps
planning, nothing else.
