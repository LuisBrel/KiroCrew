# Scheduling — recurring briefs, and why a scheduled run is not an interactive one

This file owns Mode E: putting one or more of the three briefs on a repeating
schedule, choosing the times, and handling the fact that a run with no human
attached loses most of its integrations. It is loaded when the user says "send me
this every morning", "run this daily", "set up a recurring brief", or when a brief
arrived late or not at all. Composition and length live in
`references/compositions.md`; the gap-note format lives in
`references/formatting.md` §7; the run log lives in `references/state-schema.md` §5.

**The one thing that goes wrong here.** A scheduled brief looks identical to an
interactive one, so the reader trusts it identically — while behind it the mail,
calendar and task adapters were absent and the sections were filled from
yesterday's file. Gate 4 (no invented facts) is the gate that breaks in this mode,
and `scripts/brief.py lint` cannot catch it. Everything below exists to stop that.

**"Send me this every morning" is not a send.** This desk writes a file. Mailing,
messaging, or posting a brief is outbound text and needs Gate H — a human seeing
the exact text and saying yes, once, for that text. Future unseen text cannot be
pre-approved, so a schedule can never carry a standing send permission. Say this
in the first reply, in one sentence, and then set up the file-writing version.

---

## 1. The three ways to schedule

Three, and only three. Pick one; do not blend them.

| # | Way | Survives session end? | Survives reboot? | Integrations available | Setup cost |
|---|---|---|---|---|---|
| **A** | Recurring job created inside the current session, if the harness offers one (a command that re-runs a prompt on an interval) | **No** | No | Same as now — Rung 1/2 if you have them | Seconds |
| **B** | OS-level scheduled task (Windows Task Scheduler, `cron`, `launchd`) that invokes the harness non-interactively | Yes | Yes | **Usually Rung 3 only** — see §3 | 10–20 minutes, and the user must run the setup command themselves |
| **C** | No schedule: the user types "morning brief" when they want it | n/a | n/a | Full — Rung 1/2 | Zero |

### Which is most reliable

**C is the most reliable delivery and produces the best brief.** There is no
machinery to fail silently, and because the session is interactive every adapter
the machine has is present, so mail, calendar and tasks are real instead of
missing. Its only failure mode is human memory, and that failure is visible to the
user the moment it happens.

**B is the most reliable unattended mechanism.** It survives session end, logout
and reboot. It buys unattendedness and pays for it in §3: no adapters, no
questions, no outbound.

**A is not a routine.** A session-scoped job dies when the session ends, and
recurring in-session jobs commonly auto-expire after a fixed iteration count or
time cap. It is a trial mechanism: use it to test whether an 08:37 morning brief
is actually read, for three to five days, and say out loud that it will stop.

### The default recommendation

Give this, in this order, unless the user has already chosen:

1. **Run C for five working days.** No setup. At the end, ask which of the three
   slots they actually read. Usually it is one, not three.
2. **Move that one slot to B.** One schedule, not three. Then read §3 before
   writing it, and tell the user which sections will be missing.
3. **Use A only to trial a time**, and only with the disclosure sentence below.

WRONG: "Done — I've set up a recurring job, so you'll get your morning brief every
day from now on."
Diagnosis: it is way A. It dies with this session and may auto-expire before that.
The user stops checking whether it arrived, so they will not notice for a week.
Two false claims in one sentence: "every day" and "from now on".

RIGHT: "Set up as an in-session job at 08:37. It stops when this session ends, and
it may expire sooner on its own — so treat it as a five-day trial of the time, not
a routine. If 08:37 works, I will give you the Task Scheduler command to make it
survive a reboot."

### For way B: what you may and may not do

- **You may** write out the exact command or the exact settings the user should
  enter, and explain each field.
- **You must not** create, register, or modify an OS scheduled task, install
  anything, or add a dependency to make a schedule work (CONVENTIONS §6). Hand the
  user the command; they run it. If they ask you to run it, that is their call to
  make explicitly, not something a schedule request implies.
- **You must** state the working directory the task needs, because
  `scripts/brief.py` defaults `--root` to `state`, relative to the process's
  current directory. A task started in the wrong directory writes a second, empty
  state store and every dedup check silently passes.

---

## 2. Choosing the time

**Anchor to working hours, not to the clock.** `state/profile.md` carries
`working hours: HH:MM-HH:MM` and `timezone:` (IANA name). Read them first. If
`working hours` is unfilled, the default is `09:00-18:00`
(`references/personalization.md` §2) — use it, and say you assumed it.

### The three formulas

Let `W1` = start of working hours, `W2` = end. The odd-looking offsets are
deliberate: they land on an off-round minute by themselves, so there is no
"then adjust it" step to get wrong. Do the arithmetic; do not round afterwards.

| Slot | Formula | With 09:00–18:00 | Why |
|---|---|---|---|
| Morning | `W1 − 23 min` | **08:37** | Read before the day is decided. After `W1` the first action has already been chosen by whatever landed first. |
| Afternoon | `W2 − 3 h 53 min` | **14:07** | Just under four hours is enough time to act on "drop or reschedule". At `W2 − 1 h` the answer is always "drop it", which is not a decision. |
| Night | `W2 + 3 h 47 min` | **21:47** | After the day is closed, before wind-down. The night brief's job is to let the reader stop thinking. |

Two more worked cases so the formula is not guessed at:

| Working hours | Morning | Afternoon | Night |
|---|---|---|---|
| 09:00–18:00 (default) | 08:37 | 14:07 | 21:47 |
| 10:00–19:00 | 09:37 | 15:07 | 22:47 |
| 07:30–16:00 | 07:07 | 12:07 | 19:47 |

### Why an off-round minute beats `:00`

Three reasons, all concrete:

1. **`:00` is when everything else fires.** Calendar reminders, CI crons, backup
   jobs and other people's automations all land on the hour and the half hour. A
   brief that arrives at 09:00 arrives alongside them and loses.
2. **Machine contention.** A run that starts at 14:00 competes with every other
   `:00` job on the machine for CPU and network, which is exactly when a fetch
   times out and a provider silently drops to a gap line.
3. **It is identifiable.** `08:37` in a timestamp is unambiguously this schedule.
   `09:00` could be anything, which makes a delivery-rate check (§8, and
   `references/review.md` §4.4) guesswork.

Use `:07`, `:17`, `:23`, `:37`, `:43`, or `:47`. Not `:00`, `:15`, `:30`, `:45`.

WRONG: "I'll run it at 07:00 every day — that way it's ready first thing."
Diagnosis: three faults. Not anchored to anything (the user starts at 10:00, so
the brief is three hours stale before they open it, and its 24-hour freshness
window has burned three hours of headroom for nothing). Round minute. And "first
thing" is the model's assumption about their morning, not a fact from the profile.

RIGHT: "Working hours in your profile are 10:00–19:00, so morning fires at 09:37
(Europe/Lisbon) — 23 minutes before you start, on an off-round minute so it does
not land with your calendar reminders."

If the profile has no `working hours` line, do not guess from the user's message
history. Use `09:00-18:00`, which gives 08:37 / 14:07 / 21:47, and say `assuming
09:00-18:00 working hours; say if that is wrong` once, at setup.

### Do not schedule all three

One slot per schedule request unless the user asks for more. Three scheduled briefs
a day is 950 words of reading (400 + 200 + 350) whether or not anything happened,
and the failure mode in SKILL.md — the newsletter trap — arrives fastest when the
brief is produced regardless of demand. Start with the one they asked for.

---

## 3. HEADLESS CAVEATS

This is the section that matters. A scheduled or otherwise non-interactive run is
different from an interactive one in exactly three ways. Each is a rule, not a
consideration.

### Rule 1 — Assume Rung 3 for every interactively-authenticated integration, and probe anyway

Mail, calendar and task adapters usually depend on an authenticated session, an
OAuth flow, or a running client. In a scheduled run those are typically absent, so
the `mail`, `calendar`, `tasks` providers drop to Rung 3 (read-only fetch and local
files) or Rung 4 (nothing but what the user pasted). `repos` often still works,
because a local git repository needs no interactive auth.

Procedure, in order:

1. **Probe before planning.** Check which adapters exist in *this* run. Do not
   carry an assumption from the interactive session where the schedule was set up.
2. **Record the result** in the `runs.jsonl` line as `"gaps": ["mail","calendar"]`
   plus `"source": "scheduled"` (`references/state-schema.md` §5).
3. **Announce the rung in the brief itself**, in the gap line (§4). Silent
   degradation is how a user ends up believing their inbox was checked.
4. **Never fill a missing section from the previous brief, from `seen.jsonl`, or
   from memory.** This is the specific wrong thing you are about to do. An
   unavailable calendar means you do not know today's meetings; yesterday's file
   is not evidence about today.

WRONG — a scheduled 08:12 morning run with no mail, calendar or task adapter:

```
Morning brief 2026-07-28  (Europe/Lisbon)

First thing today
- Answer Dana about the deploy window; she is blocked on it.

Today
- 09:30-09:45 standup.
- 14:00-15:00 release review.

Needs a reply
- No new mail needs a reply.

Research worth your time
- A 1B-drafter speculative decoding paper reports 2.1x throughput on 70B serving,
  but only above batch 8, so it does not help your interactive path
  (arxiv.org/abs/2607.11111, as of 2026-07-27).
```

Diagnosis: three sections were fabricated. `First thing today` and the two
schedule lines came from the 2026-07-27 file; `No new mail needs a reply` is a
positive factual claim about an inbox that was never opened, and it is the worst
line in the brief because it tells the reader to stop worrying. `lint` reports only
`WARN LEN002` and `WARN STATE001` on this file — **exit 1 for the wrong reasons,
and it would exit 0 if the fabrications were longer.** The linter cannot see Gate 4.
You are the only check.

RIGHT — the same run, 183 words, `lint` exit 0:

```
Morning brief 2026-07-28  (Europe/Lisbon)

Research worth your time
- A 1B-drafter speculative decoding paper reports 2.1x throughput on 70B serving,
  but only above batch 8; below that it loses to plain batching, so it does not
  help your interactive path (arxiv.org/abs/2607.11111, as of 2026-07-27).
- An eval-contamination audit finds 14% of GSM8K test items inside two common
  pretraining mixes, which means your published baseline is not comparable
  (openreview.net/forum?id=abc123, as of 2026-07-26).

Shipped
- vLLM 0.9.4 changes the default KV-cache block size from 16 to 32, which raises
  memory use about 8% on short-context workloads unless you set it back
  (github.com/vllm-project/vllm/releases, as of 2026-07-27).

Industry
- A serving vendor cut per-million output-token pricing 30% on its 70B tier,
  which changes the build-versus-buy math for serving-migration above 4B tokens
  a month (vendor pricing page, as of 2026-07-28).

Gap: scheduled run at 08:12, so mail, calendar and tasks were unavailable
(Rung 3) — no inbox, no meetings and no tracker in this brief, and therefore no
named first action. Ask for a live brief before 09:00 if you need one.
```

Note the last clause. The morning brief is required to end with one named first
action (`references/compositions.md` §1). When the providers that would name it are
gone, **say the requirement was not met** rather than inventing an action.

### Rule 2 — Nothing may block. Skip it and report it

There is no one to answer a question, so a question is an infinite wait that ends
in no brief at all. Any step that would ask the user something:

1. Take the deterministic default. Ranking ties break by section `weight`
   descending, then section `id` ascending — same rule the registry uses.
2. Do the work with that default.
3. Put the unanswered question on one `Deferred:` line, **immediately before the
   gap line**, ending with a period. `references/formatting.md` §7 makes the gap
   line the last line of the file, so `Deferred:` goes above it, not after it.
   Same header trap: 60 characters or fewer with no terminal punctuation is parsed
   as a section header and fires `WARN SEC001`. The period fixes it at any length.

At most one `Deferred:` line per brief. Two unanswered questions in one scheduled
run means the run needed a human, so ship the brief and say so in that one line.

```
Deferred: two of these need a paywalled PDF you are signed in to; ask for them
in a live session.
```

WRONG: "I found two items that both look like your top priority — which would you
like me to lead with? Let me know and I'll finish the brief."
Diagnosis: nobody is reading this at 08:12. The brief is never written, the file is
never created, and the delivery-rate check in §8 records a miss with no cause.

RIGHT: lead with the higher-`weight` section's item, ship the brief, and add
`Deferred: two items tied on signal; led with research (weight 7) over releases
(weight 6). Say if you want the other order.`

### Rule 3 — Nothing outbound, at all, with no exception for "it seemed safe"

Gate 5 already forbids a brief from replying to mail, accepting an invite, posting
or closing a ticket. In a scheduled run this hardens: there is no human to see the
exact text, so Gate H can never be satisfied inside the run, so **no outbound
action is possible at all** — not a send, not an accept, not a decline, not a
calendar hold, not a status update.

Writing `state/briefs/<date>-<slot>.md` is local state, not outbound. Emailing the
brief, messaging it, or posting it anywhere is outbound and belongs to the next
interactive session, one approval per exact text.

WRONG: "The 14:00 invite didn't conflict with anything, so I accepted it for you
and noted it below."
Diagnosis: Gate 5 and Gate H both broken, and it happened at 08:12 when no one
could stop it. A brief that acts is no longer a brief.

RIGHT: `- 14:00 invite from Dana is unanswered and does not conflict, so it needs a
yes or no before the 12:00 room release.` The brief proposes; the relevant desk's
approval gate disposes.

---

## 4. The degradation contract for a scheduled run

A scheduled run either delivers a brief that meets all of the following, or
delivers the one-line no-brief note from `references/compositions.md` §8. There is
no third outcome, and "a thin brief" is not one of them.

| # | Must be true | Checked by |
|---|---|---|
| 1 | Title line: `<Slot> brief <YYYY-MM-DD>  (<IANA zone>)`, two spaces before the parenthesis | you (`references/formatting.md` §6) |
| 2 | At least one item that scores **3 of 6** or better (`references/sources.md` §2) | you |
| 3 | Every item states a consequence and, for external providers, a source and an `as of <YYYY-MM-DD>` | `SIG001` ERROR, `SIG002` / `SIG003` WARN |
| 4 | Word count at or under budget — morning **400**, afternoon **200**, night **350** | `LEN001` ERROR |
| 5 | Word count at or over a third of budget — **133** / **66** / **116** — or the shortfall is explained by the gap line | `LEN002` WARN |
| 6 | A gap line naming every registry section for this slot that is absent | `STATE001` WARN |
| 7 | Nothing repeated from the last 30 days unless it changed, and then the change is the item | `DUP001` ERROR |
| 8 | `python scripts/brief.py lint state/briefs/<date>-<slot>.md` exits **0** | the script |
| 9 | One `runs.jsonl` line appended, with `"source": "scheduled"` | you |

### The exit-code trap that will catch you here

Exit codes are `0` clean, `1` findings or a failed gate, `2` a usage error or a
refusal — and **`lint` exits 1 for warnings alone, not just errors.** A headless
brief is often legitimately short, because three or four local sections are
missing, so `WARN LEN002` fires and the run exits 1 with nothing actually wrong.

Do this, in order. Do not skip to step 3.

1. Run `python scripts/brief.py lint state/briefs/<date>-<slot>.md`.
2. **Fix every ERROR.** There is no accepted-warning path for an ERROR: `LEN001`,
   `SIG001`, `SLOP001`, `SLOP002`, `FMT001` and `DUP001` are all blocking.
3. Then look at what is left. If the only WARNs are ones the gap line already
   explains — typically `LEN002`, and `STATE001` if you are still writing the gap
   line — re-run with `--warn-ok`, which exits 0 when there are no ERRORs. Record
   `"lint": "pass-warn-ok"` and the accepted rule ids on the `runs.jsonl` line, so
   the weekly review can see that the shortness was a coverage gap and not a quiet
   day.
4. If an ERROR survives a second attempt, do not deliver the brief. Write the
   one-line no-brief note instead and record `"lint": "n/a"` with
   `"outcome": "no-brief"`.

`--warn-ok` is for warnings you have read and accepted. Using it as the default
invocation defeats `STATE001`, which is the one rule that exists to stop the
failure this whole file is about.

### The gap note for a scheduled run

Same format as any gap note (`references/formatting.md` §7), with two additions
specific to this mode: **name the scheduled time**, and **name the rung**, so the
reader can tell a headless gap from a source that was genuinely quiet.

Use one of these three shapes verbatim, filling the brackets:

```
Gap: scheduled run at 08:37, so mail, calendar and tasks were unavailable
(Rung 3) — no inbox, no meetings and no tracker in this brief.
```
```
Gap: scheduled run, so tasks were unavailable (Rung 3) and stop-thinking was
skipped — your tracker is not checked here.
```
```
Gap: could not reach the industry provider at 08:37, so no pricing or launch
items; everything else ran.
```

Three traps, all verified against the linter:

| Trap | What happens |
|---|---|
| Starting the line `Gaps:` and using no other marker word | `STATE001` still fires. `\bgap\b` does not match the plural. `references/registry.md` covers the full marker list. |
| A gap line of 60 characters or fewer with no terminal period | Parsed as a section header, fires `WARN SEC001`. Always end with a period — that alone fixes it at any length. |
| Writing the gap as a bullet under the section's own header | A bullet is an item, so it needs a consequence: `- no mail access this session (Rung 3)` fires `ERROR SIG001`. |

### The rule that outranks the rest

**Never produce a brief that implies coverage it did not have.** Three forms of
that implication, all of which pass the linter and all of which are wrong:

1. A section header with a reassuring item under it — `Needs a reply` /
   `- Nothing needs a reply.` — when mail was never read.
2. A brief with no gap line whose missing sections happen to be ones the registry
   has for another slot, so `STATE001` does not fire.
3. A gap line that hedges instead of stating — "mail was unavailable, but there
   was probably nothing urgent." That is a fabricated claim wearing a disclaimer.
   Say what was not reached and stop.

---

## 5. Catch-up: a run that was missed or ran late

**A stale brief is worse than no brief.** It is read with the same trust as a fresh
one and its recommendations point at a day that has already moved. So the check is
on the clock at **delivery** time, not at assembly time.

### The lateness table

Lateness = now − the scheduled time.

| Slot | Deliver as-is | Re-assemble local providers, then deliver | Do not deliver; fold forward |
|---|---|---|---|
| Morning | ≤ 30 min | 30 min – 3 h | > 3 h |
| Afternoon | ≤ 20 min | 20 – 90 min | > 90 min |
| Night | ≤ 60 min | 1 – 3 h | > 3 h |

Reasoning, so the numbers are not arbitrary: the morning brief's job is "what do I
do first", and three hours in, that has already been decided by whatever landed
first. The afternoon brief's value is the time left to act on it, which is why 90
minutes is tighter than its 8-hour item window. The night brief is read at
wind-down, and three hours later the reader is asleep.

**On top of the table, the absolute rule:** never deliver a brief whose newest item
is older than the slot's freshness window — morning **24 h**, afternoon **8 h**,
night **16 h**. Check that before the lateness table, because it can fail even a
punctual run if the sources were stale.

- **Deliver as-is** and late by 15 minutes or less: no note.
- **Deliver as-is** and late by 15–60 minutes: one `Late:` line, second line of
  the file, ending with a period.
- **Re-assemble**: re-run only the local providers (`mail`, `calendar`, `tasks`,
  `repos`), keep the external items and their `as of` dates, and say the brief was
  re-assembled and from when the delta is measured.
- **Fold forward**: write nothing for the missed slot. The next brief absorbs it
  and names the gap. Do not backfill a file for a slot that never ran — it corrupts
  the delivery-rate count in `references/review.md` §4.4.

### Never deliver two briefs at once

If the morning run failed and it is now 14:07, produce **one** afternoon brief that
names the morning gap. Two briefs arriving together are read as one long brief,
which blows both word budgets and blurs the two questions — the failure
`references/compositions.md` §1 exists to prevent.

WRONG — the 14:07 afternoon run failed, so the brief is delivered unchanged at 17:40:

```
Afternoon brief 2026-07-28  (Europe/Lisbon)

What changed since this morning
- The release review moved from 14:00 to 16:00, so the deploy window closes before
  the review ends and the tag has to be cut first (calendar, as of 2026-07-28).
- CI went red on the release branch at 13:40, which means the 0.9 tag cannot be
  cut until the flaky streaming test is fixed (local repo, as of 2026-07-28).

Drop or reschedule
- Drop the KV-cache write-up today; it needs the 16:00 outcome first.

Gap: mail unavailable this session (Rung 3), so unread replies are not counted.
```

Diagnosis: 99 words, `lint` exits **0**, every item sourced and dated — nothing
mechanical objects, and it is still wrong. It is 17:40; the 16:00 review has
happened, so "has to be cut first" is advice about a decision the reader already
made, and "Drop the KV-cache write-up today" is a plan for a day that is over.
Nothing in the file tells them it is three and a half hours old. **A clean lint is
not a fresh brief** — that check is yours, on the delivery clock.

RIGHT — re-assembled at 17:40, 125 words, `lint` exit 0:

```
Afternoon brief 2026-07-28  (Europe/Lisbon)

Re-assembled 17:40; the 14:07 scheduled run did not deliver. Delta is measured
from the 08:12 morning brief, not from 14:07.

What changed since this morning
- The release review moved from 14:00 to 16:00 and has finished, so it is the 0.9
  tag that now blocks the 2026-07-29 window (calendar, as of 2026-07-28).
- CI went red on the release branch at 13:40, which means the 0.9 tag cannot be
  cut until the flaky streaming test is fixed (local repo, as of 2026-07-28).

Drop or reschedule
- Drop the KV-cache write-up today; the 16:00 outcome landed too late to use it.

Gap: mail unavailable this session (Rung 3), so unread replies are not counted.
```

The `Late:` form, for a delivery inside the as-is band — verified clean as line 3
of a night brief:

```
Late: scheduled 21:47, delivered 22:31 — 44 min, inside the 60-minute as-is limit.
```

### Do not chain catch-ups

One missed run, one catch-up decision. If three consecutive runs were missed, the
schedule is broken, not the briefs: stop catching up, say which three were missed
and why, and go to §8.

---

## 6. Where a scheduled brief goes

### The path is not a preference

```
state/briefs/<YYYY-MM-DD>-<slot>.md
```

`slot` is exactly `morning`, `afternoon`, or `night`. `scripts/brief.py lint`
determines which word budget to enforce by looking for one of those three words in
the **file's basename first**, then in the **first six lines of the body**. Get the
name wrong and the wrong budget is applied, quietly.

| Path | Slot the linter uses | Result |
|---|---|---|
| `state/briefs/2026-07-28-afternoon.md` | `afternoon` | correct — 200-word budget |
| `state/briefs/brief-2026-07-28.md` | `morning` | **wrong.** No slot in the name, so it falls back to the body — and an afternoon brief whose header reads `What changed since this morning` matches `morning` first. A 380-word afternoon brief passes `LEN001` against 400. |
| `state/briefs/2026-07-28.md` | `morning` | same failure, same cause. |
| `state/briefs/afternoon-brief.md` | `afternoon` | budget correct, but the date is gone, so the weekly review cannot count it. |
| `state/briefs/2026-07-28-daily.md` | none, if no slot word appears in the first six lines either | `WARN LEN002 cannot tell which brief this is; name the file <date>-<morning\|afternoon\|night>.md`, and **no word budget is enforced at all** — `LEN001` cannot fire. |

Rules:

- **One file per slot per day.** A re-assembled run overwrites the file for that
  slot; it does not append and it does not add a `-v2` suffix. Two files for one
  slot double-count in the delivery rate.
- **ISO date, always** (CONVENTIONS §5). Never `07-28`, never `28-07-2026`.
- Append the `runs.jsonl` line after `lint` exits 0, not before
  (`references/state-schema.md` §5).

### How the user actually reads it

A scheduled run has no session to print into, so **the file is the delivery.**
Cover this at setup, not after the first run:

1. Tell the user the exact absolute path once, at setup, and that the newest file
   is always the one with today's date in the name.
2. Tell them the pull-based read: in their next interactive session, asking "catch
   me up" makes this desk read the brief files on disk and print the ones they have
   not seen, oldest first. That is Mode A reading files, not a notification.
3. Do not mail, message, or post the file. §3 Rule 3.

If they want it somewhere else — a note app, a dashboard, a repository — that is a
copy they set up outside this desk, and it reads the same file.

---

## 7. Cost and volume

### The budget per scheduled run

`CONCURRENCY.md` §7 (in this folder) gives `briefing` a typical of 3–4 agents, a peak of 5
concurrent, and a maximum of 12 per invocation. **A scheduled run stays at or below
the interactive budget — never above it.** The reasoning is asymmetric: nobody is
watching a scheduled run, so an agent that hangs, retries, and pulls the machine
down does so unobserved, and the user's only signal is a browser that stopped
responding at 08:37 every morning.

| Slot | Scheduled agent budget | Families to fan out on | Why |
|---|---|---|---|
| Morning | **3** | `research`, `releases`, `industry` | The three external families are genuinely independent. Local sections are file and adapter reads — inline, 0 agents. |
| Afternoon | **0–1** | none by default | It is a delta over local state plus the morning file on disk. One agent only if an enabled `custom-prompt` section needs an external lookup. |
| Night | **0–1** | none by default | `repos` and `tasks` are local. One agent only for an enabled `learning` or `custom-prompt` section. |

That is **5 agents across a whole scheduled day**, against 12 allowed for a single
interactive invocation. Also unchanged from interactive: ≤ 5 concurrent, no
subagent spawns a subagent, each agent returns ≤ 4 KB, each reads ≤ 3 files in
full, and large output goes to a file with only the path returned.

WRONG: "Three scheduled briefs a day, and each one fans out to 5 agents across
research, releases, industry, repos and tasks — 15 agents total, still under the
12-per-invocation cap since they're separate invocations."
Diagnosis: two errors. `repos` and `tasks` are local reads and need no agent at
all — CONCURRENCY §6 says a subagent for a single fetch is pure overhead. And the
per-invocation cap is not a budget to spend three times a day on a machine the
user is also working on.

RIGHT: "Morning fans out to 3 (research, releases, industry). Afternoon and night
run inline — their sections are local. Five agents a day."

### What to cut first, in order

When a scheduled run must shrink — a slow machine, a timeout, repeated failures:

1. **The lowest-weight external family.** Default registry order makes that
   `industry` (weight 5), then `releases` (6), then `research` (7). Cut whole
   families, and gap-note each one.
2. **The refuter agent**, if one was planned. Adversarial verification is worth its
   cost when the user might repeat a claim; in a run they have not read yet, defer
   it to the deep dive (`references/sources.md` §8).
3. **`max_items` by 1** on each surviving external section. This costs coverage,
   not analysis.

Never cut in this order instead: never drop the consequence clauses to fit more
items (SKILL.md — three items with consequences beat nine headlines), never lower
the signal floor below **3 of 6**, and never skip the `lint` step to save time.

---

## 8. Turning it off

### Stopping cleanly

1. **Stop it at the layer that created it.** A way-A in-session job is cancelled in
   the session that owns it. A way-B OS task is removed with the same OS tool that
   registered it. You do not know which one is running unless it is written down —
   ask, or read the note in step 4.
2. **Give the exact removal command or UI path**, and do not run it yourself unless
   the user says to. Same boundary as setup (§1).
3. **Leave `state/` alone.** Stopping a schedule is not a reset. Keep
   `config.json`, `profile.md`, `seen.jsonl`, `feedback.jsonl` and every file in
   `briefs/`. Deleting `seen.jsonl` in particular means the first on-demand brief
   repeats a month of items and fires `DUP001` on none of them.
4. **Write the stop down.** No script command records schedule changes, so add one
   line to `state/profile.md`, which is the hand-edited file:
   `schedule: morning 08:37, stopped 2026-07-28 (was an OS task named brief-morning)`
5. **Confirm what changes for the user**, in one sentence: on-demand briefs are
   unaffected and will be better, because an interactive session has the adapters a
   scheduled run did not.

WRONG: "Removed the schedule and cleared out the old state so you're starting
fresh."
Diagnosis: it deleted history nobody asked to delete. `seen.jsonl` is the only
reason the next brief is not a re-run of last month, and `briefs/` is the input to
the weekly review.

RIGHT: "The Task Scheduler entry is what to remove — run `schtasks /Delete /TN
brief-morning` yourself, or delete it in Task Scheduler under that name. I left
`state/` untouched, so the brief files and the seen-item history stay and on-demand
briefs will not repeat anything. Noted the stop date in `state/profile.md`."

### The three signs a schedule should be abandoned for on-demand

Any one of these is enough. Say the sign, say the number, and propose way C.

| Sign | The number that confirms it | Why a schedule cannot fix it |
|---|---|---|
| **1. It is not arriving** | Delivery rate under **80%** over 14 days, after excluding the deliberate skips in `references/compositions.md` §8 (`references/review.md` §4.4) | Something in the environment is unreliable and invisible. Tuning the composition of a brief that does not arrive is wasted work. |
| **2. It is structurally incomplete** | **3 or more consecutive** scheduled runs where `mail`, `calendar` and `tasks` were all at Rung 3 | The sections that make a brief personal are exactly the ones a headless run cannot reach. What is left is a newsletter — SKILL.md's first named failure mode. |
| **3. It is not being read** | **14 days** with no feedback record while briefs kept being written (`references/review.md` §5) | The file is arriving and being ignored. A schedule produces more of what is not read; an on-demand brief is only produced when it is wanted. |

The proposal to make, in one sentence: "The 08:37 run has landed 9 of the last 14
days, and mail and calendar were missing in 7 of those 9, so it is a newsletter
with your name on it. Stop the schedule and ask me for a morning brief when you
want one — same brief, with your inbox and calendar in it."
