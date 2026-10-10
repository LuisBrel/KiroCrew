# Brief formatting

This file owns how a brief *looks* — line layout, item anatomy, headers, dates,
numbers, and the gap note. It is loaded in Mode A after `references/compositions.md`
has decided which sections appear, and again before Gate 3 when a lint finding
needs fixing. Composition, scoring, and the word budgets live elsewhere:
`references/compositions.md` and `references/sources.md` §3.

Every rule below is enforced by `scripts/brief.py lint`. Rule ids are cited so a
finding maps to exactly one paragraph here. Run `python scripts/brief.py explain
<RULE_ID>` for the rationale, `--list-rules` for all 21.

---

## 1. The reading context

One person. A terminal window or a plain-text note app. Roughly **90 seconds**.
**Once**, top to bottom, no scrolling back. Probably on a phone for the night
brief.

Six consequences fall directly out of that, and they are the whole file:

| The context | So |
|---|---|
| Plain text renderer, often no markdown at all | `**bold**` may render as literal asterisks. Never rely on it. Never use tables, footnotes, links-with-titles, or block quotes. |
| Read once, top to bottom | The consequence goes in the same line as the fact. A reader who has to look elsewhere has already stopped. |
| 90 seconds | Morning ≤ 400 words, afternoon ≤ 200, night ≤ 350 (LEN001). Over budget means **cut items**, never compress the surviving ones. |
| No scrolling back | One bullet level (FMT002). A hierarchy means the reader must hold a position in their head. |
| Read tomorrow too, from `state/briefs/` | ISO dates only (FMT004), no "recently" (SIG003). A brief is a stored artifact, not a chat message. |
| The reader is competent and busy | No greeting, no sign-off, no re-explaining what they already know (SLOP001). |

**The named failure mode for this whole file:** you are about to write something
that looks correct in a markdown preview — `## Header`, a nested sub-bullet under
a paper, a checkmark next to a done item, "🚀" on a release — and is noise in a
terminal. Format for the terminal.

---

## 2. The rules, each with its lint rule id

Twenty-one rules exist. This file owns the ten below: FMT001-FMT007, SLOP001,
SEC001, and STATE001 (section 7). SLOP001 is here because greeting-and-sign-off is
a layout habit, not a content decision. The other eleven — LEN001, LEN002, SIG001,
SIG002, SIG003, SLOP002, SLOP003, SEC002, SEC003, SEC004, DUP001 — belong to
`references/compositions.md` and `references/sources.md`, and are cross-referenced
here only where a formatting fix must not break them.

### 2.1 FMT001 — no emoji (ERROR)

WRONG
```
Shipped 🚀
- vLLM 0.9.4 ✅ moves the KV block default, so pin it back (github.com/x, as of 2026-07-27).
```
RIGHT
```
Shipped
- vLLM 0.9.4 moves the KV block default from 16 to 32, so pin it back
  (github.com/vllm-project/vllm/releases, as of 2026-07-27).
```
Diagnosis: the emoji carried no information the words did not, and the checkmark
replaced a fact ("merged at 16:12") with a mood.

The linter flags these code point ranges: `U+1F300–1FAFF`, `U+1F000–1F2FF`,
`U+2600–27BF`, `U+FE0F`, `U+1F1E6–1F1FF`. That range set is wider than "emoji" —
it catches these, which weaker models reach for constantly:

| Character | Fires FMT001 | Use instead |
|---|---|---|
| `✓` U+2713, `✗` U+2717 | yes | the word `merged` / `still open` |
| `⚠` U+26A0 | yes | the word `blocked` or the number |
| `★` U+2605 | yes | nothing; ranking is the order |
| `➡` U+27A1, `✨` U+2728 | yes | `->` or nothing |

These are **safe** and useful: `→` U+2192, `->`, `—` U+2014 em dash, `–` U+2013 en
dash, `•` U+2022, `×` U+00D7, `°`, `µ`, `%`, `$`.

### 2.2 FMT002 — one bullet level only (WARN)

Fires on any bullet indented **2 or more spaces**. A `-` at column 0 is the only
list marker in a brief.

WRONG
```
Research worth your time
- Speculative decoding with a 1B drafter
    - 2.1x throughput on 70B
    - only above batch 8
    - loses to plain batching below that
```
RIGHT
```
Research worth your time
- A 1B drafter for speculative decoding reports 2.1x throughput on 70B serving
  above batch 8 and a loss below it, so it does not help your interactive path
  (arxiv.org/abs/2607.11111, as of 2026-07-27).
```
Diagnosis: the nested version made the reader assemble the conclusion from four
fragments. The flat version states it. Three sub-bullets are almost always one
sentence that was not written.

**The wrap is not a nested bullet.** An indented plain line continuing an item is
correct and expected — the parser joins it into one item. Indent continuations by
**2 spaces**; 0 spaces breaks the join and makes the source on line 2 invisible to
SIG002.

```
- vLLM 0.9.4 moves the default KV block size from 16 to 32, which raises memory
  about 8% on short contexts unless you pin it back
  (github.com/vllm-project/vllm/releases, as of 2026-07-27).
```

If a thing genuinely needs a hierarchy, it is a **deep dive** (Mode C), not a
brief item.

### 2.3 FMT003 — at most one emphasis per section (WARN)

Fires when a section's items contain **2 or more** `**...**` spans. Emphasis in a
header does not count; emphasis in items does, summed across the section.

WRONG
```
Shipped
- A **default** moved, so pin it back (github.com/x, as of 2026-07-27).
- Another **default** moved, so pin it too (github.com/y, as of 2026-07-27).
```
RIGHT
```
Shipped
- The KV block default moved from 16 to 32, so pin it back (github.com/x, as of 2026-07-27).
- The CUDA 11.8 wheels are gone, so your 2 build images break (github.com/y, as of 2026-07-26).
```
Diagnosis: two bolds is zero bolds. The numbers `16 to 32` and `2 build images`
do the emphasis for free, and they survive a renderer that shows asterisks
literally.

**Default: use no emphasis at all.** Spend the one allowed span only on a single
word the reader must not miss in the entire brief — typically a deadline in the
morning brief's first section. Zero is a correct brief. One is a decision. Two is
a bug.

### 2.4 FMT004 — ISO dates only (WARN)

Fires on `07/28`, `7/28/26`, `28 July`, `Jul 14`. Does **not** fire on `May 5` or
`July 2026` — so do not treat a clean lint as proof the dates are right.

| WRONG | RIGHT |
|---|---|
| `due 07/28` | `due 2026-07-28` |
| `shipped Jul 26` | `shipped 2026-07-26` |
| `the 28 July freeze` | `the 2026-07-28 freeze` |
| `last Tuesday` | `2026-07-21` |
| `Q3` | `2026-07-01 to 2026-09-30`, or drop it |

Diagnosis of `07/28`: ambiguous between two conventions, and it sorts wrong in
`state/briefs/`, which is where the file lives forever.

### 2.5 FMT005 — no run of 3+ blank lines (WARN)

Fires on 3 or more consecutive blank lines. **Two is legal but wrong**; the house
layout uses exactly one.

The exact vertical layout, and it is not negotiable because the parser depends on
it:

```
Morning brief 2026-07-28  (Europe/Lisbon)
<blank>
First thing today
- item
- item
<blank>
Today
- item
<blank>
Gap: industry unavailable this session.
```

**Do not put a blank line between a header and its first bullet.** The parser
treats a one-word header followed by a blank line as an empty section and SEC001
fires on the title line. Header, then the first `-` on the very next line, every
time.

WRONG (fires SEC001 on line 1, and the cause is 9 lines away)
```
Morning brief 2026-07-28  (Europe/Lisbon)

Shipped

- vLLM 0.9.4 moves the default, so pin it back (github.com/x, as of 2026-07-27).
```
RIGHT
```
Morning brief 2026-07-28  (Europe/Lisbon)

Shipped
- vLLM 0.9.4 moves the default, so pin it back (github.com/x, as of 2026-07-27).
```

### 2.6 FMT006 — no rule between every section (WARN)

Fires when the count of `---` lines is **≥ 2** and **≥ (sections − 2)**. With 6
sections, 4 rules pass and 5 fire. With 3 sections, 2 rules fire.

**Default: zero horizontal rules.** The header already separates. One rule, above
the gap note, is the only defensible use, and it is optional.

WRONG
```
Shipped
- item
---
Industry
- item
---
Needs a reply
- item
```
RIGHT
```
Shipped
- item

Industry
- item

Needs a reply
- item
```
Diagnosis: three rules cost three lines of a 90-second read and communicated a
boundary the blank line already communicated.

### 2.7 FMT007 — no trailing whitespace (WARN)

Nothing after the last visible character on a line. This is the cheapest rule in
the file to satisfy and the one most often left broken because it is invisible in
an editor. Strip it before you write the file; do not wait for the linter.

### 2.8 SLOP001 — no greeting, no sign-off (ERROR)

The brief starts with the title line and **ends with the last item or the gap
note.** Nothing before, nothing after.

Everything in this column fires SLOP001:

| WRONG | Why |
|---|---|
| `Good morning!` / `Hi!` / `Hey —` | A brief is not a letter. |
| `Here's your brief for today` | The filename says that. |
| `Hope you have a great day!` | Costs a line, adds nothing. |
| `Let me know if you want more detail.` | They know. Mode C exists. |
| `That's it for today.` | The end of the file is the end. |
| `Happy Monday` / `Happy reading` | — |
| `Cheers` / `Best` / `Thanks` on its own line | — |

RIGHT — the first two lines and the last line of a real brief:
```
Morning brief 2026-07-28  (Europe/Lisbon)

First thing today
```
```
Gap: industry unavailable this session.
```

Adjacent, same instinct, different rule: `exciting`, `must-read`, `huge`,
`breakthrough`, `game-changer`, `wild`, `the future of`, `worth watching closely`
are SLOP002 (ERROR). `could potentially`, `it remains to be seen`, `time will
tell`, `worth keeping an eye on` are SLOP003 (WARN). Full lists:
`references/sources.md` §3.

---

## 3. Item anatomy

Every item has **five parts**. Four are always present. The fifth is skipped only
for a local provider.

| # | Part | Example | Required |
|---|---|---|---|
| 1 | **The thing** | `vLLM 0.9.4` | always |
| 2 | **The specific** — a number, version, time, or name | `default KV block size from 16 to 32` | always |
| 3 | **The consequence** — what changes *for this reader* | `which raises memory about 8% on short contexts unless you pin it back` | always (SIG001) |
| 4 | **The source** | `github.com/vllm-project/vllm/releases` | external providers only (SIG002) |
| 5 | **The as-of date** | `as of 2026-07-27` | external providers only (SIG002) |

Parts 4 and 5 are skipped for the six **local** providers — `mail`, `calendar`,
`tasks`, `repos`, `health-habits`, `manual` — because a calendar entry has no URL
and never will. They are **required** for `research`, `releases`, `industry`,
`learning`, and `custom-prompt`. A `custom-prompt` section is treated as external:
cite where the claim came from (`per the CI run log, as of 2026-07-28`).

### The consequence clause: use one of these eight openers

SIG001 is pattern-matched, so a correct-sounding phrasing can still fail. Pick
one of these eight. All eight are verified to pass.

1. `which means <effect>`
2. `so you / so we / so it / so that <effect>` — note: `so <noun>` **fails**.
   `so memory grows 8%` fires SIG001; `so it grows 8%` passes. Insert the pronoun.
3. `unless you <action>`
4. `but only <condition>` / `however <condition>` / `though <condition>`
5. `if you <condition>`
6. `which breaks / needs / requires / replaces / raises / drops / affects <x>`
7. `no action needed` — the legitimate way to say an item is closed
8. `before the <date> <event>` / `ahead of the <date> <event>` / `due <date>`

A **schedule item that opens with a time** (`14:00-15:00 release review.`,
`all-day offsite`) is exempt from SIG001 — the time *is* the consequence. Opening
with the name instead (`Release review at 14:00.`) loses the exemption and fires.

### The two acceptable layouts

**One line** — the default. Use whenever the whole item fits in about 100
characters.
```
- Legal retention answer, due 2026-07-30, not started.
```

**Two lines** — the fact on line 1, the consequence and source wrapping onto
line 2, indented **2 spaces**. Three lines is allowed for an external item whose
citation is long. Four lines means the item is a deep dive.
```
- vLLM 0.9.4 moves the default KV block size from 16 to 32, which raises memory
  about 8% on short contexts unless you pin it back
  (github.com/vllm-project/vllm/releases, as of 2026-07-27).
```

Nothing else. No `- **Title** — body`. No `- [tag] body`. No `- body [1]` with
numbered references at the bottom (the reader cannot look down; FMT005 territory).

### 8 worked items

All eight lint clean. Items 1–4 are external and carry parts 4 and 5; items 5–8
are local and do not.

```
1  - A 1B drafter for speculative decoding reports 2.1x throughput on 70B serving
     above batch 8 and a loss below it, so it does not help your interactive path
     (arxiv.org/abs/2607.11111, as of 2026-07-27).

2  - An eval-contamination audit finds 14% of GSM8K test items inside two common
     pretraining mixes, which means your published baseline is not comparable
     (openreview.net/forum?id=abc123, as of 2026-07-26).

3  - PyTorch 2.9.1 drops CUDA 11.8 wheels, so your 2 build images on 11.8 break at
     the next rebuild (github.com/pytorch/pytorch/releases, as of 2026-07-26).

4  - Long-context input price fell from $3.00 to $1.80 per 1M tokens but throughput
     is capped at 20 requests a minute, so your 40M-token nightly batch gets
     cheaper per token and slower per hour (per the pricing page, as of 2026-07-27).

5  - Dana needs a yes or no on the 2026-07-29 deploy window today; she cannot book
     the on-call swap without it.

6  - 14:00-15:00 release review. Prep: the P99 numbers from 2026-07-27.

7  - 11:00 sync moved to 15:30, so it now overlaps the release review by 30 minutes.

8  - Sleep 5h20m on 2026-07-27 against your 7h target, so the 06:00 run is the
     thing to drop.
```

Each has a **wrong twin** and the rule that catches it:

| # | The wrong twin | Fires | Diagnosis |
|---|---|---|---|
| 1 | `- New speculative decoding paper is a must-read.` | SIG001, SIG002, SLOP002 | No number, no source, no consequence — "must-read" was doing all three jobs and none of them. |
| 2 | `- Contamination is a growing problem in evals (openreview.net/forum?id=abc123).` | SIG001, SIG002 | "Growing problem" is a mood. `14%` is the item. No as-of date, so the URL alone did not satisfy SIG002. |
| 3 | `- PyTorch 2.9.1 released Jul 26 (github.com/pytorch/pytorch/releases).` | FMT004, SIG001 | Non-ISO date, and a version bump with no stated effect on this reader is not an item. |
| 4 | `- A provider cut long-context prices, which is exciting for batch jobs (example.com/pricing).` | SLOP002, SIG002 | "Exciting" replaced the number, and the throughput cap that reverses the conclusion is missing. Half a fact is worse than none. |
| 5 | `- Dana emailed about the deploy window.` | SIG001 | States that mail arrived. The item is what the reader must decide and by when. |
| 6 | `- Release review at 14:00.` | SIG001 | Same meeting, but not leading with the time forfeits the schedule exemption. Lead with `14:00`. |
| 7 | `- Your 11:00 moved.` | SIG001 | The new time and the collision it creates are the entire content. |
| 8 | `- Sleep 5h20m last night, well under target.` | SIG001, SIG003 | "Last night" is relative and this file is read tomorrow; "under target" has no number and no action. |

---

## 4. Deltas over states

A count the reader already knows is not information. The **change since they last
looked** is. Morning compares to last night; afternoon compares to this morning;
night compares to this morning. `references/compositions.md` sets the exact
window per slot.

| BEFORE (a state) | AFTER (a delta) |
|---|---|
| `You have 47 unread.` | `3 new since 22:00, 1 needs you: Raj's alarm-mute confirmation, due 2026-07-29.` |
| `4 meetings today.` | `Same 4 meetings, but 11:00 moved to 15:30, so it now overlaps the release review by 30 minutes.` |
| `12 open PRs.` | `2 PRs went stale past 14 days, so both need a rebase before the 2026-07-30 freeze.` |
| `CI is red.` | `CI red since 13:05 on test_streaming, so your 17:00 merge needs a green run first (per the CI run log, as of 2026-07-28).` |
| `The retry-budget branch exists.` | `Retry-budget patch merged at 16:12, so that clears the last blocker on the release branch.` |
| `Error rate is 2.1%.` | `Error rate 2.1%, up from 0.4% on 2026-07-26, so it breaks your SLO.` |

Two traps:

**A delta still needs a consequence.** `Down from 12 to 4 open, so the queue
clears by 2026-07-29` fires SIG001 — `so <noun>` again. Write `so it clears by
2026-07-29`.

**No baseline, no percentage.** `Error rate up 425%` is unusable without knowing
it went from 0.4% to 2.1%. Give both numbers or give neither.

If nothing changed, **say nothing** — do not print `no change` under every
section. If an entire section had no change, drop the header and note it at the
end (section 7).

---

## 5. Times, dates, numbers, units

| Element | Rule | Right | Wrong |
|---|---|---|---|
| Timezone | Named **once**, on the title line, in parentheses, IANA name from `state/profile.md`. Never repeated per item. | `Morning brief 2026-07-28  (Europe/Lisbon)` | `14:00 WEST`, `14:00 local` |
| Clock | 24-hour, `HH:MM`, zero-padded | `09:30`, `16:12` | `9:30am`, `4:12 PM` |
| Range | `HH:MM-HH:MM`, hyphen, no spaces | `14:00-15:00` | `2-3pm`, `14:00 – 15:00` |
| Date | ISO `YYYY-MM-DD`, always (FMT004) | `2026-07-29` | `07/29`, `Jul 29`, `Wednesday` |
| Timestamp | ISO `YYYY-MM-DDTHH:MM:SS` in state; plain `HH:MM` inside a brief for today | `merged at 16:12` | `merged 4 hours ago` |
| Duration | Number + unit, no space for h/m compounds | `5h20m`, `25 minutes`, `250 ms` | `a while`, `quite long` |
| Units | Attached to the number, always | `8%`, `$1.80 per 1M tokens`, `32k context`, `20 requests a minute` | `8`, `cheaper`, `high throughput` |
| Percentage | Always with its baseline or both endpoints | `2.1%, up from 0.4% on 2026-07-26` | `up 425%` |
| Multiplier | `2.1x`, lowercase x, no space | `2.1x throughput` | `2.1 times faster`, `2×` |
| Money | Currency symbol + the unit it is per | `$1.80 per 1M tokens` | `1.80`, `cheap` |
| Version | Exact, as published | `vLLM 0.9.4`, `PyTorch 2.9.1` | `the latest vLLM` |

### No relative time in a stored artifact

A brief is written to `state/briefs/<date>-<slot>.md` and read again during a
weekly review (Mode D). **Every relative time expression is wrong there**, and
SIG003 fires on these: `recently`, `this week`, `last week`, `this month`,
`yesterday`, `just announced/released/shipped/landed`, `currently`, `now
available`, `in recent days`, `a few days ago`, `the other day`.

| WRONG | RIGHT |
|---|---|
| `just released` | `released 2026-07-27` |
| `recently deprecated` | `deprecated 2026-07-14, removal 2026-10-01` |
| `this week's paper` | `posted 2026-07-26` |
| `currently red` | `red since 13:05` |
| `yesterday's numbers` | `the 2026-07-27 numbers` |

Two narrow exceptions, both fine because the title line dates the file: `today`
and `tonight` referring to the brief's own day, and a clock time with no date for
an event on the brief's own day (`merged at 16:12`). `yesterday` is exempt only
when immediately followed by a number, e.g. `yesterday 2026-07-27` — and if you
have the date, just write the date.

---

## 6. Section headers

Six rules:

1. **Plain line, no `#`.** `##` is tolerated by the linter but renders as literal
   hashes in a plain-text note app. Use a bare line.
2. **Sentence case.** First word capitalised, nothing else unless it is a proper
   noun. Not Title Case, and **not** all-lowercase — a header starting with a
   lowercase letter is not recognised as a header and its items get absorbed into
   the section above.
3. **Under 60 characters, and no trailing `.` `!` `?`.** Both break header
   detection; a 61-character header silently becomes `(untitled)`.
4. **No count in the header.** `Research worth your time (3)` — the reader can
   see there are three. The only exception is when the count *is* the news:
   `3 new since 22:00` as an item, not a header.
5. **Use the registry title verbatim.** `state/config.json` owns the wording. A
   header that is not in the registry fires SEC002; sections out of registry
   weight order fire SEC003.
6. **No blank line after the header** (see §2.5).

### The exact wording for the 12 default sections

Copy these strings. Do not improve them — `SEC002` matches on the registry title,
and `SEC003` checks the order below.

| Slot | Order | Header (exact) | id | max items |
|---|---|---|---|---|
| morning | 1 | `First thing today` | priorities | 3 |
| morning | 2 | `Today` | calendar | 3 |
| morning | 3 | `Needs a reply` | mail | 2 |
| morning | 4 | `Research worth your time` | research | 3 |
| morning | 5 | `Shipped` | releases | 3 |
| morning | 6 | `Industry` | industry | 2 |
| afternoon | 1 | `Today` | calendar | 3 |
| afternoon | 2 | `What changed since this morning` | changed | 3 |
| afternoon | 3 | `Needs a reply` | mail | 2 |
| afternoon | 4 | `Drop or reschedule` | drop | 2 |
| night | 1 | `What actually happened` | shipped-today | 5 |
| night | 2 | `Loose ends` | loose-ends | 3 |
| night | 3 | `Tomorrow's one priority` | tomorrow | 2 |
| night | 4 | `Stop thinking about` | stop-thinking | 2 |

Afternoon order is set by weight, and `changed` (8) ties with `mail` (8), broken
by id — so `changed` precedes `mail`. Getting this backwards is the most common
SEC003 finding. If the user has edited `state/config.json`, run
`python scripts/brief.py plan --brief <slot>` and use the order it prints.

**The title line is not a section.** `Morning brief 2026-07-28  (Europe/Lisbon)`
sits on line 1 with no items under it, followed by one blank line. Two spaces
before the parenthesis. This form is verified not to fire SEC001.

---

## 7. The gap note

**Silent degradation is a false claim.** A missing `Industry` section reads as
"nothing happened in the industry today", which is a factual assertion the brief
never checked. STATE001 fires when a registry section for this slot is absent and
no gap marker appears anywhere in the text.

### Format

**One line, last line of the file, after a single blank line.** Start with `Gap:`
or `Not covered:`. List the provider or section names. State what the reader
therefore does not know. End with a period — a gap line with no terminal
punctuation is parsed as a header and fires SEC001.

```
Gap: industry unavailable this session, so no pricing or launch items.
```

Two or three providers on one line:
```
Gap: mail, research and releases unavailable this session.
```

These forms all satisfy STATE001. Pick one:

| Situation | Line |
|---|---|
| No adapter at all this session | `Gap: no mail access this session (Rung 3).` |
| Provider errored or timed out | `Gap: could not reach the repos provider, so late commits are not counted.` |
| Provider ran and returned zero items | `Gap: nothing from industry after the 2026-07-27 window.` |
| Deliberately skipped | `Gap: research skipped, muted in config.json on 2026-07-20.` |
| Partial window | `Gap: repos not reached after 17:00, so late commits are not counted.` |

`Missing: mail, research.` does **not** satisfy STATE001 — the marker words are
`unavailable`, `no <mail|calendar|task|repo> access`, `not reached`, `nothing
from`, `skipped`, `no access this session`, `provider ... failed`, `gap`, `could
not reach`. Use one of them.

### Where it does not go

- **Not** at the top. It is the least important line in the file.
- **Not** as a bullet under the section's own header — `- no mail access this
  session (Rung 3)` fires SIG001, because a bullet is an item and an item needs a
  consequence.
- **Not** spread over one line per provider. One line, all of them.

### The one alternative: keep the header, mark the rung

Legal, and preferable when the user expects that section daily and its absence
would itself be confusing. Indent the note 2 spaces, no bullet marker, em dash
first. Verified clean:

```
Needs a reply
  — no mail access this session (Rung 3)
```

Do this for at most one section per brief. Beyond that, drop the headers and use
one gap line — a brief that is mostly apologies is not a brief.

### What a gap note is not

It is not a place to guess (Gate 4). `Gap: industry unavailable, but there was
probably nothing major.` is a fabricated claim wearing a disclaimer. Say what was
not reached and stop.

---

## 8. Two full worked briefs

Both are raw file contents, exactly as written to `state/briefs/`. Both exit 0
against `python scripts/brief.py lint`. Annotations are to the right of the
listing, not in the file.

### 8.1 Morning — `state/briefs/2026-07-28-morning.md`, 216 words / 400

```
Morning brief 2026-07-28  (Europe/Lisbon)

First thing today
- Land the retry-budget patch before the 14:00 release review; it is the only
  blocker on the release branch and the deploy window closes 17:00.

Today
- 09:30-09:45 standup.
- 14:00-15:00 release review. Prep: the P99 numbers from 2026-07-27, one slide.
- 16:30 1:1 with Raj. No prep needed.

Needs a reply
- Dana needs a yes or no on the 2026-07-29 deploy window today; she cannot book
  the on-call swap without it.
- Legal asked for the retention answer by 2026-07-30, so it can wait until after
  the review.

Research worth your time
- Speculative decoding with a 1B drafter reports 2.1x throughput on 70B serving,
  but only above batch 8; below that it loses to plain batching, so it does not
  help your interactive path (arxiv.org/abs/2607.11111, as of 2026-07-27).
- An eval-contamination audit finds 14% of GSM8K test items inside two common
  pretraining mixes, which means your published baseline is not comparable
  (openreview.net/forum?id=abc123, as of 2026-07-26).

Shipped
- vLLM 0.9.4 changes the default KV-cache block size from 16 to 32, which raises
  memory use about 8% on short-context workloads unless you set it back
  (github.com/vllm-project/vllm/releases, as of 2026-07-27).

Gap: industry unavailable this session, so no pricing or launch items.
```

What each choice is doing:

| Line | Choice | Doing |
|---|---|---|
| 1 | Title, ISO date, timezone once in parentheses, two spaces before it | Dates the artifact for the weekly review; every `14:00` below needs no zone suffix. No `#`, so it reads the same in a terminal and a note app. |
| 2 | Exactly one blank line, then a header with no blank after it | The layout §2.5 requires. A blank after `First thing today` would fire SEC001 on line 1. |
| 3 | `First thing today` — registry title, weight 10, first | SEC002 and SEC003 both check this. |
| 4-5 | Named first action, `14:00`, `17:00`, `only blocker` | The morning brief's whole job in one item. `it is the only blocker` satisfies SIG001 via the `only blocker` marker. |
| 7-10 | Three schedule items, each leading with a time | Time-leading items are SIG001-exempt. `No prep needed.` is the legitimate "no action" form and stops the reader wondering. |
| 12-15 | Two mail items, one urgent and one explicitly deferred | The deferral is information: `so it can wait until after the review` tells them not to think about it, which is worth its 12 words. |
| 17-22 | Two research items, both two or three lines, each with URL + `as of` | Local providers above needed no source; these are external, so SIG002 requires both. `but only above batch 8` is the tradeoff — an item with no downside stated is an item whose downside was not looked for. |
| 24-27 | One release item; `16 to 32` and `about 8%` | Exact numbers instead of "significantly more memory". `unless you set it back` gives the action in three words. |
| 29 | Gap line, last, ends with a period | `industry` is in the registry for morning and absent here, so without this STATE001 fires. |
| all | Zero bold, zero emoji, zero `---`, no nested bullets | FMT001/002/003/006 all clean by having nothing to flag. |

### 8.2 Night — `state/briefs/2026-07-28-night.md`, 162 words / 350

```
Night brief 2026-07-28  (Europe/Lisbon)

What actually happened
- Retry-budget patch merged at 16:12, so that clears the last blocker on the
  release branch before the 2026-07-29 deploy window.
- Two of the four review comments are still open on the KV-cache PR, both about
  the default value, so it does not merge tonight.
- The eval harness run finished with 3 flaky failures in test_streaming, which
  needs a rerun before the numbers are usable.

Loose ends
- Legal retention answer, due 2026-07-30, not started.
- Dana's on-call swap: you said yes at 11:40 but nobody booked it, so it is still
  open.

Tomorrow's one priority
- Get the KV-cache PR merged before the 11:00 freeze; the two open comments are
  the only blocker and the deploy needs it.

Stop thinking about
- The P99 regression was the load generator, not the serving path, so no action
  (per the harness rerun, as of 2026-07-28).

Gap: repos returned nothing after 17:00, so late commits are not counted.
```

What each choice is doing:

| Line | Choice | Doing |
|---|---|---|
| 1 | Same title shape, `night` in the filename | The linter reads the slot from the filename to pick the 350-word budget. Name it `<date>-<slot>.md` or LEN002 fires with "cannot tell which brief this is". |
| 3 | `What actually happened` — past tense | The night brief's distinct tense. A night brief written forward-looking is this skill's most common failure. |
| 4-5 | `merged at 16:12`, then `so that clears` | Clock time, no date needed — the title line dates it. `so that` carries SIG001; `so the release branch is clear` would **fail**, because `so <noun>` is not a recognised connector. Insert `that` or `it`. |
| 6-7 | `Two of the four`, `both about the default value`, `so it does not merge tonight` | Names the shape of the remaining work, not just "PR still open". The reader now knows it is one decision, not two days. |
| 8-9 | `3 flaky failures in test_streaming`, `which needs a rerun` | Exact test name; the reader can act without opening CI. |
| 11-14 | Two loose ends, one with a named cause of the stall | `you said yes at 11:40 but nobody booked it` names *why* it is still open, which is the difference between a reminder and a nag. |
| 16-18 | Exactly one item under `Tomorrow's one priority` | `max_items` is 2, but the section title promises one. One is right. |
| 20-22 | `Stop thinking about`, with `no action` and a source | The section that reduces load rather than adding it. `custom-prompt` is an external provider, so SIG002 requires the `per ... as of ...` citation even though the subject is internal. |
| 24 | Gap line names the window, not just the provider | `after 17:00` tells the reader exactly how much they do not know. |
| all | 162 words against 350 | Under budget is fine and normal. Do **not** pad to fill it — but if you are under 117 words (a third of 350), LEN002 fires, and the honest fix is usually a gap note, not more items. |

---

## 9. A BAD brief, 12 numbered faults

Saved as `2026-07-28-morning-bad.md`. Lints at **12 ERROR, 21 WARN**. Every
numbered fault below was confirmed to fire.

```
 1  # Good morning! Here is your brief 🚀
 2
 3  ## Research Worth Your Time (3)
 4
 5  - **Exciting** new speculative decoding paper — a **must-read**
 6      - the drafter is only 1B params
 7      - benchmarks are on 70B
 8  - Something big landed 07/28, worth keeping an eye on
 9
10
11
12  ## AI News
13
14  ---
15
16  ## Random Section Not In Config
17
18  - It remains to be seen where this goes, recently␠␠␠
19  - Company X released a new model on Jul 14
20
21  ---
22
23  Hope you have a great day! Let me know if you want more detail.
```

| # | Line | Fault | Rule | Fix |
|---|---|---|---|---|
| 1 | 1 | `Good morning!` greeting | **SLOP001** (ERROR) | Delete. Line 1 is `Morning brief 2026-07-28  (Europe/Lisbon)`. |
| 2 | 1 | Rocket emoji | **FMT001** (ERROR) | Delete. Nothing replaces it. |
| 3 | 3, 12, 16 | `##` markdown headers | §6 rule 1 | Bare plain lines. `##` renders as literal hashes in a note app. |
| 4 | 3 | Title Case + `(3)` count in the header | §6 rules 2 and 4 | `Research worth your time` — the exact registry string. |
| 5 | 5 | Two bold spans in one section | **FMT003** (WARN) | Zero bold. Put `2.1x` and `batch 8` in the text instead. |
| 6 | 5 | `Exciting`, `must-read` | **SLOP002** (ERROR, ×2) | Delete both; state the number that made it worth reading. |
| 7 | 6-7 | Sub-bullets indented 4 spaces | **FMT002** (WARN, ×2) | Fold into one flat item; see §2.2 RIGHT. |
| 8 | 5-8, 18-19 | Every item is an event with no consequence | **SIG001** (ERROR, ×5) | Add one of the eight openers from §3. |
| 9 | 8, 19 | `07/28`, `Jul 14` | **FMT004** (WARN, ×2) | `2026-07-28`, `2026-07-14`. |
| 10 | 9-11 | Three consecutive blank lines | **FMT005** (WARN) | Exactly one blank line between sections. |
| 11 | 12 | `AI News` header with zero items | **SEC001** (WARN) | Drop the header; add `Gap: industry unavailable this session.` at the end. |
| 12 | 14, 21 | Two `---` rules for 4 sections | **FMT006** (WARN) | Delete both. Blank lines separate. |

Five more the same file earns, worth knowing because they follow from the same
carelessness:

| Line | Fault | Rule |
|---|---|---|
| 18 | Three trailing spaces | **FMT007** (WARN) |
| 18 | `It remains to be seen`; line 8 `worth keeping an eye on` | **SLOP003** (WARN ×2) |
| 18 | `recently` | **SIG003** (WARN) |
| 16 | `Random Section Not In Config` is not in `state/config.json` | **SEC002** (WARN) |
| 3 | 4 items where `max_items` is 3 | **SEC004** (WARN) |
| 1 | 58 words against a 400 budget — the sources were not reached, and no gap note says so | **LEN002**, **STATE001** (WARN ×2) |
| 23 | `Hope you have a great day` + `Let me know if you want more detail` | **SLOP001** (ERROR ×3) |

The lesson is not "avoid 12 mistakes". It is that **one habit — writing for a
markdown preview and reaching for tone instead of numbers — produces all of them
at once.**

---

## 10. Pre-delivery checklist

Run `python scripts/brief.py lint state/briefs/<date>-<slot>.md` first. Exit 0 is
required (Gate 3); `--warn-ok` exists but is not the standard. Then walk these 12
by eye, because none of them is fully mechanical:

- [ ] **1.** Filename is `<YYYY-MM-DD>-<morning|afternoon|night>.md`. Without the
      slot in the name, the budget cannot be selected and LEN002 fires.
- [ ] **2.** Line 1 is `<Slot> brief <ISO date>  (<IANA timezone>)`. Two spaces
      before the parenthesis. One blank line follows.
- [ ] **3.** Every header is a bare plain line, sentence case, under 60
      characters, no trailing punctuation, **no blank line before its first
      bullet**, and matches `state/config.json` verbatim.
- [ ] **4.** Section order matches `python scripts/brief.py plan --brief <slot>`.
- [ ] **5.** Zero characters outside the safe set in §2.1. Search the text for
      `✓ ✗ ⚠ ★ 🚀 ✨` specifically.
- [ ] **6.** Zero bullets indented 2+ spaces. Every continuation line is indented
      exactly 2 spaces and carries no `-`.
- [ ] **7.** Count `**` pairs. Target is 0. Maximum is 1 per section.
- [ ] **8.** Every date is `YYYY-MM-DD`. Check `May 5` and `July 2026` by hand —
      FMT004 does not catch those.
- [ ] **9.** No relative time survives: `recently`, `this week`, `just shipped`,
      `currently`, `last night`, `yesterday`.
- [ ] **10.** Every external item (`research`, `releases`, `industry`,
      `learning`, `custom-prompt`) has both a source and an `as of <ISO date>`. A
      bare `example.com` with no date does **not** satisfy SIG002.
- [ ] **11.** Every item states a consequence using one of the eight openers in
      §3. Check specifically for `so <noun>` and change it to `so it` / `so that`.
- [ ] **12.** Last line is the gap note if any registry section for this slot is
      absent — one line, starts `Gap:` or `Not covered:`, contains a marker word
      from §7, ends with a period. No trailing whitespace anywhere, no blank line
      run of 3+, no `---` unless there is exactly one.

If the brief is over budget, the fix is **cut the lowest-scoring item**, not trim
words from the survivors. Scoring: `references/sources.md` §3. If the brief is
under a third of budget, the fix is usually a gap note, not more items.
