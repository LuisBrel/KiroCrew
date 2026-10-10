# Compositions — what goes in each of the three briefs

This file owns Mode A: the question each brief answers, its section order, its
word budget, its opening line, its required close, and the exact procedure for
cutting when over budget. It is loaded when the user asks for a morning,
afternoon, or night brief, before `references/sources.md`. Layout rules live in
`references/formatting.md`; section fields and providers live in
`references/registry.md`.

The budgets here are hard, not aspirational: **morning 400 words, afternoon 200,
night 350**, enforced by `scripts/brief.py lint` as rule `LEN001`, severity
ERROR. Exit 0 is required before the brief is shown to the user.

---

## 1. The three questions

Each brief answers exactly one question. Write the question at the top of your
scratch space before you assemble anything, and drop every candidate item that
does not help answer it.

| Brief | The one question | Tense | Stance | Ends with |
|---|---|---|---|---|
| **Morning** | "What matters today, and what do I do first?" | Forward | Decide | One named first action |
| **Afternoon** | "Is today still going to plan, and what changed?" | Present | Correct | What to drop or reschedule |
| **Night** | "What actually happened, and what does tomorrow need?" | Past → forward | Close | Tomorrow's single priority **and** what to stop thinking about |

**The failure this section exists to prevent.** A night brief that reads like a
morning brief. It happens because the same providers ran, so the same items came
back, so the model reprints them in the same forward-looking voice. The output is
a second morning brief at 22:00, which is useless: the day is over and the user
cannot act on any of it.

Three mechanical tests that catch it:

| Test | Morning | Afternoon | Night |
|---|---|---|---|
| First verb of the first item | imperative ("Land", "Answer", "Send") | a change verb ("moved", "slipped", "approved") | past tense ("merged", "went red", "shipped") |
| Does any item ask the user to act tonight? | n/a | yes, that is the point | **no** — except the one named priority for tomorrow |
| Would this text still be true if pasted into the other slot? | must be no | must be no | must be no |

If the third test passes in any slot, you have written a generic digest. Rewrite
the item so it is slot-specific or cut it.

**Do not reuse an item across slots on the same day.** An item shown in the
morning brief cannot appear in the afternoon or night brief unless it *changed*,
and then the change is the item, not the original fact. `state/seen.jsonl` and
lint rule `DUP001` (ERROR) enforce this. Check with:

```bash
python scripts/brief.py seen-check --key "arxiv:2607.11142"
```

Exit 1 means it has been shown inside the 30-day window.

---

## 2. MORNING — full specification

**Question:** "What matters today, and what do I do first?"
**Budget:** 400 words. **Freshness window:** 24 hours (older is dropped, not
padded). **Signal floor:** an item scoring under 3 out of 6 does not appear
(rubric in `references/sources.md` §3).

### 2.1 Section order and weights

Order is `weight` descending, ties broken by section `id` ascending. This is the
default registry — read `state/config.json` for the user's actual one, and never
reorder by hand, because rule `SEC003` compares your order to the registry's.

| Weight | id | Title as it must appear | Provider | max_items |
|---|---|---|---|---|
| 10 | `priorities` | `First thing today` | tasks | 3 |
| 9 | `calendar` | `Today` | calendar | 3 |
| 8 | `mail` | `Needs a reply` | mail | 2 |
| 7 | `research` | `Research worth your time` | research | 3 |
| 6 | `releases` | `Shipped` | releases | 3 |
| 5 | `industry` | `Industry` | industry | 2 |

Section titles must match `state/config.json` character for character. A retitled
section fires `SEC002` (WARN), and lint exits 1 on WARN unless `--warn-ok` is
passed — which you do not pass.

### 2.2 How many items 400 words is

Header lines and the title line count toward the budget. Reserve **20 words** for
six headers plus the title, leaving ~380 for items at 25-32 words each.

**Target: 11 to 13 items total.** Not 20 short ones. The worked morning brief in
§6.1 is 312 words across 11 items and passes with room to spare.

| If you have | Do this |
|---|---|
| 8 items or fewer | Ship it. Short is fine; padding is not. Under 133 words fires `LEN002` (WARN) — then say which providers returned nothing. |
| 11-13 items | Correct. |
| 14+ items | You are over. Run the §5 procedure. |

### 2.3 Opening line format

Exactly one line, then a blank line, then the first section header. Copy this
shape:

```
Morning brief 2026-07-30 (Europe/Lisbon)
```

`<Slot> brief <ISO date> (<IANA timezone>)`. The timezone is named once, here,
and never repeated on individual times. No `#` needed; a plain line is parsed as
the title and is safe. Never a greeting — `SLOP001` is an ERROR and fires on
`Good morning`, `Hi`, `Hello`, `Hey`, and `Happy Monday`.

### 2.4 The required close

The morning brief's `First thing today` section carries the close, at the **top**
of the brief, not the bottom. Its first item must be **one named action** with:

1. a verb in the imperative,
2. a deadline or a named time,
3. the consequence of not doing it.

RIGHT:

```
- Land the retry-budget patch before the 14:00 review; it is the only blocker
  on the 0.9 release branch and Dana cannot cut the tag without it.
```

WRONG:

```
- Focus on the release today and try to make good progress on the patch.
```

Diagnosis: no time, no consequence, and "try to make good progress" is not an
action anyone can start. `SIG001` (ERROR) fires because no consequence connector
is present.

### 2.5 The four things a morning brief must never include

1. **A calendar entry the user already knows.** `14:00 release review` alone is
   not an item. The *change* or the *prep* is the item: `14:00-15:00 release
   review. Prep: the P99 table from 2026-07-29, which is still missing the
   cold-start rows.`
2. **An absolute inbox or task count.** `You have 47 unread emails` is a state,
   not a delta, and it is the same number every day. Name the two that need a
   reply and who is blocked.
3. **A headline with no consequence.** `Company X released a new model` fires
   `SIG001`. Gate 2 in SKILL.md: items that cannot carry a consequence get cut,
   not softened.
4. **Anything with no as-of date.** `recently`, `this week`, `just released`,
   `currently` all fire `SIG003` (WARN). Use `as of 2026-07-29`.

---

## 3. AFTERNOON — full specification

**Question:** "Is today still going to plan, and what changed?"
**Budget:** 200 words. **Freshness window:** 8 hours — this is why it is a delta
brief: nothing older than this morning is eligible.

### 3.1 It is a DELTA, not a re-run

The single most common failure: the model re-runs the morning providers, gets
mostly the same items back, and reprints them shorter. That is not an afternoon
brief. **Every item must name something that is different from what the morning
brief said**, and the morning brief is on disk at
`state/briefs/<date>-morning.md` — read it first.

| Eligible for the afternoon brief | Not eligible |
|---|---|
| A meeting moved, was cancelled, or ran over | A meeting that is still where it was at 09:00 |
| A deadline that shifted earlier or later | A deadline restated |
| A build, review, or approval that changed state | A build that is still green |
| A reply that arrived and changes a decision | A reply that says "thanks" |
| A task that became blocked or unblocked | A task still in progress |

If nothing changed, see §8 case 2 — do not manufacture a delta.

### 3.2 Section order and weights

| Weight | id | Title as it must appear | Provider | max_items |
|---|---|---|---|---|
| 9 | `calendar` | `Today` | calendar | 3 |
| 8 | `changed` | `What changed since this morning` | custom-prompt | 3 |
| 8 | `mail` | `Needs a reply` | mail | 2 |
| 6 | `drop` | `Drop or reschedule` | tasks | 2 |

`changed` sorts before `mail` at equal weight 8 because `c` < `m`. Do not swap
them; `SEC003` compares against exactly this.

**The `changed` section has provider `custom-prompt`, which is NOT a local
provider**, so every item in it needs a source marker or `SIG002` (WARN) fires.
The cheapest marker that works: `(CI run 8841, as of 2026-07-28 14:40)`.

### 3.3 How many items 200 words is

Reserve 14 words for four headers plus the title. **Target: 6 to 7 items** at
25-30 words each. The worked example in §6.2 is 151 words across 6 items.

### 3.4 Opening line format

Include the time, because a delta brief is only meaningful relative to a moment:

```
Afternoon brief 2026-07-28 14:50 (Europe/Lisbon)
```

### 3.5 The required close

The last section is `Drop or reschedule` and it must contain **at least one
concrete subtraction**: a named thing the user stops doing today, or a named
thing that moves to a named ISO date. Not advice about prioritising.

RIGHT:

```
- Drop the P99 cold-start rows; the review is over and nobody asked.
- Move the tracing re-enable to 2026-07-29 because it needs a green CI run.
```

WRONG:

```
- Consider deprioritising some of the less urgent items on your list.
```

Diagnosis: names nothing, so the user cannot act. `SIG001` fires — there is no
consequence connector, because there is no consequence.

### 3.6 Why it is the shortest, and what to cut first

It is read standing up, between two meetings, on a phone. The user has already
read 400 words this morning; anything they must scroll to reach will not be read
at all. 200 words is roughly one screen.

Cut in this order when over:

1. **The `Today` section down to changed entries only.** Unchanged meetings are
   the largest source of dead words in an afternoon brief.
2. **The second `mail` item.** Keep the one where someone is blocked.
3. **The third `changed` item.** Keep the two with the largest consequence.
4. **Never cut `Drop or reschedule`.** It is the close. If it is gone, the brief
   answers no question.

### 3.7 The four things an afternoon brief must never include

1. **A restatement of the morning plan.** If the morning brief said it and it did
   not change, it is not an item.
2. **New research or release items.** They belong to tomorrow morning; the user
   cannot act on a paper at 15:00. `research`, `releases`, and `industry` are not
   in the afternoon registry — do not add them at runtime.
3. **A progress narration.** `You have made good progress on the patch` is not a
   change; `the patch merged at 15:40, so only CI blocks the tag` is.
4. **A second first-action.** The morning brief named the first action. The
   afternoon brief either says it is done or says what displaced it.

---

## 4. NIGHT — full specification

**Question:** "What actually happened, and what does tomorrow need?"
**Budget:** 350 words. **Freshness window:** 16 hours.

### 4.1 Tense discipline

Sections 1 and 2 are past tense and closed. Sections 3 and 4 turn forward, and
they are the only forward-looking text in the brief. Mixing the two — a past-tense
item that ends in an instruction for tonight — is what makes a night brief read
like a morning brief.

| Section | Tense | Allowed to ask for action |
|---|---|---|
| `What actually happened` | past | no |
| `Loose ends` | past, with a stated future cost | no, except a named handoff |
| `Tomorrow's one priority` | forward | yes, exactly one thing |
| `Stop thinking about` | past, resolved | no, by definition |

### 4.2 Section order and weights

| Weight | id | Title as it must appear | Provider | max_items |
|---|---|---|---|---|
| 9 | `shipped-today` | `What actually happened` | repos | 5 |
| 7 | `loose-ends` | `Loose ends` | tasks | 3 |
| 6 | `tomorrow` | `Tomorrow's one priority` | calendar | 2 |
| 3 | `stop-thinking` | `Stop thinking about` | custom-prompt | 2 |

`stop-thinking` is `custom-prompt`, so its items need a source marker. Use
`(deploy calendar, as of 2026-07-28)` or `(as of 2026-07-28)`.

### 4.3 How many items 350 words is

Reserve 16 words for four headers plus the title. **Target: 10 to 12 items** at
25-30 words each. The worked example in §6.3 is 242 words across 9 items.

The `shipped-today` cap is 5, higher than any morning section, deliberately: the
day's actual record is the one place completeness has value, because the user is
reconciling it against memory.

### 4.4 Opening line format

```
Night brief 2026-07-28 (Europe/Lisbon)
```

No time. The night brief is the day's record and is read once.

### 4.5 The required close — two parts, both mandatory

**Part 1, `Tomorrow's one priority`: exactly one item.** Not a ranked list of
three. If you cannot choose, you have not done the ranking, which is the work.
Include the deadline and what is lost by missing it.

**Part 2, `Stop thinking about`: one or two items.** This is the section a weaker
model drops first, because it looks like it carries no information. It is the most
valuable section in the whole desk. The user is lying awake holding open loops
that are already closed; naming them is the only way to close them. Each item
needs: the thing, why it is resolved, and who holds it now if anyone.

RIGHT:

```
Stop thinking about
- The deploy window. Dana holds the 2026-07-29 slot and needs nothing further
  from you (deploy calendar, as of 2026-07-28).
- The headcount number. It is sent in writing, so no action is left on your
  side and the decision is Priya's (as of 2026-07-28).
```

WRONG:

```
Stop thinking about
- Try not to worry about the release, it will be fine tomorrow.
- The deploy window is handled.
```

Diagnosis, two faults: item 1 is reassurance rather than a fact and names no
holder; item 2 has no source marker (`SIG002`) and no consequence connector
(`SIG001`, ERROR). "Is handled" does not say by whom, so it closes nothing.

**If nothing is resolved, drop the section header and add one gap line** (see §5
step 5). Do not print an empty header — `SEC001` (WARN).

### 4.6 The four things a night brief must never include

1. **New external items.** No papers, no releases, no industry news. The night
   registry has no such section; adding one at runtime is how a night brief turns
   into a morning brief.
2. **An open question addressed to the user.** `Did you get to the retention
   doc?` A brief is read-only and one-directional (Gate 5).
3. **More than one priority for tomorrow.** `max_items` is 2 for the section so
   the second slot can hold the constraint, not a second priority.
4. **A sign-off.** `That's it for today`, `Have a good evening`, and `Let me know
   if you want more detail` all fire `SLOP001` (ERROR).

---

## 5. Cutting to budget

Run the linter first; do not estimate. It prints the exact overage:

```bash
python scripts/brief.py lint state/briefs/2026-07-30-morning.md
```

```
  slot: morning   words: 522 / 400   sections: 9
  ERROR LEN001       1  over the word budget - 522 words, budget 400 — cut 122 words of items
```

### 5.1 The procedure, in order

1. **Rank every item by consequence, not by section.** Consequence = what breaks,
   costs, or slips if the user does not know this. An item whose consequence is "no
   action needed" ranks below every item with a named cost.
2. **Cut whole items.** Never shorten the analysis on an item that survives. Three
   items with consequences beat nine headlines — that sentence is the rationale
   printed by `brief.py explain LEN001`, and it is the whole reason the budget
   exists.
3. **Drop the lowest-weight section entirely before trimming every section.** A
   brief with six full sections reads better than one with nine thin ones. Trimming
   across the board produces a brief where every section is too short to be worth
   its header.
4. **Re-lint. Repeat from step 1 if still over.** Do not do arithmetic in your
   head; `body_words` counts headers and the title too.
5. **Add one gap line if a registered section is now absent**, then stop. When a
   registry section produces no output, rule `STATE001` (WARN) requires a note, and
   lint exits 1 on WARN. One line at the very end, naming the sections and nothing
   else:

   ```
   Skipped for length: health, learning queue.
   ```

   That line is **not** a changelog. It names which registered sections are absent
   so the user does not read silence as "nothing happened". It never says which
   *items* were cut, never says why one item beat another, and never apologises.

**Say nothing else about what was cut.** The user did not ask for a changelog.
No `I've trimmed this for brevity`, no `(3 more items omitted)`, no `Let me know
if you want the full list` — that last one fires `SLOP001` (ERROR).

### 5.2 Worked cut: 522 words → 388

Start state, nine sections, `LEN001` firing. Per-section word counts as
`body_words` measures them:

| Weight | Section | Words | Items |
|---|---|---|---|
| — | title line | 4 | — |
| 10 | First thing today | 74 | 3 |
| 9 | Today | 51 | 3 |
| 8 | Needs a reply | 36 | 2 |
| 7 | Research worth your time | 108 | 3 |
| 6 | Shipped | 92 | 3 |
| 5 | Industry | 67 | 2 |
| 2 | Health | 36 | 1 |
| 1 | Learning queue | 54 | 2 |
| | **total** | **522** | 19 |

Overage: 122 words.

| Step | Action | Words | Running total | Why |
|---|---|---|---|---|
| 1 | Drop `Learning queue` (weight 1) entirely | −54 | 468 | Lowest weight. Both items are "still unread" — a state, not a change, and true again tomorrow. |
| 2 | Drop `Health` (weight 2) entirely | −36 | 432 | Next lowest. The sleep item's consequence, "defer the go/no-go", duplicates a decision already implied by `First thing today`. |
| 3 | Cut item 3 of `Shipped`: the prompt-cache proxy | −22 | 410 | Weakest consequence in the section: "duplicate prefill drops about a third" has no named cost to this user, and nothing in their projects touches multi-turn prefill. |
| 4 | Cut item 3 of `First thing today`: review Sam's onboarding doc | −22 | 388 | Highest-weight section, but this item's deadline is 2026-08-03 — five days out. It is the only item in the brief that is not due today, and `First thing today` is the one section where that disqualifies it. |
| 5 | Add the gap line for `health` and `learning` | +6 | 394 | Required by `STATE001`. |

Result: 394 words, 7 sections, 15 items, `0 ERROR, 0 WARN`.

**Note what did not happen.** Nothing was reworded. The three research items kept
all 108 of their words, including the "14% regression below batch 4" clause, which
is the single most useful phrase in the brief. Trimming that clause would have
saved 8 words and destroyed the item.

**The wrong cut, for contrast:**

| Wrong approach | What it produces |
|---|---|
| Shorten all 19 items by ~6 words each | 19 items that all read like headlines; `SIG001` now fires on six of them because the consequence clause was what got cut. |
| Keep nine sections, one item each | Nine headers for nine items. 40% of the remaining words are headers. |
| Cut the two longest items | Loses the drafter-model paper (39 words) and the KV block size change (39 words) — the two highest-consequence items in the brief, cut for being well explained. |

---

## 6. Three fully worked briefs

All three pass `python scripts/brief.py lint <path>` with `0 ERROR, 0 WARN`
against the default registry. Specifics are fictional. Copy the shape exactly:
plain-text headers, one blank line between sections, two-space continuation
indent on wrapped items, source and as-of date inside the parentheses at the end.

### 6.1 Morning — 312 words, 11 items

```
Morning brief 2026-07-28 (Europe/Lisbon)

First thing today
- Land the retry-budget patch before the 14:00 review; it is the only blocker
  on the 0.9 release branch and Dana cannot cut the tag without it.
- Answer Dana on the deploy window before 12:00; otherwise they release the
  2026-07-29 slot and the next one is 2026-08-03.

Today
- 09:30-10:00 standup.
- 14:00-15:00 release review. Prep: the P99 table from 2026-07-27, which is
  still missing the cold-start rows.
- 16:30 1:1 with Priya, who wants the Q3 headcount answer today.

Needs a reply
- Legal asked for the data-retention wording, due 2026-07-30; the draft you
  wrote 2026-07-24 needs one paragraph on backups.
- Raj needs written confirmation the alarm mute expired before the on-call
  handover at 18:00.

Research worth your time
- A drafter-model paper reports 2.1x decode throughput on 70B serving above
  batch 8, but a 14% regression below batch 4, so it does not help your
  interactive path and would hurt it (arxiv 2607.11142, as of 2026-07-27).
- An eval paper shows tool-call accuracy drops 9 points once the tool list
  passes 40 entries, which is the shape of the agent you ship in August
  (arxiv 2607.10998, as of 2026-07-26).

Shipped
- Serving runtime 0.9.4 changes the default KV block size from 16 to 32,
  raising memory about 8% on short prompts unless you pin it back; your
  staging config does not pin it (release notes, as of 2026-07-27).
- A tracing library cut agent-span overhead from 1.8ms to 0.4ms per call, so
  you can re-enable tracing in the hot path (changelog 4.2.0, as of
  2026-07-26).

Industry
- A large provider cut long-context pricing 40% but capped that tier at 20
  requests per minute, so batch work costs more per hour of real throughput
  than the tier it replaces (vendor pricing page, as of 2026-07-27).
```

What to notice: the `Today` items lead with `HH:MM`, which exempts them from
`SIG001` (a time-led schedule line is its own justification). `09:30-10:00
standup.` carries no consequence and is allowed only because of that exemption —
every non-schedule item in the brief has one. The three external sections carry
a source and an as-of date; the three local sections carry neither and are not
asked to.

### 6.2 Afternoon — 151 words, 6 items

```
Afternoon brief 2026-07-28 14:50 (Europe/Lisbon)

Today
- 16:30 1:1 with Priya moved to 17:15, so the headcount answer lands after the
  finance cutoff; send it in writing instead.

What changed since this morning
- The release review approved the retry-budget patch but CI has been red since
  13:20 on an unrelated flake, so 0.9 does not tag today (CI run 8841, as of
  2026-07-28 14:40).
- Dana took the 2026-07-29 deploy slot on your 11:50 yes, which means the tag
  must exist by 09:00 tomorrow (deploy calendar, as of 2026-07-28 14:45).

Needs a reply
- Legal moved the backups paragraph to 17:00 today from 2026-07-30, so it is
  now ahead of the CI fix in priority.

Drop or reschedule
- Drop the P99 cold-start rows; the review is over and nobody asked.
- Move the tracing re-enable to 2026-07-29 because it needs a green CI run.
```

What to notice: `Today` has one item, not three — the standup and the review
already happened and did not change, so they are gone. Every item in it is a
delta against §6.1: the 1:1 moved, the review outcome, the slot was taken, the
deadline moved earlier. Two of the six items are subtractions. Nothing from
`Research`, `Shipped`, or `Industry` appears.

### 6.3 Night — 242 words, 9 items

```
Night brief 2026-07-28 (Europe/Lisbon)

What actually happened
- The retry-budget patch merged at 15:40, which means the 0.9 branch is
  code-complete and only CI stands between it and a tag.
- CI went red at 13:20 on the flaky socket test, not on your change. Three
  reruns failed identically, so it needs a real fix rather than a retry.
- Legal got the backups paragraph at 16:52, inside their 17:00 deadline, so no
  action remains there.
- The Priya 1:1 slipped to 17:15 and you sent the Q3 headcount answer in
  writing instead, which means nothing waits on that conversation.
- The tracing re-enable never started; it needs a green CI run first and is now
  queued for 2026-07-29.

Loose ends
- The flaky socket test has no owner and has failed 11 times since 2026-07-21,
  so it blocks the next tag too unless someone quarantines it tonight.
- The P99 cold-start rows were dropped and never regenerated, which matters if
  the 2026-08-04 capacity review asks for them.

Tomorrow's one priority
- Get CI green and cut the 0.9 tag before the 09:00 deploy window; otherwise
  Dana's slot goes and the next one is 2026-08-03.

Stop thinking about
- The deploy window. Dana holds the 2026-07-29 slot and needs nothing further
  from you (deploy calendar, as of 2026-07-28).
- The headcount number. It is sent in writing, so no action is left on your
  side and the decision is Priya's (as of 2026-07-28).
```

What to notice: five past-tense outcomes, each naming what it settles or leaves
open; one priority, not three; and two closed loops with the holder named. The
`Loose ends` items state a future cost without asking for action tonight. No
research, no releases, no sign-off.

### 6.4 Consequence connectors that satisfy SIG001

`SIG001` is an ERROR and it is the rule that fires most often. It is satisfied by
a leading `HH:MM` (schedule items) or by one of these phrases. Use one; do not
invent a synonym and hope.

| Connector | Example fragment |
|---|---|
| `which means` | `merged at 15:40, which means the branch is code-complete` |
| `so it` / `so you` / `so we` / `so that` | `so you can re-enable tracing in the hot path` |
| `otherwise` | `answer before 12:00; otherwise they release the slot` |
| `unless` | `raising memory 8% unless you pin it back` |
| `but` / `however` / `though` | `2.1x above batch 8, but a 14% regression below batch 4` |
| `if you` | `if you are running batch jobs, the new tier costs more` |
| `blocked` / `blocks` | `has no owner, so it blocks the next tag` |
| `due` | `due 2026-07-30` |
| `needs` / `requires` | `needs written confirmation before 18:00` |
| `the only blocker` / `the only thing` | `it is the only blocker on the release branch` |
| `cheaper` / `faster` / `slower` / `drops` / `raises` / `breaks` / `replaces` | `duplicate prefill drops about a third` |
| `no action` | `inside their deadline, so no action remains there` |

Traps that look like connectors and are not: `so the` on its own (`so the tag
must exist` fails; `which means the tag must exist` passes), `and`, `also`,
`in addition`, `worth noting`.

### 6.5 Source markers that satisfy SIG002

Required for sections whose provider is `research`, `releases`, `industry`,
`learning`, or `custom-prompt`. Not required for `mail`, `calendar`, `tasks`,
`repos`, `health-habits`, or `manual` — an inbox item has no URL and never will.

| Marker | Example |
|---|---|
| `(as of <ISO date>)` | `(as of 2026-07-27)` |
| `(<named source>, as of <ISO date>)` | `(vendor pricing page, as of 2026-07-27)` |
| `(arxiv <id>, as of <ISO date>)` | `(arxiv 2607.11142, as of 2026-07-27)` |
| a bare URL | `github.com/org/project/releases` |
| `(checked <ISO date>)` | `(checked 2026-07-28)` |

Gate 4 in SKILL.md: if the number, date, or quote is not in a retrieved source,
it does not appear. Write `unavailable`; never interpolate.

---

## 7. A bad morning brief, and the rule each fault breaks

Below is a real 713-word morning brief. Linted against the default registry it
returns **59 ERROR, 52 WARN**. Two blocks are elided to save space; the elisions
add more of the same. Do not copy any part of this.

```
# Good morning! Here's your brief for today 🚀

## Research

- Exciting new paper on speculative decoding, definitely a must-read for anyone
  who cares about the space and where things are heading in general this year
- **Huge** breakthrough in agent evals that **changes everything** about how
  people are going to think about measuring these systems going forward
    - the authors also released a dataset alongside the paper
- Recently a team published some very interesting work on long-context
  retrieval that a lot of people in the community have been discussing lately
- A groundbreaking robotics paper just landed and it is getting a lot of
  attention from researchers who work on manipulation problems at scale
- Several other papers came out as well, covering quantization, distillation,
  and various other topics that are all adjacent to the things above

## AI News

- Company X released a new model and people seem generally positive about it
- Company Y announced a partnership with another company in the same space
- Company Z raised funding at a valuation that surprised some observers
  [... 9 more items of the same shape ...]

## Your Day

- You have meetings today, several of them, spread across the afternoon
- You have 47 unread emails sitting in your inbox at the moment
- Some tasks are overdue and have been for a little while now
- The release branch is open and there is still work outstanding on it

## Random Extra Thoughts

- It remains to be seen where the whole agent tooling space goes from here
- Worth keeping an eye on the small-model trend over the coming months
- Something interesting happened on 07/28 that might be relevant to you
- Time will tell whether the new benchmark actually catches on widely
- The pace of releases has been wild and shows no sign of slowing down

---

## More Research

  [... 5 items, each "Another paper on <topic>" ...]

---

## Industry Roundup

- Chips are getting faster and more of them are being manufactured overall
- Datacenter buildout continues at a fairly remarkable pace almost everywhere
- Regulation is coming in several jurisdictions over the next little while
- The talent market keeps climbing and compensation continues to rise
- Open weights releases are becoming more frequent than they used to be

---

Hope you have a great day! Let me know if you want more detail on any of these
items and I can dig deeper into whichever ones look most relevant to whatever
you happen to be working on at the moment, or I can pull together a longer
summary of the research section if that would be more useful to you today.
```

### Diagnosis

1. **`Good morning!` in the title line** — `SLOP001`, ERROR. A brief is not a
   letter. Start with the first section header. §2.3.
2. **The rocket emoji** — `FMT001`, ERROR, 1 finding. No emoji in a brief, ever.
   `references/formatting.md`.
3. **713 words against a 400 budget** — `LEN001`, ERROR: `cut 313 words of
   items`. The fix is §5: drop `Random Extra Thoughts`, `More Research`, and
   `Industry Roundup` entirely, not shorten all 40 items.
4. **`Exciting`, `must-read`, `Huge`, `breakthrough`, `changes everything`,
   `groundbreaking`, `wild`** — `SLOP002`, ERROR, 7 findings. If it mattered, the
   number says so. There is not one number in the entire brief.
5. **Every item states an event with no consequence** — `SIG001`, ERROR, 47
   findings. `Company X released a new model` is the canonical failure named in
   Gate 2. None of the 40 items contains a connector from §6.4.
6. **No item carries a source or an as-of date** — `SIG002`, WARN, 34 findings.
   Gate 1. §6.5 lists the five markers that would fix it.
7. **`Recently`, `just landed`** — `SIG003`, WARN, 2 findings. A brief is read
   tomorrow too. Use an ISO date.
8. **`It remains to be seen`, `Worth keeping an eye on`, `Time will tell`** —
   `SLOP003`, WARN, 3 findings. Either the uncertainty is specific and worth
   stating, or the item does not belong. All three items are pure filler.
9. **Two bold spans in one section** — `FMT003`, WARN. One emphasis per section
   at most; if everything is bold, nothing is.
10. **The indented sub-bullet under the agent-evals item** — `FMT002`, WARN. One
    level. A hierarchy means it needs its own section.
11. **`07/28`** — `FMT004`, WARN. Ambiguous and sorts wrong. ISO everywhere.
12. **Six of nine section titles are not in `state/config.json`** — `SEC002`,
    WARN, 7 findings. `AI News`, `Your Day`, `Random Extra Thoughts`, `More
    Research`, `Industry Roundup` are invented at runtime. Composition is data:
    add a section with `brief.py add-section` or do not print it. §2.1.
13. **`Research` holds 6 items against `max_items: 3`** — `SEC004`, WARN. The
    per-section cap is what stops one provider crowding out the rest.
14. **The title line is parsed as a section with no items** — `SEC001`, WARN.
    Caused by fault 1; fixing the greeting fixes this.
15. **Five registered sections absent with no gap line** — `STATE001`, WARN:
    `missing section(s) calendar, industry, mail, priorities, releases`. Silent
    degradation reads as "nothing happened". §5 step 5.
16. **`Hope you have a great day! Let me know if you want more detail`** —
    `SLOP001`, ERROR, 3 findings on one line. No sign-off. End with the last item.
17. **A horizontal rule between every section** — `FMT006` fires when rules
    approach the section count. Headers already separate sections.

Structural faults the linter cannot see, which matter more than the ones it can:

- **No first action.** The brief answers none of the three questions in §1. The
  user finishes it not knowing what to do at 09:05.
- **`Research` and `More Research` are the same section printed twice**, which is
  what happens when items are appended as they arrive instead of ranked once.
- **`You have 47 unread emails`** is a state that is true every day. §2.5 item 2.

---

## 8. When to skip a brief entirely

Three cases. In all three, say the one line and stop — do not produce a thin
brief, and do not pad to reach the budget. `LEN002` (WARN) exists to catch a
brief shipped thin when the real answer was "the sources were not reached".

**Case 1 — every provider failed or is unavailable.** No adapter reached any
source this session, so there is no brief, only an apology dressed as one.

Say:

```
No brief: no provider returned anything this session. Reachable rungs were
read-only fetch only, and mail, calendar, and tasks all need an adapter this
session does not have. Paste today's calendar and I will build it (Rung 4).
```

**Case 2 — nothing changed since the previous brief.** Applies to the afternoon
brief most often: same meetings, same build state, no new mail that alters a
decision. A delta brief with no delta is padding by construction.

Say:

```
No afternoon brief: nothing changed since 09:12. The 14:00 review still stands,
CI is still green, and no mail arrived that alters the plan. Next brief 22:00.
```

**Case 3 — the user was not working, and asked anyway.** A weekend, a holiday, a
day with no calendar entries and no repo activity. A morning brief here is a
newsletter, which is the failure mode SKILL.md names first.

Say:

```
No morning brief for 2026-08-02: no calendar entries, no repo activity since
2026-07-31, no mail flagged reply-now. Two research items are queued for the
next working-day brief. Ask for them now if you want them.
```

**Not a reason to skip:** one provider is down (print the section's gap line and
ship the rest — SKILL.md: every section degrades independently); the brief would
be short (short is fine — 133 to 400 words is inside budget); or you are unsure
whether an item is worth including (score it against the rubric in
`references/sources.md` §3 and drop it if under 3 of 6).
