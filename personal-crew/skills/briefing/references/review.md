# Review — the weekly and monthly rollup

This file owns Mode D: the conversation that decides what the brief stops
showing. It is loaded when the user says "weekly review", "monthly review", "what
did I actually do", "is this brief working", or when a scheduled review fires
(`references/scheduling.md`). It does not assemble a brief — it changes
`state/config.json` so tomorrow's brief is different from today's.

---

## 1. What a review is for

A review decides **what to stop showing**. That is the whole job.

**The default outcome of a good review is a smaller brief.** Fewer sections,
fewer items per section, or both. If a review ends with the registry unchanged or
larger, it almost certainly failed — not because growth is forbidden, but because
a brief that has been running for a month always contains at least one section
that has stopped paying for itself, and a review that found none did not look.

The arithmetic forces this. The morning budget is **400 words**, the afternoon
**200**, the night **350**, and `brief.py validate` exits 1 when a slot's sections
promise more items than roughly `budget ÷ 20` (**20 morning, 10 afternoon, 17
night**). Every addition must displace something. A review that only adds is a
review that will fail `validate` or blow `LEN001`.

WRONG review outcome:

> Good week. The research section has been strong. I've added a funding-rounds
> section and bumped research to 4 items so you get more of what's working.

Diagnosis: two additions, zero removals, and "has been strong" is an adjective
where a count belongs. The morning brief now promises more items than 400 words
renders, so the next brief either trips `LEN001` or silently drops the tail —
and the user never learns which sections were dropped.

RIGHT review outcome:

> `releases` showed 22 items this week and you acted on 1 (recalled). Dropping it
> to 2 items and weight 5. `industry` showed 6 and you skipped it every day —
> disabling it; `disable-section --enable` puts it back with the same settings.
> Nothing added. Morning is now 5 sections / 12 items against a ceiling of 20.

Diagnosis of why this is right: counted numbers, one cut and one retirement, the
reversibility stated so the user does not feel a door closed, and the headroom
reported so they can see what an addition would cost next week.

### The three things a review is not

| Not this | Why |
|---|---|
| A performance report on the user ("you shipped 14 commits") | The brief is under review, not the person. Night briefs already cover what happened. |
| A satisfaction survey ("anything you'd like changed?") | An open question gets "it's fine", which produces no change, and next month is identical. §2 uses closed questions for this reason. |
| A place to re-litigate an item | If an item was wrong, that is Gate 1 / Gate 4 and it belongs in §2 Q6, as one line, with the fix. |

---

## 2. The weekly review

### 2.1 Pull the data first, always

```bash
python scripts/brief.py review --days 7
```

Exit 0. Never run the review conversation from memory — the counts are free and
recall is not. Real output shape:

```
Review — last 7 days (since 2026-07-21)

items shown: 41
  releases           12
  research            9
  calendar            7
  priorities          6
  mail                4
  shipped-today       3

feedback:
  2026-07-24  research         good  acted: switched drafter config
  2026-07-26  releases         less  too many model cards

Questions to answer, from references/review.md:
  - Which section produced something you acted on?
  - Which section did you skip every day? (turn it off)
  - What did you learn elsewhere that the brief should have caught?
  - Was the length right?
```

Four facts about this output that a review gets wrong if it does not know them:

1. **A section with zero items shown does not appear in the list at all.** Absence
   is not "I did not print it" — it is a count of 0, and it is usually the most
   important finding in the review. Diff the printed list against
   `list-sections` before reading anything else.
2. **The feedback table shows only the last 8 records.** For a monthly review,
   read `state/feedback.jsonl` directly instead of trusting the printed 8.
3. **`briefs produced:` does not print.** The command reads `state/runs.jsonl`
   and nothing writes it, so the line is always absent. Count delivery by listing
   `state/briefs/` instead (§4.4).
4. **The script prints 4 of the 6 questions.** Questions 5 and 6 below are not in
   the script's list; ask them anyway.

Also run, before proposing anything:

```bash
python scripts/brief.py list-sections            # what is enabled, and at what weight
python scripts/brief.py validate                 # exit 1 means the registry is already over budget
```

### 2.2 The six questions

Ask all six, in this order, in the user's own words. Do not merge them, do not
substitute an open question for any of them, and do not skip Q6 because the week
looked fine.

| # | Question | If they name a thing | If they say no / none |
|---|---|---|---|
| Q1 | Which section produced something you acted on? | Record it: `feedback --section <id> --signal good --note "acted: <what they did>"` | **The brief is not working.** Cut the morning brief to 3 sections and rebuild. Do not tune. |
| Q2 | Which section did you skip every day? | `feedback --section <id> --signal off` (see §7 before you run it) | Nothing. Do not add a section to reward this. |
| Q3 | What did you learn elsewhere that the brief should have caught? | One `missed:` note, then §3 M1 decides whether it becomes a section | Nothing. Coverage is adequate; do not widen. |
| Q4 | Was the length right? | "too long" → lower `max_items` by 1 on the **lowest-weight enabled** section in that slot | "too short" → check `LEN002` in the last three briefs first. A short brief usually means a provider returned nothing, not that the week was quiet. Fix the provider before raising a cap. |
| Q5 | Which single item did you open the link for, forward, or re-read? | That item's section is the one earning the brief. Note it; it becomes the thing you protect when cutting. | If none, in a week of 40+ items, the ranking is wrong. Re-read `references/sources.md` §2.4 before the next brief. |
| Q6 | Did any item turn out to be wrong, stale, or something you already knew? | Wrong → Gate 4 breach; find which source and demote it (`references/sources.md` §4). Stale → tighten the section's freshness. Already knew → a `seen.jsonl` miss; check the key format in `references/sources.md` §9.2. | Nothing. |

Q4 has one exception worth stating because it is the most common wrong turn:
"too long" is almost always **too many items**, not too many words per item. Cut
items. Never respond by compressing the consequence clauses — three items with
consequences beat nine headlines, and shortening the analysis is how a brief
becomes a headline list.

WRONG Q2 handling:

> You mentioned you skip the Industry section. I've turned it off, plus I noticed
> you seem busier lately so I shortened the morning brief too.

Diagnosis: two faults. It inferred "busier lately" from behaviour, which
`references/personalization.md` §7 denylists outright, and it made a second config
change the user never asked for. One question, one change.

RIGHT Q2 handling:

> `industry` showed 6 items in 7 days and you skipped all 6. Disabling it. The
> section stays in `config.json` with its weight and params, so
> `disable-section --id industry --enable` restores it exactly.

### 2.3 The four decisions a weekly review must produce

Exactly four, always in this order, always named. "No change" is a valid answer to
any of them but it must be stated, not omitted — an omitted decision reads as an
overlooked one.

| Decision | The question it answers | Allowed values |
|---|---|---|
| **CUT** | Which section gets smaller this week? | one section id + `less`, or `none` |
| **KEEP** | Which section is protected from next week's cut? | one section id (from Q1 or Q5), or `none yet` |
| **ADD** | What gets added, and what does it displace? | one section + the displacement, or `nothing` |
| **WATCH** | What is being re-checked, and on which date? | one section id + an ISO date, or `nothing` |

Rules on these four:

- **At most one ADD per review.** The word budget did not grow.
- **At most two retirements per review** (§7). A third goes to WATCH with a date.
- **WATCH must carry an ISO date**, and that date is when the 4-week clock in §7
  expires. `2026-08-03`, never "in a couple of weeks".
- **CUT and ADD in the same review must be in the same slot** if the slot was
  already at its item ceiling. Otherwise the ADD is not a displacement, it is
  growth with a cut somewhere else as cover.

### 2.4 The output format

Deliver this in the conversation. Persist it to `state/reviews/<date>-weekly.md`
only if the user asks for a record; that directory is created on demand.

**Do not write it into `state/briefs/` and do not run `brief.py lint` on it.**
The linter's rules are written for briefs — a review file trips `LEN002` (no slot
in the filename) and `SEC002` (its headings are not registry sections), which
means two warnings and exit 1 on a file that is perfectly correct.

Exact shape. Copy the layout; substitute the numbers.

```
Weekly review 2026-07-21 to 2026-07-27

Counted (review --days 7)
  41 items shown across 6 sections
  briefs delivered 19 of 21
  feedback recorded 2

Recalled (the user's answers, not measured)
  acted on 3 items: research 2, priorities 1
  skipped every day: industry
  learned elsewhere first: 1 (benchmark contamination, 2026-07-25)
  the one item that earned the brief: the drafter paper, 2026-07-22

Decisions
  CUT    releases   3 -> 2 items, weight 6 -> 5   (12 shown, 1 acted on)
  KEEP   research   unchanged                     (2 of 3 actions)
  ADD    nothing
  WATCH  loose-ends re-check 2026-08-24           (12 shown, 0 actions, week 1 of 4)

Applied
  python scripts/brief.py feedback --section releases --signal less \
      --note "12 shown, 1 acted on"
  -> max_items=2 weight=5

Morning is now 5 sections, 12 items, ceiling 20. validate: exit 0.
```

WRONG output format:

> This week went well overall! Your research section continues to be the
> strongest performer, while Industry has been a bit quiet. I think there's an
> opportunity to tighten things up a little. Let me know if you'd like me to make
> any changes and we can dive into the details.

Diagnosis: five faults in five lines. No counts, adjectives where numbers belong
("strongest performer", "a bit quiet"), no decision, the change deferred back to
the user as homework, and "dive into" is banned vocabulary. Nothing in
`config.json` changed, so next week is identical.

---

## 3. The monthly review

Run it in place of the fourth weekly review, not in addition to it. Pull 30 days:

```bash
python scripts/brief.py review --days 30
```

The monthly review asks the six weekly questions **and** five more. The extra
five are not about the sections — they are about the **beat**: whether the brief
is still pointed at the right things at all. A weekly review tunes; a monthly
review re-aims.

| # | Question | What a real answer looks like | Decision it forces |
|---|---|---|---|
| M1 | What did the brief miss that mattered — name it and give the date you learned it? | "The benchmark contamination notice. I heard it from a colleague on 2026-07-25; it was published 2026-07-24." | One `custom-prompt` or a source added to an existing section's `params`. Name what it displaces. If they cannot date it, it is not a miss — it is a vague wish, and it gets no section. |
| M2 | Which **source** earned its slot — not which section, which source? | "arXiv gave me two things I used. The trending list gave me nothing all month." | Demote or drop the source in `params.sources`. A section can be worth keeping while one of its sources is dead weight. |
| M3 | Which section has never produced an action since the day it was added? | "`stop-thinking`. I added it in May and I have never done anything with it." | §7. Retire it, do not defend it. |
| M4 | Was the first item the most important one, most days? | "No — the useful thing was usually third or fourth." | Re-weight, do not re-length. Raise the weight of the section that kept producing the useful item; the fix is `weight`, not `max_items`. |
| M5 | Did your projects or interests change this month? | "serving-migration shipped; I am on eval tooling now." | Rewrite the projects block in `state/profile.md` (`references/personalization.md` §8). A project that shipped stops being a relevance filter, and every section tuned to it goes stale at once. |

M5 is the one most likely to be skipped and the one with the largest effect. A
finished project silently degrades every section that used it to convert a
generic consequence into a specific one — the items keep arriving and stop
landing, which reads to the user as "the brief got worse" with no visible cause.

WRONG monthly question:

> Anything else you'd like me to change about the brief?

Diagnosis: open, so the answer is "no", so the month ends with the registry it
started with. M1 through M5 each force a named decision because each names a
specific thing to look at.

WRONG M3 handling:

> `stop-thinking` hasn't produced much, but it's a nice idea and it only costs
> two items, so I'd keep it for now.

Diagnosis: "it's a nice idea" is a defence of the concept, not evidence about the
section. Two items in the night brief is 10% of a 350-word budget spent on
something with zero recorded actions in a month. §7 says disable; the section
stays in the file and returns with one command if the user misses it.

---

## 4. The metrics that mean something

Three, and only three. Each is cheap, each is measured the same way every time,
and each is **labelled counted or recalled** so the user knows which numbers to
trust.

### 4.1 Acted-on rate per section

**Definition:** actions attributed to a section ÷ items that section showed, over
the review window.

Denominator: **counted**, free, from `review --days N`'s per-section list.
Numerator: **recalled**, unless the actions were logged as they happened (§4.5).

| Acted-on rate over 4 weeks | Decision |
|---|---|
| 0 actions, any number of items | Retire (§7) |
| 1 action per 20 or more items | `--signal less` |
| 1 action per 10 to 19 items | Keep, no change |
| 1 action per fewer than 10 items | `--signal good`; raise `max_items` only if the user asks for more |

The five structural sections in §7 condition 4 are exempt from every row of this
table. Compute their rate anyway and report it — a `mail` section at 1 per 21 is
worth knowing — but do not cut them on it.

"Action" is deliberately narrow. It counts as an action if the user **changed
something, read the linked source in full, forwarded it, replied to it, or asked
for a deep dive**. It does not count if they found it interesting, agreed with it,
or remembered it. That distinction is the entire value of the metric — the loose
definition makes every section look productive.

### 4.2 Skip rate

**There is no way to measure this.** Nothing observes whether the user read a
section, and nothing should — instrumenting reading is surveillance, and Gate P
governs this state directory.

So skip rate is the answer to Q2 and nothing else: **recalled**, one section name
or none. Two proxies are legitimate and both are weak:

- A section that has never been the subject of a deep-dive request (Mode C).
- A section that has never received a `good` signal since it was created.

Neither is evidence on its own. Use them to decide which section to ask about, not
to conclude that it was skipped.

### 4.3 Learned-it-elsewhere-first count

**Definition:** the number of things the user found out about from somewhere other
than the brief, where the brief should plausibly have caught it, in the window.

Measured by counting `missed:` notes in `state/feedback.jsonl` (§4.5), plus
whatever they name at Q3 and M1 that was never logged. **Counted where logged,
recalled otherwise.** Interpretation:

| Count over 4 weeks | Reading |
|---|---|
| 0 | Either coverage is good or nobody is logging misses. Ask M1 anyway; do not congratulate the brief. |
| 1 to 2 | Normal. Fix the one that mattered most; ignore the other. |
| 3 or more | The source set is wrong, not the scoring. Stop tuning `max_items` and re-read `references/sources.md` §3 against what they actually named. |

Each miss must carry **the date it was published and the date the user learned
it**. The gap between those two dates is the useful number: a one-day gap is a
freshness-window problem (`STALE_HOURS` is 24 for morning, 8 for afternoon, 16 for
night); a two-week gap is a coverage problem and needs a source.

### 4.4 Delivery rate — the cheap one people forget

Expected briefs = enabled slots × days. Actual = files in `state/briefs/`.

Count the files by listing the directory (there is no script command for this, and
`briefs produced:` never prints because nothing writes `state/runs.jsonl`).
**Counted.**

Below 80% delivery, stop the review and fix scheduling first
(`references/scheduling.md`). Tuning the composition of a brief that is not
arriving is wasted work. One legitimate exception: deliberate skips under
`references/compositions.md` §8 — a quiet weekend or an afternoon with no delta is
a correct non-delivery and must not be counted as a failure. Say which of the two
the gaps were.

### 4.5 How to log an action without building instrumentation

There is no action-tracking command, and none should be added. Use the existing
`feedback` command with the `good` signal, because **`good` writes nothing to
`config.json`** — it appends to `feedback.jsonl` and prints `recorded: <id> ->
good` with no "applied" line. That makes it a safe event log.

Three note prefixes. This is a closed set; a note without one of these three
prefixes is a comment, not a measurement.

| Prefix | Use when | Example |
|---|---|---|
| `acted:` | The user changed something because of an item | `--signal good --note "acted: switched drafter config 2026-07-14"` |
| `missed:` | The user learned something elsewhere first | `--signal good --note "missed: benchmark contamination, published 2026-07-24, heard 2026-07-25"` |
| `wrong:` | An item was factually wrong or stale | `--signal good --note "wrong: 2.1x figure was 1.6x, arxiv:2607.11111"` |

```bash
python scripts/brief.py feedback --section research --signal good \
    --note "acted: switched drafter config 2026-07-14"
```

`--note` is truncated at 300 characters, so put the date early.

**Use `good` for all three prefixes, including `missed:`.** The tempting choice is
`--signal more` for a miss, and it is wrong: `more` raises `max_items` by 1 and
`weight` by 1 immediately, so logging a miss silently grows the section before
anyone has decided that a bigger section is the fix. Decide first, then apply the
config change as a separate command.

WRONG:

```bash
python scripts/brief.py feedback --section industry --signal more \
    --note "missed the contamination notice"
```

Diagnosis: the config changed as a side effect of taking a note. `industry` is now
one item wider and one weight higher, which may be the opposite of the right fix —
the miss might belong in a new `evals` section, and `industry` might be the
section that is about to be retired.

RIGHT:

```bash
python scripts/brief.py feedback --section industry --signal good \
    --note "missed: benchmark contamination, published 2026-07-24, heard 2026-07-25"
# then, only after the review decides the fix:
python scripts/brief.py add-section --id evals --title "Benchmarks that moved" \
    --provider custom-prompt --briefs morning --max-items 1 --weight 4 \
    --question "Did a benchmark we report against change, leak, or get retired?"
```

### 4.6 Label every number

Two words, used consistently. This is a Gate-4-adjacent habit: a recalled number
presented as a measured one is a fabricated statistic.

| Say | For |
|---|---|
| **counted** | items shown per section, delivery rate, feedback record counts, section count, item ceilings |
| **recalled** | actions, skips, "I already knew that", anything the user answers in the conversation |

WRONG: `Acted-on rate: research 10.3%, releases 4.5%, industry 0%.`
Diagnosis: three decimal-precision rates built on a numerator the user guessed
thirty seconds ago. The precision is invented, and `industry 0%` will be quoted
back as a measurement.

RIGHT: `research: 29 items shown (counted), 3 actions (recalled) — about 1 in 10.
releases: 34 shown (counted), 1 action (recalled). industry: 18 shown (counted),
no actions the user could name.`

---

## 5. Diagnosing a brief the user has stopped reading

The signal is any of: "I've been skimming it", "I stopped opening it", no feedback
records for 14 days while briefs kept being produced, or a Q1 answer of "none of
them".

Do not ask "why?" — the user does not know, and their guess will be "it's too
long" regardless of the real cause. Work the six causes in this order. The order
matters: it is cheapest-to-check first, and cause 1 masks the others.

| # | Cause | The check that confirms it | The fix |
|---|---|---|---|
| 1 | **Too long** | Word count of the last 5 briefs, from `lint`'s header line, at or over budget; or `LEN001` fired | Cut items, lowest weight first, until 60% of budget. Never compress the consequences. |
| 2 | **Too generic** | Pick 5 recent items. Would they read identically for any engineer in the field? | Anchor to projects (`references/personalization.md` §8). An item that names no project, number, or decision gets cut. |
| 3 | **Repeats** | `seen-check` a sample of last week's keys; `DUP001` in `lint` | Fix the key format (`references/sources.md` §9.2). A `title:` fallback key where a stable id existed is the usual cause. |
| 4 | **Wrong time** | Compare the brief's timestamps to `working hours` in `state/profile.md` | Move the schedule (`references/scheduling.md`). A morning brief that lands after the day started is read once and then never. |
| 5 | **No consequences** | Count items in the last 3 briefs that state only an event | Raise the signal floor. Every item needs a consequence clause; the scoring floor is **3 of 6** and items under it do not appear. |
| 6 | **Wrong sections** | Diff `list-sections` against Q1/Q5 answers | Retire the sections that produce nothing (§7). This is the fix of last resort because it is the largest change. |

### 5.1 Two of these worked in full

**Cause 2, too generic.** The check is mechanical: take five items and ask whether
each names a project, a number, or a decision belonging to *this* user.

WRONG item (generic, and it survived scoring because it looks substantial):

```
- New paper on speculative decoding shows strong throughput gains and is worth
  a look if you work on inference (2026-07-26, arxiv:2607.11111).
```

Diagnosis: "strong", "worth a look", "if you work on inference". Every clause is
true of every reader. There is no number and no project, so there is nothing for
the user to do, and after two weeks of items like this the brief is a feed.

RIGHT item, same source:

```
- Speculative decoding with a 0.5B drafter reports 2.1x throughput
  (2026-07-26, arxiv:2607.11111). Both serving-migration candidate stacks
  already support draft models, so this is a config change, not a port —
  worth 30 minutes before Friday's decision.
```

**Cause 5, no consequences.** The check is a count, and `SIG001` (ERROR) already
does it — so if the last three briefs passed `lint` with exit 0, cause 5 is
excluded and you move on. If `lint` was skipped, run it before diagnosing
anything else:

```bash
python scripts/brief.py lint state/briefs/2026-07-27-morning.md
```

Real output on a brief with this fault, three items, three errors:

```
  ERROR SIG001       7  item states an event with no consequence
        - vllm v0.9.4 released.
```

`lint` exits 1 when any ERROR fires and also when any WARN fires without
`--warn-ok`. Exit 2 means the file path is wrong or the store is missing, not that
the brief is bad.

### 5.2 The one wrong move here

WRONG: the user says "I've been skimming it", and the response is to make the
brief shorter.

Diagnosis: shortening is the fix for cause 1 only. Applied to causes 2, 5, or 6 it
produces a shorter brief with the same problem, the user stops reading it a second
time, and the next review has one fewer signal to work with because the item count
is now too small to compute a rate from. Confirm the cause before applying a fix.

---

## 6. Drift detection — five signs the brief became a newsletter

Newsletter drift is gradual and none of the individual steps look wrong. Check
these five at every monthly review. Each has a mechanical check, and each has
either a lint rule or a config change that addresses it.

| # | Sign | Check | Rule or change |
|---|---|---|---|
| 1 | Items are events, not consequences | `lint` the last 3 briefs | `SIG001` (ERROR). If it fires, the drift is already shipped. |
| 2 | Section count grew and items per section did not fall | `validate` exit code; compare item totals month over month | `validate` exits 1 over the ceiling (20/10/17). Apply the displacement rule: `--signal less` on the lowest-weight section for every ADD. |
| 3 | Every item comes from an external source; no local or work state | Count items by provider family in the last 5 briefs | If `tasks`, `calendar`, `repos`, and `mail` are together under a third of items, raise their weights. Only these four are about the user; the rest are about the world. |
| 4 | Items would be identical for any reader in the field | Sample 5 items, apply the §5 cause-2 test | No lint rule catches this. Fix by anchoring to projects; if `state/profile.md` has no current project, that is the actual defect. |
| 5 | Nothing is ever absent — no gap notes, no skipped briefs, in a whole month | Search the last month's briefs for a `Gap:` line; count non-delivered slots | `STATE001` (WARN) is the rule, and its **absence** across a whole month is the signal: real source sets fail sometimes. A brief that is always complete is a brief being padded. Suspect Gate 4. |

Sign 5 is the least obvious and the most reliable. Padding is what a source set
does when it is asked for three items and has one — and a month with no gap note
and no skipped afternoon means either the adapters never failed once, or an item
was invented to fill a section.

WRONG response to sign 1:

> `SIG001` fired on four items, so I softened them — changed "released" to "has
> released, which may be of interest".

Diagnosis: the item was cut-worthy, not phrasing-worthy. Gate 2 says an item that
cannot carry a consequence gets **cut, not softened**, and "may be of interest" is
a hedge with no information — that trades an ERROR for a `SLOP003` WARN and leaves
the brief just as empty.

RIGHT response to sign 1:

> `SIG001` fired on four of nine `releases` items. Three of the four are version
> bumps with no behaviour change and get cut; the fourth changes a default and
> gets a consequence clause. That leaves 5 items against `max_items` 3, which is
> the real finding: `releases` is being asked for more items than it has.

---

## 7. The retirement rule

**A section that has produced no action in 4 weeks gets disabled, not defended.**

Exact conditions, all of which must hold:

1. The section has been enabled for at least 28 days.
2. It showed at least 1 item in that window, or showed 0 — both qualify, and 0 is
   the stronger case (§7.2).
3. The user cannot name a single action they took because of it.
4. It is not one of the five **structural** sections. This is a closed list:
   `priorities`, `calendar`, `mail`, `tomorrow`, `shipped-today`.

Structural sections are exempt from retirement **and** from `--signal less`,
because their item count is set by the user's day rather than by a source: a
calendar section with no actions means the month was quiet, not that they no
longer need to know their meetings, and cutting `mail` from 2 items to 1 hides a
reply that is owed. Every other section — including anything the user added — is
in scope for both. Never extend this list of five during a review; if a section
feels structural and is not on it, that is the section to examine.

Then:

```bash
python scripts/brief.py disable-section --id industry
# industry is now disabled
```

or, when the user gave the instruction rather than the data:

```bash
python scripts/brief.py feedback --section industry --signal off --note "0 actions in 28 days"
# recorded: industry -> off
#   applied to config.json: disabled
```

Both set `enabled: false`. The section stays in `config.json` with its title,
weight, and params intact. **Never delete a section by hand** — deleting loses the
tuning the user did and there is no undo.

Cap: **two retirements per review.** A third qualifying section goes to WATCH with
an ISO date and is retired next review if nothing changed. Gutting four sections
at once produces a brief the user does not recognise, and they will ask for all
four back without knowing which one they actually missed.

### 7.1 Proposing retirement of a section the user added themselves

This is the awkward case, and it is common — a user who asked for a section has a
stake in it. Three rules:

1. **Lead with the count, not the judgment.** "18 items, no actions you could
   name" is a fact they can dispute with a counter-fact. "It isn't working" is an
   opinion they have to argue with.
2. **Say it is reversible, in the same breath.** The objection is loss, and the
   answer is that nothing is lost.
3. **Offer exactly three options, including "leave it".** A closed choice gets a
   decision; an open one gets "let me think about it", which means it stays.

WRONG:

> Your `chips` section isn't pulling its weight — I've turned it off.

Diagnosis: an adjective for evidence, a decision the user did not make, and they
now have to notice the absence and then work out what went missing. If they added
the section, this also reads as overruling them.

WRONG in the other direction:

> I noticed `chips` hasn't produced much, but you asked for it specifically back
> in April so I've left it alone.

Diagnosis: deference is not the same as evidence. The section is spending 2 of the
morning brief's 20 item slots on nothing, and the user never gets told, so it will
still be there at the next review and the one after.

RIGHT:

> `chips` has shown 14 items in 28 days (counted) and you did not name an action
> from any of them. You added it on 2026-04-11, so before I touch it — three
> options:
>
> 1. `off` — disabled, stays in `config.json`, one command to bring back with the
>    same weight and params.
> 2. `less` — down to 1 item and weight 3, so it stops crowding `research`.
> 3. Leave it, and I re-check on 2026-08-24.
>
> If it is the *kind* of item that is wrong rather than the topic, option 4 is to
> change `params` — say what you actually wanted from it and I will narrow the
> question instead of removing the section.

Diagnosis of why this is right: counted evidence, the date they added it
acknowledged without arguing about it, three closed options with "leave it" among
them, and a fourth path for the case where the section was mis-specified rather
than unwanted.

### 7.2 The special case: a section that showed zero items

If a section does not appear in `review`'s per-section list at all, it showed
nothing in the window. That is a **different failure** from a skipped section and
the fix is different:

| Zero items because | Fix |
|---|---|
| The provider has no adapter this session, repeatedly | Not the section's fault. Fix the adapter rung or move the section to `manual`. Check that gap notes were printed — if not, `STATE001` should have fired. |
| The `custom-prompt` question never matches anything | The question is too narrow. Rewrite `params.question` once, then retire it if the next 4 weeks are also empty. |
| The scoring floor of 3 of 6 rejected everything it found | The section's topic does not produce items that clear Gate 2. Retire it. |

Say which of the three it was. "It produced nothing, so I disabled it" is right
for the third case and wrong for the first — retiring a section because its
adapter was missing removes a capability the user still wants.

---

## 8. A worked monthly review

Window 2026-06-29 to 2026-07-26, 28 days. Registry: the 12 defaults from `init`,
plus `chips` (added 2026-04) and `reading` (added 2026-06).

### 8.1 The data

```bash
python scripts/brief.py review --days 30
```

```
Review — last 30 days (since 2026-06-28)

items shown: 188
  releases           34
  research           29
  calendar           27
  priorities         24
  mail               21
  industry           18
  shipped-today      15
  loose-ends         12
  tomorrow            8

feedback:
  2026-07-02  research         good  acted: dropped candidate stack B
  2026-07-09  releases         good  acted: pinned vllm 0.9.3
  2026-07-14  research         good  acted: switched drafter config
  2026-07-18  priorities       good  acted: moved the retry work forward
  2026-07-21  mail             good  acted: replied to the SLA thread
  2026-07-24  research         good  acted: re-ran the Q2 eval baseline
  2026-07-25  industry         good  missed: benchmark contamination, published
  2026-07-26  priorities       good  acted: cut the Friday review

Questions to answer, from references/review.md:
  - Which section produced something you acted on?
  - Which section did you skip every day? (turn it off)
  - What did you learn elsewhere that the brief should have caught?
  - Was the length right?
```

Delivery, counted by listing `state/briefs/`: **71 files against 84 expected**
(28 days × 3 slots) = 85%. Above the 80% floor, so the review proceeds.

Two things not in the output, both found by diffing against `list-sections`:

- `stop-thinking`, `chips`, and `reading` are **absent from the per-section
  list** — each showed 0 items in 28 days.
- The feedback table shows 8 records, which is exactly the printed maximum, so
  `state/feedback.jsonl` was read directly to confirm there were no others.

### 8.2 The rates

| Section | Shown (counted) | Actions (recalled) | Rate | Rule |
|---|---|---|---|---|
| research | 29 | 3 | 1 per 10 | keep — `good` |
| priorities | 24 | 2 | 1 per 12 | structural, exempt |
| mail | 21 | 1 | 1 per 21 | structural, exempt |
| releases | 34 | 1 | 1 per 34 | `less` |
| industry | 18 | 0 | 0 | retire |
| calendar | 27 | 0 | 0 | structural, exempt |
| shipped-today | 15 | 0 | 0 | structural, exempt |
| loose-ends | 12 | 0 | 0 | qualifies, but retirement cap is 2 → WATCH |
| tomorrow | 8 | 0 | 0 | structural, exempt |
| stop-thinking | 0 | 0 | — | retire (§7.2, third case) |
| chips | 0 | 0 | — | qualifies → WATCH |
| reading | 0 | 0 | — | added 2026-06, under 28 days → no decision yet |

### 8.3 The five findings

1. **`releases` is the largest section and the least acted on.** 34 items shown,
   1 action, and that action was pinning a version the user would have hit anyway.
   Rate is 1 per 34, past the 1-per-20 threshold. → `less`.
2. **`industry` produced 18 items and no actions in 28 days.** Its only feedback
   record is a `missed:` — the one industry-shaped thing that mattered arrived
   from a colleague, not from the section. → retire.
3. **`stop-thinking` showed 0 items in 28 days.** Not skipped: the
   `custom-prompt` question ("What is resolved or out of the user's hands?")
   produced nothing that cleared 3 of 6 for a whole month. §7.2 third case. →
   retire. Say which case it was, because "produced nothing" alone would suggest
   an adapter problem.
4. **The miss that mattered was one day late, not uncovered.** Benchmark
   contamination published 2026-07-24, learned 2026-07-25. A one-day gap against a
   24-hour morning window is a coverage gap in the source set, not a freshness
   problem — no existing section watches the benchmarks the user reports against.
   → one ADD, displacing the `industry` slot that finding 2 just freed.
5. **The 13 missing briefs are all afternoons on days with no calendar entries.**
   That is `references/compositions.md` §8 case 2 working as designed — a delta
   brief with no delta is padding. → no change, and say so explicitly so it is not
   re-diagnosed next month.

### 8.4 The exact commands, with their real output

```bash
python scripts/brief.py feedback --section industry --signal off \
    --note "18 shown, 0 actions in 28 days"
```
```
recorded: industry -> off
  applied to config.json: disabled
```

```bash
python scripts/brief.py feedback --section releases --signal less \
    --note "34 shown, 1 action"
```
```
recorded: releases -> less
  applied to config.json: max_items=2 weight=5
```

```bash
python scripts/brief.py feedback --section research --signal good \
    --note "3 of 7 actions came from here"
```
```
recorded: research -> good
```
No "applied" line, because `good` never touches `config.json`. That is what makes
it usable as an event log (§4.5).

```bash
python scripts/brief.py add-section --id evals --title "Benchmarks that moved" \
    --provider custom-prompt --briefs morning --max-items 1 --weight 4 \
    --question "Did a benchmark we report against change, leak, or get retired?"
```
```
added section 'evals' to: morning
  morning now has 7 sections, up to 16 items, budget 400 words
```

`add-section` prints the displacement check itself, and it counts **enabled**
sections only — `industry` was disabled two commands earlier, which is why 8
registered morning sections report as 7. Had the total exceeded the 20-item
ceiling it would have added `that is more items than the word budget fits`, and
the ADD would have needed a second cut before proceeding.

```bash
python scripts/brief.py disable-section --id stop-thinking
```
```
stop-thinking is now disabled
```

```bash
python scripts/brief.py validate
```
```
state is valid: 15 sections, 3 slots
```
Exit 0, and it counts every registered section including the disabled ones —
nothing was deleted. Run `validate` after every review, without exception — it is the only
thing that catches a registry promising more items than the budget renders. When
it exits 1 it says so plainly, and the fix is in the message:

```
1 problem(s):
  the afternoon brief allows 12 items but the 200-word budget fits about 10 —
  lower a max_items or disable a section
```

Resulting morning registry:

```bash
python scripts/brief.py list-sections --brief morning
```
```
id               title                        provider       max w  briefs
priorities       First thing today            tasks          3   10 morning
calendar         Today                        calendar       3   9  morning,afternoon
mail             Needs a reply                mail           2   8  morning,afternoon
research         Research worth your time     research       3   7  morning
industry         Industry                     industry       2   5  morning  DISABLED
releases         Shipped                      releases       2   5  morning
chips            Silicon                      industry       2   4  morning
evals            Benchmarks that moved        custom-prompt  1   4  morning
```

`chips` is still listed and still enabled — it is on WATCH until 2026-08-23, not
retired, because the two-retirement cap was already spent on `industry` and
`stop-thinking`. A WATCH decision changes nothing in `config.json`; the date is
the whole mechanism, so it has to be written down where the next review will read
it.

### 8.5 The delivered review

```
Monthly review 2026-06-29 to 2026-07-26

Counted (review --days 30)
  188 items shown across 9 sections
  3 registered sections showed nothing: stop-thinking, chips, reading
  briefs delivered 71 of 84 (85%); all 13 gaps are afternoons with no delta
  8 feedback records, read from feedback.jsonl (review prints only the last 8)

Recalled
  7 actions: research 3, priorities 2, mail 1, releases 1
  learned elsewhere first: 1 (benchmark contamination, published 2026-07-24,
    heard 2026-07-25 — a one-day gap, so a coverage gap, not a stale window)
  first item was the most important one most days: yes
  projects unchanged this month

Findings
  1 releases   34 shown, 1 action        -> less
  2 industry   18 shown, 0 actions       -> retire
  3 stop-thinking  0 items in 28 days; the question never cleared 3/6 -> retire
  4 no section watches the benchmarks you report against -> add evals, 1 item
  5 13 missing afternoons are correct non-deliveries (compositions.md §8) -> no change

Decisions
  CUT    releases       3 -> 2 items, weight 6 -> 5
  KEEP   research       unchanged; 3 of 7 actions
  ADD    evals          1 item, weight 4, displacing the retired industry slot
  WATCH  chips          re-check 2026-08-23 (0 items in 28 days)
         loose-ends     re-check 2026-08-23 (12 shown, 0 actions; retirement
                        cap of 2 per review is already used)

Net: morning went from 7 enabled sections / 18 items to 7 / 16, ceiling 20.
Night lost stop-thinking: 4 enabled / 11 items, ceiling 17.
validate: exit 0, 15 sections registered (2 disabled, 0 deleted).
```

Read the shape, because it is what a correct review looks like: **two
retirements, one cut, one addition, two things on the clock, and a brief that got
smaller.** Every number is labelled counted or recalled. The one addition names
what it displaced. Nothing was described as strong, weak, or exciting.

Note that section *count* held at 7 while item count fell 18 → 16. That is the
shape to aim for and `references/registry.md` §9 says the same thing: more kinds
of item, fewer of each. A review that cut the section count to 4 and left the item
count at 18 has changed the table of contents and not the reading time.

---

## 9. Review checklist

Ten items, all binary. Answer every one before delivering the review.

1. `review --days 7` (or `30`) was run, and the counts came from it rather than
   from memory.
2. `list-sections` was diffed against the per-section list, so sections that
   showed **0 items** were found.
3. `state/feedback.jsonl` was read directly if there could be more than 8 records.
4. Delivery rate was computed from `state/briefs/`, and gaps were classified as
   correct non-deliveries or as failures.
5. All six questions were asked (four printed by the script, plus Q5 and Q6).
   Monthly: plus M1 to M5.
6. Every number is labelled **counted** or **recalled**.
7. All four decisions are stated — CUT, KEEP, ADD, WATCH — including any that are
   "nothing".
8. At most one ADD, and it names what it displaces. At most two retirements.
9. Every config change was applied with a command, not promised in prose, and
   `validate` was run afterwards and exited 0.
10. The registry is **smaller or equal**, and every WATCH carries an ISO date.

If item 10 fails, say why in one line. A review that grew the brief needs a
reason, and "the user asked for more" is a reason only if something else got cut.
