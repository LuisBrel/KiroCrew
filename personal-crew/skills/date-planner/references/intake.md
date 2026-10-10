# Intake — Mode A and Gate 1

This file owns getting the six inputs a plan needs without interrogating the
user: the exact question to ask, the default to assume when they do not answer,
and the `plan.py new` command that records it. It is loaded first in every run,
before ideation, and again whenever the user changes the date, the budget, or who
the plan is for. Gate 1 is satisfied when all six inputs are either answered or
written down as a stated assumption the user can correct in one word.

---

## 1. The rule: read state, then ask once

Order of operations, every time, no exceptions:

1. **Read `state/partner.md`.** Likes, avoid, constraints, hard end time, pacing.
2. **Read `state/history.jsonl`.** City, past moods, `spent` figures, venues
   already used, anything flagged `never_again`.
3. **Fill in every one of the six inputs** from those two files plus the user's
   own words.
4. **Ask ONE message** covering only what is still genuinely unknown, with your
   best guess pre-filled as a default.
5. **Proceed in the same turn.** Do not wait for a reply. Section 5.

If `state/` does not exist yet, run `python scripts/plan.py init` first — it
creates `plans/`, `history.jsonl`, `ideas.jsonl`, and a `partner.md` stub.

**Why one message and not six.** Six questions in a row moves the work back onto
the user, who came here to avoid doing it. It also reads as a form, and a form
gets a one-word answer that resolves nothing. One message with defaults gets
"yes" or "make it Thursday" — both of which are complete answers.

**The named failure you are about to commit:** asking a question whose answer is
already in `state/partner.md`. It is the single most common intake error, it
makes the file look unread, and it is entirely avoidable by doing step 1.

WRONG — the interrogation:
```
Happy to help plan something. A few questions first:
1. What city are you in?
2. What date were you thinking?
3. What's your budget?
4. What kind of mood are you going for?
5. Any dietary restrictions or accessibility needs?
6. Who is this for, and how long have you been together?
```
Diagnosis: six questions, zero defaults, and questions 1, 5 and 6 are answered in
`partner.md`, which was not read. The user now has more work than before they
asked.

RIGHT — one message, defaults pre-filled, one question mark:
```
Assuming Lisbon, Friday 2026-07-31, 19:00-23:30, about EUR 90 for two including
transport, low-key, vegetarian (from my notes). Say if any of that is off,
otherwise I'll plan it now. Anything to avoid this week, or a time you need to be
home by?
```
Diagnosis of what makes it right: every input has a value, the values came from
state, the only question is the one thing that changes week to week, and the user
can reply "yes".

---

## 2. The six inputs

Each subsection gives: what it is, what breaks without it, the exact question,
the default, and how to read a vague answer.

### 2.1 City / area, and where they are starting from

**What it is.** The city, the neighbourhood or area to stay inside, and the
address or station they leave from. Three separate values: `--city`, `--area`,
`--start-from`.

**What breaks.** `META002` is an **ERROR** — a plan with no city cannot pass
Gate 3 at all, because nothing in it can be verified. Missing `--start-from`
breaks the first travel leg, which is the leg most often silently set to 0.

**Exact question.** `Still <city>, starting from <area>?`

**Default.** The `city` of the most recent record in `state/history.jsonl`. If
history is empty, the city named anywhere in the user's message. If neither
exists, **this is the one input you may not default** — ask and wait. Everything
else in this section can be assumed; the city cannot.

**Vague answers.** "Somewhere in town" → use the area of the last plan. "Near me"
→ ask for a station or a street, once, because a 40-minute cross-town leg is a
different evening. "Anywhere" → keep every stop within a 15-minute walk of the
anchor and say so in the assumption line.

### 2.2 Date and time window

**What it is.** One ISO date (`2026-07-31`), a start time, and a hard end time.
`--date`, plus `--hard-end` for the end.

**What breaks.** Day of week decides closures, kitchen hours, and queues. Getting
the week wrong means every hours check was made for the wrong day —
`META003` fires when the resolved date is in the past, which is the usual symptom
of a relative date resolved against the wrong week. `plan.py` rejects "Friday" and
"next weekend" outright and exits 2.

**Exact question.** `Friday 2026-07-31, 19:00 to about 23:30?` — always name the
weekday **and** the ISO date together, so an off-by-one-week error is visible.

**Defaults.**

| Situation | Start | `--hard-end` |
|---|---|---|
| Weeknight (Mon–Thu) | 19:00 | 23:00 |
| Friday or Saturday | 19:30 | 00:30 |
| Sunday | 18:30 | 22:30 |
| Daytime request | 11:00 | 15:00 |
| No day named at all | the next Friday | 00:30 |

`--hard-end 00:30` is handled correctly by the checker: a value earlier than the
first arrival is read as after midnight.

**Vague answers.** "This weekend" → pick Saturday, name the ISO date, and offer
Friday as the one-word correction. "Sometime next month" → for a book-ahead
occasion, say you need the date today and why (Section 3, version C). "Tonight"
→ resolve to today's ISO date and check the current time against a 19:00 start
before assuming it.

### 2.3 Budget

**What it is.** A total number, for a stated number of people, and whether travel
is inside it. `--budget`, `--party`, `--transit-cost`, `--currency`.

**What breaks.** `MONEY002` WARN when there is no budget, and a WARN blocks Gate 3
until the reason is written down. Worse: a budget that ignores the tail is not a
budget — the checker adds **10%** tips on `dinner`, `lunch`, `drinks`, `coffee`
and `dessert` stops plus `transit_cost`, so an estimate that fit at intake fails
at check time. `MONEY001` warns above the budget and errors above **budget +
10%**.

**Exact question.** `About EUR 90 for two, travel included?`

**Default, in priority order.**

1. What the user said.
2. The median `spent` across the last 5 records in `state/history.jsonl` whose
   `outcome` is not `cancelled`. (`plan.py recall` does not print `spent`; read
   the file.)
3. The table below.

| Situation | Default total for two, travel included |
|---|---|
| First date | EUR 40 |
| Early dating, weeknight | EUR 70 |
| Early dating, weekend | EUR 90 |
| Established, ordinary evening | EUR 90 |
| Long-term, ordinary evening | EUR 80 |
| Anniversary / celebration | EUR 160 |
| Repair or reconnecting | EUR 60 |
| Daytime, coffee-and-walk | EUR 25 |
| Long-distance, per person | EUR 20 |

Scale to the local currency and set `--currency` explicitly whenever the city is
outside the euro area; the script's default is `EUR` and it will silently label a
London plan in euros otherwise.

**`--transit-cost` default:** `6` for a return trip by metro or bus for two, `20`
if a taxi home is likely because the plan ends after the last service, `0` if both
people walk both ways. Never leave it at 0 by accident.

**`--no-tips`:** leave tips on unless the user says tipping is not expected where
they are. The 10% moves the estimate up, which is the safe direction.

**Vague answers.** "Not too expensive" → the stage default, minus 25%, stated.
"Money's no object" → still write a number; use the celebration figure and say
the plan can go higher on request. "Cheap" → the daytime figure, and read
`references/budget.md` on cheap ideas that are not actually cheap.

### 2.4 Mood

**What it is.** One of ten values `plan.py` accepts: `low-key`, `romantic`,
`adventurous`, `cultured`, `playful`, `celebratory`, `restorative`,
`long-distance`, `repair`, `general`. Anything else exits 2 on `new` and fires
`META001` on `check`.

**What breaks.** Mood governs structure, not just venue: stop count and slack
come from it. `references/plan-craft.md` section 5 has the per-mood stop count and
slack figures; `references/moods.md` has the definitions and what each one fails
at.

**Exact question.** Do not ask an open question about mood. Offer one:
`Low-key, or do you want this to feel like an occasion?`

**Default.** `low-key`. It is the mood with the widest tolerance — 2–3 stops,
15–25 minutes of slack, nothing with a queue or a dress code — so it is the least
wrong guess. Use `general` for anything in `references/general-mode.md`.

**Reading their words.**

| They said | Mood |
|---|---|
| "chill", "easy", "nothing fancy", "just hang out" | `low-key` |
| "special", "surprise them", "just the two of us" | `romantic` |
| "something different", "we always do the same thing" | `adventurous` |
| "exhibition", "museum", "something to talk about" | `cultured` |
| "fun", "silly", "a laugh" | `playful` |
| "anniversary", "birthday", "promotion", "celebrate" | `celebratory` |
| "we're both exhausted", "low effort", "recover" | `restorative` |
| "she's in another city", "over video" | `long-distance` |
| "we had a fight", "I need to apologise", "things are tense" | `repair` |
| friends, family, colleagues, kids, a solo day | `general` |

If two apply, pick the one with the **fewer** stops. Over-planning is the failure
mode that cannot be recovered from on the night.

### 2.5 Constraints

**What it is.** Zero or more short tokens, one per `--constraint` flag. Full
handling in Section 6, including the eight categories and the exact recording
format.

**What breaks.** `META004` WARN when a recorded constraint is not addressed by any
stop — which is the constraint failing silently at the table.

**Exact question.** One question surfaces most of them:
`Anything to avoid — food, access, alcohol, or a time you need to be home by?`

**Default.** Everything under `## Constraints` in `state/partner.md`, carried
forward verbatim. If that section is still the stub text, assume none and say so
in the assumption line so the user notices the gap.

**Vague answers.** "She doesn't eat much meat" → record `vegetarian` and confirm
in the assumption line; the cost of being wrong is one extra vegetarian main on
the menu. "He's a bit fussy" → not a constraint, do not record it; ask nothing
further. "Allergic to nuts" → record `nut-allergy` and treat it as medical, not a
preference. Never ask how severe an allergy is — plan as if it is severe.

### 2.6 Who this is for, and the relationship stage

**What it is.** Who is coming (`--party`), which of the six stages in Section 7
applies, and the occasion label (`--occasion`).

**What breaks.** Stage sets stop count, who pays, whether an exit is planned, and
how much shared history the plan may reference. A first date and a twelfth
anniversary have opposite rules, and guessing romantic when they meant friends is
a bad miss.

**Exact question.** `Is this for <name>, or someone else?` — and if no
relationship is implied anywhere: `Is this a date, or friends/family?`

**Default.** The person in `state/partner.md`, at the stage implied by the most
recent history record. If `partner.md` is still a stub and no relationship is
named, ask — do not default to romantic.

**`--occasion` values.** The script does not validate this field, so keep to this
closed list or `recall` stops grouping: `first-date`, `early-dating`,
`anniversary`, `birthday`, `celebration`, `apology`, `reconnection`,
`long-distance`, `just-because`, `visiting`, `general`.

**Vague answers.** "For us" → the stage from history. "For a friend" → general
mode. "Someone I met last week" → `first-date` and Section 8 applies in full.

---

## 3. The single intake message

**Format, exactly.**

1. Under **60 words**.
2. Every one of the six inputs carries a value, or is omitted because it is
   already settled.
3. Weekday **and** ISO date, together.
4. Exactly **one** question mark, on the thing that changes week to week.
5. Ends with a signal that you are proceeding: `otherwise I'll plan it now`.
6. No greeting, no "great question", no enthusiasm, no bulleted list.

### Version A — "plan a date"

```
Assuming Lisbon, Friday 2026-07-31, 19:00-23:30, about EUR 90 for two including
transport, low-key, vegetarian (from my notes). Say if any of that is off,
otherwise I'll plan it now. Anything to avoid this week, or a time you need to be
home by?
```
50 words. Everything defaulted, sources named ("from my notes"), one question.

### Version B — "date ideas in Porto Friday"

```
Porto, Friday 2026-07-31. Assuming evening from 19:30, about EUR 80 for two
including transport, low-key, starting from the centre, home by 00:30. Anything
to avoid - food, access, alcohol, or a time you need to be back?
```
44 words. City and day were given, so they are restated rather than asked. Note
the ISO date is added to "Friday" — the user gave a weekday and that is the
off-by-one-week risk.

### Version C — "it is our anniversary next month"

```
Anniversary - my notes say 2026-09-12, a Saturday. Assuming Lisbon, celebratory,
dinner-anchored, about EUR 160 for two including transport, no hard end. That
needs booking well ahead, so I need the date confirmed before I check anything:
is 2026-09-12 right?
```
41 words. The occasion changes the shape of the message: a book-ahead night is
the one case where you say why you need the answer now, because verification
effort spent on the wrong Saturday is wasted twice.

### Three ways to get this wrong

WRONG:
```
That sounds lovely! I'd love to help you plan the perfect anniversary. To make
this truly special, could you tell me a bit more about what you both enjoy?
```
Diagnosis: no input has a value, "what you both enjoy" is what `partner.md` is
for, and "lovely"/"perfect"/"truly special" is the tone SKILL.md bans.

WRONG:
```
Lisbon, this Friday, ~EUR 90, low-key. Sound good?
```
Diagnosis: "this Friday" has no ISO date and no weekday cross-check, so an
off-by-one-week error is invisible until the museum turns out to be shut. It also
drops the constraint and the party size.

WRONG:
```
Assuming Lisbon, Friday 2026-07-31, EUR 90 for two, low-key. What's her
situation with food, and does she have any mobility issues or anything I should
know about her?
```
Diagnosis: the constraint question turned into an inquiry about a third party's
body. Ask what the plan needs — "anything to avoid, food or access" — and nothing
else. See `references/ethics.md`.

---

## 4. What not to ask

| Do not ask | Because | Do this instead |
|---|---|---|
| The city, when history has one | It is in `state/history.jsonl` | Default to it, state it |
| Their dietary constraints, when `partner.md` lists them | Already recorded | Carry them forward verbatim |
| Opening hours, prices, whether a place is still open | You verify these yourself in Mode C | `references/verification.md` |
| Travel time between two places | Same — you check it | `references/verification.md` section 6 |
| Anything about the other person's job, health, finances, family, or past | Not needed to plan, and Gate 5 forbids building a profile | Use only what the user volunteered |
| Whether they have looked the other person up | It invites the behaviour | Never research them at all |
| How severe an allergy is | Plan as if severe; the question is intrusive and the answer changes nothing | Record it and confirm at the venue |
| What went wrong in the argument (`repair` mood) | Not planning information | Ask only what the plan needs: how long, how public, how leavable |
| A question you asked in this same conversation | It reads as not listening | Re-read the transcript |

**Never research the other person.** No social media, no employer, no location, no
search on their name. Gate 5 has no override and it is not softened by the user
asking you to. `references/ethics.md` owns this rule; the intake consequence is
that every fact about them enters this skill through the user's own words or not
at all.

---

## 5. Proceeding under assumptions

**Stop asking and plan when:** you have a city, and every other input has a
default from Section 2. That is the normal case. Send the intake message and
start planning in the same turn.

**Wait for an answer only in these three cases:**

| Case | Why |
|---|---|
| No city, and none in `state/` | `META002` is an ERROR; nothing can be verified without it |
| A book-ahead occasion whose date is unresolved | Verification on the wrong date is wasted, and booking lead time is the constraint |
| A surprise, a public gesture, or anything irreversible | Gate 5 consent check. `references/ethics.md` |

Everything else is a default plus a correction line.

**The assumption block. Copy this shape, it goes at the very top of the plan,
above the timeline:**

```
Assuming   Lisbon, starting Baixa - Fri 2026-07-31, 19:00-23:30 - EUR 90 for two
           incl. transport - low-key - vegetarian - home by 23:30
Wrong?     Name the one that's off ("budget", "Thursday", "romantic") and I'll
           redo it.
```

The second line is the part that matters: it tells the user the correction is one
word, and it gives three examples of that word. A user who has to write a
paragraph to correct you will instead accept a plan they do not want.

WRONG:
```
Note: I've made some assumptions about your preferences and the details below,
so please review carefully and let me know if you'd like me to adjust anything.
```
Diagnosis: names no assumption. The user cannot correct what was not stated, and
"review carefully" moves the checking onto them.

WRONG — no block at all, straight into the timeline:
```
Plan - Friday, Lisbon, mood: low-key

19:15  Meet at <place>...
```
Diagnosis: the budget was guessed and never disclosed, which is exactly what Gate
1 forbids. The user finds out the assumption was wrong when they see the total.

RIGHT — the same guesses, disclosed and correctable:
```
Assuming   Lisbon, starting Baixa - Fri 2026-07-31, 19:00-23:30 - EUR 90 for two
           incl. transport - low-key - vegetarian - home by 23:30
Wrong?     Name the one that's off ("budget", "Thursday", "romantic") and I'll
           redo it.

Plan - Friday 2026-07-31, Lisbon, ~EUR 90 for two, mood: low-key
19:15  ...
```

**When a correction arrives.** Change the plan, not the assumption block — the
block always shows what the plan currently assumes. If the corrected input is the
date, the city, or a constraint, **every verification is void** and Mode C runs
again from scratch: different weekday, different hours. Say that in one line
rather than re-presenting stale checks.

---

## 6. Constraints: the eight categories and the META004 trap

### The eight categories

| # | Category | Example tokens | Where it goes |
|---|---|---|---|
| 1 | Dietary | `vegetarian`, `vegan`, `pescatarian`, `halal`, `kosher` | `--constraint` |
| 2 | Allergy (medical) | `nut-allergy`, `shellfish-allergy`, `gluten-free` | `--constraint` |
| 3 | Accessibility | `step-free`, `wheelchair`, `pram` | `--constraint` |
| 4 | Alcohol | `no-alcohol` | `--constraint` |
| 5 | Sensory | `quiet-room`, `hearing` | `--constraint` |
| 6 | Dependents | `kids-ok`, `dog-ok` | `--constraint` |
| 7 | Hard end time | a curfew, a babysitter, an early start, the last train | **`--hard-end HH:MM`** |
| 8 | Transport | no car, transit only, no long walks | **`--start-from`** plus `travel_mode` on each stop |

**One question surfaces categories 1, 2, 3, 4 and 7:**

```
Anything to avoid - food, access, alcohol, or a time you need to be home by?
```

Ask that. Do not ask about categories 5, 6 and 8 unless the user or `partner.md`
raised them: a question about hearing or children reads as an assumption about
the other person.

### The recording rule

**A dietary or accessibility constraint must be addressed by a named stop.** Not
by a sentence at the bottom of the plan, not by "most places here have
vegetarian options" — by a specific venue whose `--note` records the specific
fact, verified. `META004` warns when it is not, and a WARN blocks Gate 3 until
the reason is written down. Fact 5 in `references/verification.md` section 2 is
the verification side of the same rule.

### The trap, stated mechanically

`META004` takes the constraint string, strips everything that is not a lowercase
letter, truncates to **12 characters**, and looks for that token inside the
stripped JSON of all stops. Three consequences you must design around:

**Trap 1 — a phrase never matches.** `--constraint "vegetarian, no nuts"` becomes
the token `vegetarianno`, which appears in no note ever written. Use one
`--constraint` flag per constraint.

WRONG: `--constraint "vegetarian, no nuts"`
RIGHT: `--constraint vegetarian --constraint nut-allergy`
Diagnosis: the first fires META004 permanently no matter how well the plan
handles both; the second is two tokens that two notes can satisfy.

**Trap 2 — a synonym in the note never matches.** The token must appear in the
stop, character for character after stripping.

WRONG: `--constraint gluten-free` with `--note "GF options available"`
RIGHT: `--constraint gluten-free` with `--note "gluten-free: dedicated fryer,
kitchen confirmed by phone 2026-07-28"`
Diagnosis: `glutenfree` is not in `gfoptionsavailable`. Echo the constraint's own
word first in the note, then the verified fact.

**Trap 3 — a negated constraint inverts.** `--constraint "no nuts"` yields
`nonuts`, and a note reading "nut-free kitchen confirmed" does not contain it.
Use the positive-form token from the table: `nut-allergy` with a note beginning
`nut-allergy:`.

**Trap 4 — categories 7 and 8 are not constraints.**
`--constraint "hard end 23:00"` yields the token `hardend`, which nothing will
ever satisfy, so it warns for the life of the plan while the actual hard end goes
unchecked. Hard end time goes in `--hard-end 23:00`, where `TIME005` enforces it.

### Note phrasing that satisfies META004

Copy the pattern `<token>: <verified fact>`.

| Constraint | `--note` on the stop that addresses it |
|---|---|
| `vegetarian` | `vegetarian: 4 mains on the current menu` |
| `vegan` | `vegan: 2 mains, confirmed 2026-07-28` |
| `gluten-free` | `gluten-free: dedicated fryer, kitchen confirmed by phone` |
| `nut-allergy` | `nut-allergy: kitchen confirmed no nuts, phone 2026-07-28` |
| `no-alcohol` | `no-alcohol: 6 non-alcoholic options on the list` |
| `step-free` | `step-free: level entrance on <street>, no threshold` |
| `wheelchair` | `wheelchair: level entry, accessible WC on the ground floor` |
| `quiet-room` | `quiet-room: back room, no music before 22:00` |
| `kids-ok` | `kids-ok: under-12s welcome until 21:00` |

Every one of these was checked against the matcher and passes.

---

## 7. Relationship stage and what it changes

Pick one of six. Nothing else about the plan is decided until this is.

| Stage | Stops | Who pays | Venue type | Exit planning | How much the plan may assume |
|---|---|---|---|---|---|
| **First date** | **2**, third only as an unplanned option | Each pays their own, or whoever invited offers and a split is fine | Public, busy, easy to leave; daytime or early evening; walk-in, not a booking that commits 3 hours | **Mandatory and explicit.** A stated end time and a way to leave after stop 1 | **Nothing.** No shared history, no inside references, no guessed preferences |
| **Early** (2–8 dates) | 2–3 | Alternate, or whoever proposed this one | One anchor, plus one small detail drawn from something they actually said | Soft: the last stop is leavable without it reading as a failure | Only what they have said directly to the user |
| **Established** (settled, 1+ years) | 2–3 | Shared, or whoever's turn it is | The anchor they would choose themselves | Not needed; state how it ends anyway | `partner.md` is current |
| **Long-term** (several years, sharing a household) | **2** | Joint money — the budget is household, not a gesture | Novelty over romance-signalling; the failure here is repetition, not effort | Not needed | Everything in `partner.md` and history — and run `plan.py recall` to avoid a venue used twice |
| **Long-distance** | 1–2 | Split by who travels; the traveller pays less | A shared start time in **both** timezones, or a synchronised experience; the anchor is the call, not a venue | The call has a stated end time | Timezone must be written as both local times, never one |
| **Reconnecting** (after a gap or a rough patch) | **2** | Whoever proposed, or split; do not make paying a gesture | Daylight, neutral, walk-out-able, no alcohol focus | **Explicit and no-fault** for both people | **Less** than `partner.md` says. Anything older than a year is re-confirmed, not asserted |

Stage-to-flag mapping:

| Stage | `--occasion` | `--mood` default | `--party` |
|---|---|---|---|
| First date | `first-date` | `low-key` | 2 |
| Early | `early-dating` | `low-key` | 2 |
| Established | `just-because` | `low-key` or `romantic` | 2 |
| Long-term | `anniversary` / `just-because` | `romantic` or `adventurous` | 2 |
| Long-distance | `long-distance` | `long-distance` | 2 |
| Reconnecting | `reconnection` / `apology` | `repair` | 2 |

Two stage rules that override the mood table in section 2.4:

- **Reconnecting and repair never carry a booking.** A reservation is a reason to
  stay in a conversation that should be leavable. `references/plan-craft.md`
  section 5 has the same rule with the timing figures.
- **First date never has three planned stops.** A third stop is offered on the
  night if both people want it. Planning it commits the other person to four
  hours before they have decided they want one.

---

## 8. First-date safety, as standard practice

State these plainly, as how a first meeting is normally arranged, for both
people. They are not a warning about anyone and must not be written as one.

The five, and where each lands in the plan:

| Practice | Where it goes |
|---|---|
| **A public place** — busy, staffed, easy to walk out of | Stop 1's venue choice; no private rooms, no anyone's flat |
| **Each person arrives and leaves under their own steam** | The `Home` line of the boring-decisions block. No offer of a lift either way on a first meeting |
| **A stated end time** | `--hard-end`, and one line in the plan: the evening ends at 22:30 |
| **Someone knows where they are going** | One line: tell a friend the venue and the time |
| **No home addresses, either direction** | Meet at the venue. Never "pick you up at yours" |

RIGHT — built into the plan, no framing:
```
Ends       22:30 at the bar - you both said an early night, so it's the plan,
           not an exit.
Getting there  You both make your own way; it's a 6 min walk from <station> and
           there's a taxi rank outside. Meet inside, at the bar.
Told       Worth telling someone the venue and the time - normal for a first
           meet, both ways.
```

WRONG — the same content as a warning:
```
Safety note: Since you don't know this person well yet, make sure you meet in a
public place, don't let them know where you live, always tell a friend where
you're going, and arrange your own transport in case you need to get away.
```
Diagnosis: it profiles the other person as a risk, it reads as advice to a
nervous person rather than a plan, and "in case you need to get away" is the
sentence that turns a normal arrangement into a warning. Same five facts, wrong
frame.

WRONG — omitting it because it seems presumptuous:
```
19:00  Drinks at <bar>. He'll pick you up at 18:45.
```
Diagnosis: two of the five broken at once — a home pickup and no stated end. On a
first date the exit is a feature of the plan, and SKILL.md requires every plan to
name it regardless.

For a `repair` or `reconnection` plan the same five apply in a softer form: a
neutral public place, both arriving separately, a stated end time. The reason is
different — it is so either person can end the conversation — and
`references/ethics.md` owns the rest.

---

## 9. Recording intake: the exact command

One command per plan, run before any ideation, so the constraints exist in the
file before candidates are chosen.

```bash
python scripts/plan.py new --slug lisbon-2026-07-31 --city Lisbon \
    --area "Bairro Alto" --start-from Baixa \
    --date 2026-07-31 --hard-end 00:30 \
    --budget 90 --party 2 --currency EUR --transit-cost 6 \
    --mood low-key --occasion just-because \
    --constraint vegetarian --constraint no-alcohol
```

Every flag, mapped to the input that produces it:

| Flag | Input | Required? | Default if omitted | Failure if wrong |
|---|---|---|---|---|
| `--slug` | naming, not an input | **yes** | — | exits 2 unless it is 2–61 characters of lowercase letters, digits and hyphens, starting with a letter or digit |
| `--city` | 2.1 | **yes** | — | `META002` ERROR if empty |
| `--area` | 2.1 | no | `""` | none; but the plan drifts across town |
| `--start-from` | 2.1 | no | `""` | the first travel leg is unchecked |
| `--date` | 2.2 | **yes** | — | exits 2 on anything but ISO `YYYY-MM-DD`; `META003` WARN if past |
| `--hard-end` | 2.2 | no | `""` | `TIME005` cannot fire, so an overrun goes unnoticed |
| `--budget` | 2.3 | no | `None` | `MONEY002` WARN |
| `--party` | 2.6 | no | `2` | the budget is checked against the wrong headcount |
| `--currency` | 2.3 | no | `EUR` | a non-euro city is labelled in euros |
| `--transit-cost` | 2.3 | no | `0` | the return trip is free in the estimate and not in life |
| `--no-tips` | 2.3 | no | tips on, 10% | over-estimates by 10%, the safe direction |
| `--mood` | 2.4 | no | `""` | exits 2 if not one of the ten; `META001` WARN if empty |
| `--occasion` | 2.6 | no | `""` | unvalidated free text; off-list values break `recall` grouping |
| `--constraint` | 2.5, repeatable | no | `[]` | `META004` WARN per unaddressed token; Section 6 for the token rules |
| `--force` | — | no | off | required to overwrite an existing slug; without it, exits 2 |

**Slug convention:** `<city-lowercase>-<ISO date>`, e.g. `porto-2026-08-01`. It
is how `state/plans/` stays readable and how `check` accepts a bare name.

**Two things `new` cannot set, so do not try:**

- `--return-trip` does not exist on `new`. `TIME008` WARN stays until you run
  `plan.py set --slug <slug> --return-trip "last metro <station> 01:00, checked
  2026-07-28"`. That belongs to Mode D —
  `references/plan-craft.md` section 6 owns it.
- `--fallback` is on `set`, not on `new`.

**Verify the intake landed** before moving to Mode B:

```bash
python scripts/plan.py check lisbon-2026-07-31
```

At this point it exits 1 with `STOP003 no stops` and nothing else. That is the
correct result: it means the six inputs are recorded, valid, and the only thing
missing is the plan. Any other finding at this stage is an intake error — fix it
now, not after the venues are chosen.

---

## 10. Intake checklist

Run before Mode B. Every box is a value in the file, not a judgment.

1. [ ] `state/partner.md` read this run.
2. [ ] `state/history.jsonl` read this run; venues already used are known.
3. [ ] `--city` set. If it was not available anywhere, you asked and waited.
4. [ ] `--date` is an ISO date, and the weekday was named to the user.
5. [ ] `--hard-end` set, or the plan genuinely has no end time and you said so.
6. [ ] `--budget` set from user, history median, or the Section 2.3 table — and
       `--transit-cost` is not 0 by accident.
7. [ ] `--mood` is one of the ten accepted values.
8. [ ] Every constraint is a single token from Section 6, one per flag, in
       positive form.
9. [ ] Hard end time went to `--hard-end`, not to `--constraint`.
10. [ ] Stage picked from the six in Section 7; stop count and exit rule taken
        from that row.
11. [ ] If the stage is first date: all five practices in Section 8 are in the
        plan, none of them framed as a warning.
12. [ ] The intake message was one message, under 60 words, with one question
        mark — or no message was needed.
13. [ ] The assumption block is written, with the one-word correction line.
14. [ ] `plan.py check <slug>` reports `STOP003` and nothing else.
