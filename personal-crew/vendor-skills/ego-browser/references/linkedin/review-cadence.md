# Review Cadence — Mode E

Periodic, aggregate review of the desk: what shipped, what drew credible readers, whether the voice is drifting, and what to retire.

## When to use

Triggers: "review my last week/month", "how's the desk doing", "weekly retro", "monthly retro", "am I repeating myself", "is my voice drifting", quarter boundary, or the cadence table in §1 showing a review is due (there is no `due-reviews` command).

Mode E is **aggregate and periodic**. It reads state; it does not write posts or replies. Anything per-post or per-comment — a sweep, a triage, a reply, a single correction — is Mode D, `references/linkedin/engagement.md`.

Mode E produces exactly one artifact per run: a written report, pasted into the conversation and saved to `../../data/linkedin/retros/<YYYY-MM-DD>-<weekly|monthly|quarterly>.md`. It may also update `../../data/linkedin/saturation.md`, `../../data/linkedin/voice-profile.md`, and append to `../../data/linkedin/ideas.jsonl`. It never publishes anything.

## Preconditions

| # | Precondition | How |
|---|---|---|
| 1 | State store exists | `python tools/linkedin/state.py init` |
| 2 | Voice profile loaded | Read `../../data/linkedin/voice-profile.md` in full |
| 3 | Constitution loaded | Read `references/linkedin/voice.md` §2 and §4 before any drift audit |
| 4 | Rubric loaded | Read `references/linkedin/quality-gate.md` before any voice-drift scoring — use its rubric exactly as written, do not invent a scale |
| 5 | Engagement swept | Any post older than 7 days with no `t+7d` row in `../../data/linkedin/engagement.jsonl` has incomplete data. Run the Mode D sweep first, or mark that post `data: incomplete` in the report. Never fill a gap by guessing. |

If there are fewer than 3 posts in the window, say so and run the checklist anyway — a short report is fine, a fabricated one is not.

---

## 1. Cadences

| Cadence | Budget | Runs | Reads | Writes |
|---|---|---|---|---|
| **Weekly** | 15 min | Same weekday each week (default Friday) | `posts.jsonl`, `ideas.jsonl`, `engagement.jsonl`, `corrections.jsonl`, `saturation.md` — last 7 days | `../../data/linkedin/retros/<date>-weekly.md`, `saturation.md`, `ideas.jsonl` |
| **Monthly** | 40 min | First run after the 1st of the month, covering the prior calendar month | Everything the weekly reads, full month + prior month for comparison, plus `../../data/linkedin/drafts/*.txt` for the 3 sampled posts and prior monthly retro | `../../data/linkedin/retros/<date>-monthly.md`, `saturation.md`, `voice-profile.md`, `ideas.jsonl` |
| **Quarterly** | 60 min | First run after a quarter boundary (Jan/Apr/Jul/Oct) | Three monthly retros, all of `posts.jsonl` and `engagement.jsonl` for the quarter | `../../data/linkedin/retros/<date>-quarterly.md`, `saturation.md`, `voice-profile.md` |

Same constraint as Mode D: **you cannot run yourself on a timer.** Say so once:

> I can't trigger this on a schedule. Ask for "weekly retro" on your chosen day, or set a recurring reminder. If your setup has a recurring-task facility, point it at "run linkedin weekly retro".

### Commands

```bash
python tools/linkedin/state.py stats                                          # this month, archetype mix, top subjects, ideas by status, corrections
python tools/linkedin/state.py list posts --since 2026-07-21 --limit 0 --format json   # the window's posts (set --since to the window start)
python tools/linkedin/state.py list posts --metrics --since 2026-07-21 --limit 0 --format json   # their metrics observations
python tools/linkedin/state.py list engagement --since 2026-07-21 --limit 0 --format json        # the window's comments
python tools/linkedin/state.py rotation-check                                 # the last archetypes and the rotation gate
python tools/linkedin/state.py saturation-check --subject "<subject>"         # cooldowns for one subject (add --company, --hook-pattern)
python tools/linkedin/state.py list ideas --status pitched --limit 0 --format json   # the open backlog; reader-sourced ones have discovered_via=engagement
python tools/linkedin/state.py due-sweeps                                     # posts whose engagement sweep is overdue
```

There is no windowed `report`, prior-period delta or ledger command: compute those from the JSON above, and report which numbers were computed by hand.

**Never invent a metric.** Missing value in the report is `n/a (not logged)`.

---

## 2. The weekly retro

Numbered procedure. Do all nine steps in order, then emit the template.

1. **Window.** Fix the window as the last 7 calendar days ending today. State the exact dates in the report.

2. **Shipped vs planned.** Count rows in `posts.jsonl` inside the window. Compare to the plan (the "change for next week" line and any planned count from the previous weekly retro; if none exists, planned = "not set"). Report both numbers and the gap. Do not editorialize about the gap; one sentence on the cause.

3. **Archetype distribution and rotation compliance.** `python tools/linkedin/state.py rotation-check` (last posts and the gate), plus `python tools/linkedin/state.py list posts --limit 10 --format json` for the last ten archetypes. Check the two rotation rules from `references/linkedin/desk.md`:
   - No archetype three times in a row.
   - At least one of every four consecutive posts is archetype 7 (**The Quiet Release**) or 8 (**The Correction**).

   Report `PASS` or `VIOLATION` with the offending sequence. If a violation exists, the "one change" in step 9 must be the fix. If the last three posts contain no 7 or 8, the next post is **required** to be a 7 or 8 (so at least 1 in every 4 posts is) — state that as a hard constraint for next week, not a suggestion.

4. **Subject and company saturation.** Run `python tools/linkedin/state.py saturation-check --subject "<subject>" --company "<company>"` for each subject and company posted in the window. Flag any breach of the cooldown rules in §5. List every subject and company that is currently cooling down, with the date it clears.

5. **Credible-practitioner comments.** For each post in the window, pull from `engagement.jsonl`: total comments, `credible=yes` count, `credible_ratio`, and the list of `commenter_context` for the credible ones. Rank posts by `credible_comment_count`, then `credible_ratio`, then impressions — that order, per `references/linkedin/engagement.md` §7. Name the top post and the bottom post and, in one sentence each, the likely reason.

6. **Claims that got challenged.** From `engagement.jsonl`, every row with `comment_class` in `disagree_evidence` or `correction_valid`. For each: the claim, who challenged it, and the outcome — `held`, `narrowed`, or `wrong`. A claim that was challenged and held is the best signal in the report; say which claim it was.

7. **Corrections issued.** From `corrections.jsonl` in the window: count by `severity`. Flag any row with `severity` in {`thesis`, `harmful`} that has no corresponding archetype-8 post published yet — that is an open debt and it goes at the top of next week's plan.

8. **Ideas backlog health.** From `ideas.jsonl`: open ideas count, how many are `discovered_via=engagement`, how many are past `expires` (21 days; stale — either use or kill them), and whether the backlog covers at least 2 distinct archetypes. Thresholds:
   - Fewer than 5 open ideas → next week's change is a Mode A discovery run (`references/linkedin/discovery.md`).
   - Zero `discovered_via=engagement` ideas across two consecutive weeks → the posts are not provoking practitioners; treat as a voice-drift signal (§4, "specifics getting vaguer").
   - More than 20 open ideas → prune. Kill the ones that failed the six-months test (`references/linkedin/voice.md` §7).

9. **One change.** Exactly one concrete, checkable change for next week. Not a theme. Not three things. If step 3 flagged a violation or step 7 flagged an open debt, that is the change — no discretion.

   - Bad: "focus more on quality and try to be more specific."
   - Good: "Next post is archetype 7. Subject must be outside inference serving — chips or robotics — because 3 of the last 4 were inference serving."

### Weekly report template

Copy this exactly. Replace bracketed slots. Keep `n/a (not logged)` where data is missing.

```
LINKEDIN DESK — WEEKLY RETRO
Window: [YYYY-MM-DD] to [YYYY-MM-DD]

SHIPPED
Posts: [n] shipped / [n or "not set"] planned. [one sentence on the gap]
[slug] — archetype [n] — [subject] — [impressions] imp / [n] comments / [n] credible
[slug] — ...

ROTATION
Last 10 archetypes (oldest→newest): [4, 1, 6, 2, 7, ...]
No-three-in-a-row: [PASS | VIOLATION: <sequence>]
7-or-8 in last three: [PASS | VIOLATION — next post must be 7 or 8]

SATURATION
Cooling down: [subject — clears YYYY-MM-DD] · [company — n/2 in the last 30 days]
Breaches: [none | <rule>: <detail>]

WHO SHOWED UP
Best post by credible comments: [slug] — [n] credible of [n] total.
  Notable: [headline], [headline]
Weakest: [slug] — [n] credible of [n]. Likely cause: [one sentence]

CLAIMS UNDER FIRE
[claim] — challenged by [headline] — [held | narrowed | wrong] — [one line]

CORRECTIONS
minor [n] · number [n] · thesis [n] · harmful [n]
Open correction debt: [none | <slug>: needs archetype-8 post]

BACKLOG
Open ideas: [n] ([n] from engagement, [n] past expires (>21d)). Archetypes covered: [list]
Action: [none | discovery run | prune n stale]

ONE CHANGE FOR NEXT WEEK
[single concrete change, with the constraint stated]
```

---

## 3. The monthly retro

Run the entire weekly procedure over the calendar month first, then add steps 10–14.

10. **Voice-drift audit.** Sample exactly 3 posts from the month: the first shipped, the one with the highest impressions, and one chosen at random from the rest. If fewer than 3 posts shipped, sample all of them and say so.

    For each sampled post: read its text in `../../data/linkedin/drafts/<slug>.txt`, score it with the rubric in `references/linkedin/quality-gate.md` exactly as that file defines it (per-law scores plus the AI-tell audit). Record the score as `<total>/<max>` and the per-law breakdown. Convert to a percentage for month-over-month comparison, and compare against the previous monthly retro's percentages.

    Then run **both** drift checks — one for each direction. Flag both; they are equally disqualifying.
    - **Hype drift:** any word from `references/linkedin/voice.md` §4b, any banned opener from §4a, any structural pattern from §4c, any unsourced superlative, any adjective doing a number's job.
    - **Cynic drift:** count how many posts in the month were net-negative in conclusion. If more than 3 of every 4 posts conclude "this is worse than claimed", the desk has become a critic brand — which `references/linkedin/voice.md` §1 names as its own cliché. The 7-or-8 rotation rule exists to prevent this; if rotation passed but the tone is still uniformly negative, the archetype-7 posts are being written as disguised criticisms. Say that explicitly.

    Report: per-post score, month-over-month delta, and named instances of each drift signal (§4) with the exact offending phrase quoted.

11. **Did the beat move.** Independent of the posts: what actually changed on this beat in the month — new models, pricing changes, hardware availability, a repo that became load-bearing, a benchmark that got retired, a regulatory or licensing shift. 3–6 bullets, each with a source URL and retrieval date. Then one line: **did the desk cover the things that mattered, or the things that were easy to find?** If the beat moved somewhere the desk never went, that is next month's discovery focus.

12. **Hit/miss analysis.** Build a table: archetype × subject → `credible_comment_count`, `credible_ratio`, impressions. Look for patterns across at least 3 posts before naming one; with fewer than 3 posts sharing a cell, write `insufficient data` and stop.

    > **Warning — do not over-fit to impressions.** Impression counts on LinkedIn are dominated by algorithm behavior, posting time, follower composition, and whether the post carried a link — none of which are the voice. A post can 3x its impressions by getting worse. If the highest-impression post of the month scored lowest on the rubric, say that out loud in the report and rank by credible comments anyway. Never convert an impressions pattern into a voice change. The only metrics allowed to change the writing are rubric scores and credible-practitioner comment quality.

    Also check the inverse: a post with low impressions and high credible-comment ratio is a success and should be repeated, not "fixed".

13. **Voice-profile update.** Re-read `../../data/linkedin/voice-profile.md`. Update it if, during the month, any of these changed:
    - The user's role, employer, or team (changes Gate 5 scope — this is the highest-priority update).
    - What the user can credibly claim first-hand: a system they now operate, a scale they now run at, a paper they published, a model they trained, hardware they now have access to.
    - Topics they now avoid, or a new conflict of interest (vendor relationship, advisory role, investment).
    - Authority that expired: "I ran X in production" stops being true after they stop running X. Downgrade it to "I ran X through 2026-Q2".

    Ask the user to confirm any change before writing it. Log the edit with a date line at the bottom of `voice-profile.md`. If nothing changed, write `voice-profile: no change` in the report — do not skip the step silently.

14. **Carry-forward.** List the previous month's changes and mark each `done`, `partial`, or `dropped`. A change that was dropped twice gets killed at the quarter (§6).

### Monthly report template

```
LINKEDIN DESK — MONTHLY RETRO
Month: [YYYY-MM] · Compared to: [YYYY-MM]

[--- full WEEKLY RETRO template, aggregated over the month ---]

VOICE DRIFT AUDIT
Sampled: [slug] (first) · [slug] (top impressions) · [slug] (random)
[slug]: [total]/[max] = [n]% — prev month avg [n]% — delta [+/-n]
  Per-law: L1 [x] L2 [x] L3 [x] L4 [x] L5 [x] L6 [x] L7 [x]
[slug]: ...
Hype drift: [none | signal — quoted phrase — post slug]
Cynic drift: [n] of [n] posts net-negative. [PASS | FLAG]
Signals fired (see §4): [signal — corrective action taken]

DID THE BEAT MOVE
- [what changed] — [url] — retrieved [YYYY-MM-DD]
- ...
Covered the things that mattered? [yes/partly/no — one sentence]
Next month's discovery focus: [area]

HIT / MISS
archetype × subject → credible comments / ratio / impressions
[6 × inference-serving] → 5 / 0.42 / 9,100
[1 × chips] → 1 / 0.11 / 22,400
Pattern (≥3 posts only): [statement | insufficient data]
Over-fit check: highest-impression post was [slug], rubric [n]% — [aligned |
  DIVERGENT: ranking by credible comments instead]

VOICE PROFILE
[no change | updated: <field> — <old> → <new> — confirmed by user YYYY-MM-DD]

CARRY-FORWARD
[last month's change] — [done | partial | dropped]

ONE CHANGE FOR NEXT MONTH
[single concrete change]
```

---

## 4. Voice-drift signals

Check every signal at the monthly audit. Any one firing requires the corrective action, not a note.

| Signal | Concrete symptom (how to detect) | Corrective action |
|---|---|---|
| **Hype words creeping back** | Any `references/linkedin/voice.md` §4b word appears in a published post, or the linter's WARN count per post rose vs. last month | Re-read §4b before the next draft. Add the specific words found to a "recently caught" line in `../../data/linkedin/saturation.md`. Next draft gets a manual §4b pass before the linter. |
| **Cynic drift** | More than 3 of 4 consecutive posts conclude the subject is worse than claimed; or the last two archetype-7 posts contain a "but" that reverses the praise | Next post is archetype 7, praise-only: specific credit plus one constraint, no reversal. If you cannot find something to praise on this beat, the discovery process is only sampling controversy — fix `references/linkedin/discovery.md` inputs. |
| **Posts getting longer** | Median character count up more than 20% vs. last month, or any post over 1,600 chars (`references/linkedin/voice.md` §5 working range 900–1,600) | Cut the next post to under 1,300. Apply the delete-the-first-line test (§7 of voice.md) twice. Length usually means two ideas in one post — split it. |
| **Specifics getting vaguer** | Count checkable specifics per post (numbers with units, quoted clauses, section/line refs). Down vs. last month, or any post at exactly 1 | Next post requires 3 checkable specifics minimum, one of which is a direct quote from a primary source with its location. Also check `discovered_via=engagement` idea count — vague posts stop generating leads. |
| **Archetype monoculture** | Fewer than 4 distinct archetypes in the last 8 posts | Ban the two most-used archetypes for the next 2 posts. Pull an idea from `ideas.jsonl` that maps to an unused archetype; if none exists, run Mode A. |
| **Hook-pattern reuse** | The same opening move (open-on-a-price, open-on-a-quoted-clause, open-on-a-benchmark-row) in 2 of the last 5 posts | Log the pattern in `../../data/linkedin/saturation.md` and pick a different one. Cooldown rule in §5. |
| **Steel-man becoming a token sentence** | The steel-man block is under 12 words, or reduces to "sure, there are tradeoffs", or is immediately reversed with "but" in the same sentence | Rewrite the next steel-man as a standalone paragraph that would make the other side nod (`references/linkedin/voice.md` Law 4). Test: could you post the steel-man alone and have its holder agree with it? |
| **Increasing hedging** | More than 3 hedges per post ("might", "could", "perhaps", "it seems", "arguably", "somewhat") or a hedge inside the hook | Labelled uncertainty (Law 5) is one explicit statement of what you do not know, not a hedge on every clause. Convert each hedge into either a stated fact with a source or one sentence naming the unknown. Delete the rest. |
| **Correction rate at zero** | Zero corrections logged for two consecutive months while shipping ≥8 posts | Not a win. Either claims got vaguer (see above) or corrections are not being logged. Re-audit two posts against their briefs for uncorrected errors. |
| **Engagement-bait relapse** | A post ends in a question, or contains "thoughts?", "agree?", or a "P.S." hook | Law 6 violation that got past Gate 3. Report it as a linter gap and note the exact string so `tools/linkedin/lint_post.py` can be extended. |

---

## 5. Saturation ledger maintenance

`../../data/linkedin/saturation.md` is the memory that prevents self-repetition. Update it at every weekly retro, and immediately after any post ships. Format:

```
# Saturation log

## 1. Subjects (14-day cooldown per subject)

| subject_key | last posted | post slug | cooldown clear on |
|---|---|---|---|
| inference-serving-cost | 2026-07-24 | 2026-07-24-serving-cost-per-token | 2026-08-07 |
| agent-retry-semantics | 2026-07-17 | 2026-07-17-agent-retry-cost | 2026-07-31 |
| robot-teleop-datasets | 2026-06-29 | 2026-06-29-teleop-dataset-size | cleared |

## 2. Companies (2 or more posts in a trailing 30 days = blocked)

| company_key | posts in last 30 days | most recent | slugs |
|---|---|---|---|
| vendor-a | 2 (AT LIMIT) | 2026-07-24 | 2026-07-24-serving-cost-per-token, 2026-07-08-license-clause-2 |
| vendor-b | 1 | 2026-07-17 | 2026-07-17-agent-retry-cost |

## 3. Hook patterns (last 5 posts)

| hook_pattern | count in last 5 | most recent slug | posts since |
|---|---|---|---|
| price_comparison | 1 | 2026-07-24-serving-cost-per-token | 0 (BLOCKED) |
| license_clause | 1 | 2026-07-08-license-clause-2 | 2 (BLOCKED) |
| number_first | 0 | 2026-06-24-benchmark-row | 5 (available) |

## Recently caught (words/patterns the drift audit found)
2026-07-27: "seamless" caught in draft 2026-07-24-agent-retry-cost pre-lint

## Retired at quarter (see §6)
[quarter] [archetype/subject/hook] — [why] — replaced by [what]
```

### Cooldown rules

| Rule | Threshold | Check | On breach |
|---|---|---|---|
| Subject cooldown | 14 days between posts on the same subject | Compare candidate subject to the Subjects table before Gate 1 | Pick a different idea, or reframe so the subject genuinely differs (a different mechanism, not a different adjective). Rewriting the same finding is a breach even with a new hook. |
| Company cap | 2 posts per company in a trailing 30 days | `saturation-check --company` (the Companies table is a hand copy) | Do not ship a third. No exception: `--archetype 8` overrides only the 14-day subject and company cooldowns, not this count. |
| Hook-pattern cooldown | No hook pattern reused within 5 posts | Compare the candidate hook's pattern to the Hook patterns table | Rewrite the hook using a pattern with `posts since >= 5`. `references/linkedin/voice.md` §6 has replacement moves. |

Mechanics:
- **Subject granularity:** a subject is the mechanism or artifact under discussion, not the company and not the archetype. "Vendor A's new price" and "Vendor B's new price" are the same subject (`inference-pricing`) if the finding is the same shape. Name subjects in `kebab-case` and reuse existing names rather than minting near-duplicates.
- **Hook pattern granularity:** name the *move* with a `references/linkedin/state-schema.md` 9b id, not the words — `price_comparison`, `quote_from_source`, `number_first`, `correction_admission`, `config_default` (`add-post` refuses any other value). A config-default opener (post-anatomy.md H4) is `config_default`. An old-paper opener has no id of its own: name its dominant move per 9b, or add an id to 9b and `HOOK_PATTERNS` first. Two posts opening on different prices are the same pattern.
- Every ledger row carries dates. A row with no date is unusable; fix it at the next weekly retro.
- If `python tools/linkedin/state.py saturation-check` and the markdown ledger disagree, the JSONL-derived output wins and the markdown gets corrected — `posts.jsonl` is the source of truth.

---

## 6. Quarterly kill-list

Once per quarter, after the monthly retro for the quarter's last month. Budget 60 minutes. Purpose: remove things that stopped working, and name the replacement. A kill with no replacement is deferred, not executed.

Procedure:

1. **Assemble the evidence.** Over the quarter, for each archetype, subject family, and hook pattern used at least 3 times, compute median `credible_comment_count` and median `credible_ratio`. Fewer than 3 uses → `insufficient data`, not eligible for killing.

2. **Apply the kill criteria.** A candidate is killed if **either**:
   - Its median `credible_ratio` is under half the quarter's overall median, across at least 3 uses; or
   - It fired a §4 drift signal in 2 of the quarter's 3 monthly audits.

   Impressions are not a kill criterion. Ever.

3. **Name the replacement.** For each kill, state what takes its place and how it differs mechanically:
   - Archetype killed → which archetype absorbs those stories. Note: archetypes 7 and 8 can never be killed; the rotation rule in `references/linkedin/desk.md` requires them. If 7 or 8 is underperforming, the problem is execution — fix it per §4 cynic drift.
   - Subject family killed → the adjacent subject that inherits the attention, with 2 seed ideas appended to `ideas.jsonl`.
   - Hook pattern killed → the replacement move, with one written example hook (~2 lines, publishable quality).

4. **Kill the stale backlog.** Any `ideas.jsonl` entry older than 90 days and unused: `set-status` it to `rejected` with a reason. If more than 40% of the backlog gets killed, the discovery scoring in `references/linkedin/discovery.md` is mis-tuned — flag it.

5. **Sunset expired authority.** Any claim in `../../data/linkedin/voice-profile.md` the user can no longer make first-hand gets downgraded or removed (see §3 step 13).

6. **Write it into the ledger.** Append to the "Retired at quarter" section of `../../data/linkedin/saturation.md`, one line per kill, and to `../../data/linkedin/retros/<date>-quarterly.md`.

### Quarterly report template

```
LINKEDIN DESK — QUARTERLY KILL LIST
Quarter: [YYYY-Qn] · Posts: [n] · Overall median credible_ratio: [n]

KILLED
[archetype/subject/hook] — used [n]x — median credible_ratio [n] vs [n] overall
  Why: [criterion met]
  Replaced by: [what] — [how it differs mechanically]
  [for hooks] Example replacement hook: "[2 lines]"

KEPT ON WATCH (below median, under 3 uses)
[item] — [n] uses — revisit next quarter

BACKLOG
Killed [n] of [n] ideas older than 90 days. Discovery scoring: [ok | mis-tuned]

AUTHORITY
[claim removed/downgraded] — [reason]

NEXT QUARTER'S CONSTRAINT
[one structural rule, e.g. "every post must cite one source published in the
last 14 days"]
```

---

## Handoff

- Per-post comment work that feeds this file: `references/linkedin/engagement.md` (Mode D).
- Refilling the backlog after a retro says the backlog is thin: `references/linkedin/discovery.md` (Mode A).
- Fixing a drift signal in the next draft: `references/linkedin/voice.md` and `references/linkedin/quality-gate.md`.
- Field names and file formats for everything read here: `references/linkedin/state-schema.md`.
