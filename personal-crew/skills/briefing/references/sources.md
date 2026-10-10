# Sources, signal scoring, and agent contracts

This file owns four things: what an item is (a consequence, not an event), the
0-6 signal rubric that decides whether an item appears at all, the catalogue of
sources a brief may draw from with the tier and freshness rules that govern them,
and the exact contracts given to fan-out agents. Loaded in Mode A after
`references/compositions.md`, and in Mode C on its own.

It is the file that decides whether a brief is signal or a newsletter. If you
read nothing else here, read section 1 and section 2.

**Pointer map.** `SKILL.md` cites "`references/sources.md` §3" for the scoring
rubric — that is **section 2** of this file. It cites "§5" for the agent
contracts — that is **section 6**. It cites "§deep" for the deep dive — that is
**section 8**.

**Numbers this file must agree with**, from `SKILL.md` and `scripts/brief.py`:
`MIN_SIGNAL = 3`, `MAX_SIGNAL = 6`, `SEEN_WINDOW_DAYS = 30`,
`MAX_ITEMS_PER_SECTION = 8`, `STALE_HOURS = {morning: 24, afternoon: 8, night: 16}`,
word budgets `{morning: 400, afternoon: 200, night: 350}`, fan-out `≤ 5`
concurrent and `≤ 12` per run, agent return `≤ 4 KB`.

**Every fact in the examples below is illustrative.** Version numbers,
percentages, prices, and dataset sizes in this file were written to teach a
shape. Never copy a number out of this file into a brief. See section 5.

---

## 1. The rule: an item states a consequence

An item is not "what happened". An item is **what is now true for this user that
was not true yesterday, and what they can do about it.**

The test, applied to every candidate before it is written:

> Finish this sentence with something concrete: "Because of this, they should
> ___ instead of ___."

If the only honest ending is "keep an eye on it" or "be aware of it", the item
is cut. Not softened, not hedged — cut. `scripts/brief.py lint` enforces this as
`SIG001` (ERROR): an item with no consequence marker in its text fails Gate 3
and the brief does not ship.

**The two exemptions**, both implemented in the linter, both narrow:

| Exemption | What it covers | Why |
|---|---|---|
| Schedule items | An item whose text starts with a time (`14:00`, `09:30-10:15`, `all-day`) | "14:00 release review" *is* its own consequence. Demanding a "which means" clause on every calendar line would fire on every real brief. |
| Very short items | Fewer than 3 words | `- 3 new` is a delta, not a claim. |

Local sections (`mail`, `calendar`, `tasks`, `repos`, `health-habits`, `manual`)
are also exempt from the source requirement `SIG002` — an inbox count has no URL
and never will. They are **not** exempt from `SIG001` unless they lead with a
time. See `references/formatting.md` for how local items are laid out.

### 1.1 Eight headlines turned into items

Read these as pairs. The diagnosis line is the transferable part.

---

**1. A paper.**

WRONG
```
- New paper on speculative decoding shows impressive speedups.
```
RIGHT
```
- Speculative decoding with a 1B drafter reports 2.1x throughput on 70B
  serving, but only above batch 8 — below that it loses to plain batching, so
  it does not help interactive traffic (arxiv:2607.11111, as of 2026-07-27).
```
Diagnosis: the wrong version names the topic. The right version names the
**boundary condition** that decides whether the reader adopts it. A paper's item
is almost always the condition under which the result stops holding.

---

**2. A release.**

WRONG
```
- vLLM 0.9.4 released with performance improvements and bug fixes.
```
RIGHT
```
- vLLM 0.9.4 changes the default KV cache block size from 16 to 32, which
  raises memory use about 8% on short-context workloads unless you set it back
  (github.com/vllm-project/vllm/releases, as of 2026-07-27).
```
Diagnosis: "performance improvements" is the changelog's own summary sentence,
which is written to be uncontroversial. The item is the **default that changed
underneath the reader** while they did nothing.

---

**3. A price change.**

WRONG
```
- A provider cut long-context pricing by 40%.
```
RIGHT
```
- A provider dropped its long-context price 40% but capped throughput at 20
  requests a minute, so the cheaper tier costs more per hour of real work for
  batch jobs (provider pricing page, as of 2026-07-27).
```
Diagnosis: a price cut with a new limit attached is a price cut **for one
workload and a price rise for another**. Reporting only the headline number
inverts the advice for half the readers.

---

**4. A model release.**

WRONG
```
- New open-weights 30B model released under a permissive license.
```
RIGHT
```
- The new 30B open-weights release is Apache-2.0, but its tokenizer vocabulary
  is 256k, so an existing 32k-context prompt cache is invalid and prompt cost
  rises until you re-tokenize (model card, as of 2026-07-27).
```
Diagnosis: the license is the headline because it is the easiest thing to read
off the card. The item is the **migration cost** buried in the config.

---

**5. A leaderboard movement.**

WRONG
```
- Model A overtook Model B at the top of the code-repair leaderboard.
```
RIGHT
```
- The code-repair harness changed its test-file filter in v2.3 on 2026-07-20,
  so scores before and after that date are not comparable; re-run your own
  suite before reading any ranking published this week (harness release notes,
  as of 2026-07-26).
```
Diagnosis: rank movement is noise-of-the-day and scores 0 on durability. A
**change in the scoring method** is the item, because it invalidates every
comparison the reader has cached.

---

**6. Policy.**

WRONG
```
- Regulators are moving forward with new AI transparency rules.
```
RIGHT
```
- A regulator's transparency obligations for general-purpose models take effect
  2026-08-02; publishing a fine-tune makes you a provider under that text, which
  adds a training-data summary you do not currently produce (official text, as
  of 2026-07-27).
```
Diagnosis: "moving forward" has no date and no addressee. The item is the
**effective date plus who it lands on**. Policy items without both are cut.

---

**7. Hardware.**

WRONG
```
- New accelerator announced with a large memory increase.
```
RIGHT
```
- The announced part carries 288 GB per package, enough for a 70B model in FP8
  on one device instead of two, which would retire your tensor-parallel-2
  config — but general availability is 2026-Q4, so it changes next quarter's
  plan and not this one (spec sheet, as of 2026-07-25).
```
Diagnosis: the right version says what changes **and when**, including that the
honest answer for this week is "nothing". An item is allowed to conclude "no
action yet" as long as it says why and names the date that changes.

---

**8. A dataset.**

WRONG
```
- A large new robot manipulation dataset was released.
```
RIGHT
```
- The new manipulation dataset is 2.4M episodes but 90% single-arm and all one
  gripper geometry, so it will not transfer to a bimanual setup without
  re-collection (dataset card, as of 2026-07-24).
```
Diagnosis: size is the announcement. **Composition** is the item. For any
dataset, the item is nearly always what is missing from it.

---

### 1.2 The four phrasings that mean you have no item

If a candidate's consequence clause reduces to one of these, cut it.

| Phrase you are about to write | What it means | Do this |
|---|---|---|
| "worth keeping an eye on" | You found no consequence | Cut. `SLOP003`. |
| "this could be significant for..." | You are guessing at a consequence | Cut, or go read the primary source (section 8) until you have one. |
| "it remains to be seen whether..." | The item is an announcement, not a change | Cut. `SLOP003`. |
| "a reminder that X matters" | You are restating the user's own beliefs | Cut. Novelty is the product. |

---

## 2. The scoring rubric (Gate 2) — six dimensions, 0 or 1 each

Score every candidate on six independent dimensions. Each is worth exactly
**0 or 1** — never 0.5, never a weight. Total is **0 to 6** (`MAX_SIGNAL = 6`).

**An item scoring under 3 does not appear.** `MIN_SIGNAL = 3`. This is not a
guideline; it is the number in `state/config.json` under
`params.min_signal` and in `scripts/brief.py`.

| # | Dimension | Score 1 if and only if | Score 0 when |
|---|---|---|---|
| a | **New** | `brief.py seen-check --key <key>` exits 0, and nothing in `state/profile.md` ("Current projects") implies the user already knows | Already shown in the last 30 days, or it is the user's own work |
| b | **Checkable** | The item contains at least one number-with-unit, price, benchmark score, version string, flag or parameter name, or ISO date that you could paste back to the source and it would match | Only adjectives, only "significantly", only a vague magnitude |
| c | **Decision** | You can name a specific thing the user could do or stop doing **within 14 days** | The only action is "watch", "read later", or "be aware" |
| d | **Primary** | The source is tier 0 or tier 1 (section 4) | Tier 2 or tier 3 |
| e | **In interest** | It matches a numbered line under "Interests" or a named project in `state/profile.md` | It is merely adjacent to the field. "It is about AI" is not a match |
| f | **Durable** | Still true and still decision-changing if read 30 days from now | Rank movements, funding, personnel, event announcements, a demo with no artifact |

### 2.1 Two hard drops that happen before scoring

Do these first; they are cheaper than scoring.

1. **On the noise list** in `state/profile.md` → drop. No score, no appeal. If
   the user wrote "no funding rounds under $50M", a $30M round is not a 2/6
   item, it is not an item.
2. **Already in `state/seen.jsonl` within 30 days** → drop, even if it would
   score 6. The only exception is section 9.3 (it genuinely changed).

### 2.2 Score ≥ 3 is necessary, not sufficient

There are **two independent filters**, and an item must clear both:

- **Gate 2**: total ≥ 3.
- **Section 4 tier rule**: the item as published in the brief cites tier 0 or
  tier 1. A tier-3 source is a *lead to follow*, never a citation.

An item can score 3 and still not appear, because its only source is a forum
post. In that case you either confirm it at tier 0-1 (and re-score, which
usually raises dimension d and sometimes c), or you drop it. See example E4.

### 2.3 Six worked examples, scored dimension by dimension

All six are scored against this profile. A rubric with no profile is not a
rubric — see `references/personalization.md` for the real field list.

```
role:      staff engineer on an LLM inference platform
interests: 1. inference cost and latency
           2. agent evaluation
           3. robotics manipulation
projects:  serving-stack — vLLM-based, 70B in FP8, tensor-parallel 2
           evalkit — internal agent eval harness
noise:     funding rounds under $50M; personnel moves; posts about posts
```

---

**E1 — score 6. Appears, and leads its section.**

> vLLM 0.9.4 changes the default KV cache block size from 16 to 32, which raises
> memory use about 8% on short-context workloads unless you set it back
> (github.com/vllm-project/vllm/releases, as of 2026-07-27).

| Dim | Score | Why |
|---|---|---|
| a New | 1 | `seen-check --key gh:vllm-project/vllm@v0.9.4` exits 0 |
| b Checkable | 1 | "16 to 32", "about 8%" — both read off the release notes |
| c Decision | 1 | Pin the old value, or budget the memory, before the next deploy |
| d Primary | 1 | Maintainer's own release notes = tier 1 |
| e Interest | 1 | Interest 1 (cost/latency) and project `serving-stack` directly |
| f Durable | 1 | A changed default stays changed |

---

**E2 — score 5. Appears.**

> A provider dropped its long-context price 40% but capped throughput at 20
> requests a minute, so the cheaper tier costs more per hour of real work for
> batch jobs (provider pricing page, as of 2026-07-27).

| Dim | Score | Why |
|---|---|---|
| a New | 1 | Not in `seen.jsonl` |
| b Checkable | 1 | "40%", "20 requests a minute" — both on the pricing page |
| c Decision | 1 | Re-price the batch path; do not migrate interactive traffic |
| d Primary | 1 | Pricing page = tier 0, the artifact itself |
| e Interest | 1 | Interest 1 |
| f Durable | **0** | Prices and tier limits change again within weeks |

Total 5. It appears, but it goes **below** E1 in the ranking, because a
6-scoring item outranks a 5 and durability is the tiebreaker the reader feels
last.

---

**E3 — score 4. Appears only if the section still has room.**

> The announced part carries 288 GB per package, enough for a 70B model in FP8
> on one device instead of two, which would retire your tensor-parallel-2
> config — but general availability is 2026-Q4 (spec sheet, as of 2026-07-25).

| Dim | Score | Why |
|---|---|---|
| a New | 1 | First appearance |
| b Checkable | 1 | "288 GB", "2026-Q4" |
| c Decision | **0** | Nothing to do in 14 days. GA is a quarter out |
| d Primary | 1 | Vendor spec sheet = tier 0 |
| e Interest | **0** | Silicon procurement is not one of the three interests, and no listed project buys hardware |
| f Durable | 1 | A shipped spec does not move |

Total 4. Passes Gate 2. Ranks last. In a 200-word afternoon brief it is the
first thing cut.

---

**E4 — score 3, tier 3. Does NOT appear as an item. It becomes a lead.**

> A discussion thread reports a 3x speedup from a one-line scheduler config
> change on 70B serving. One user, no repro script.

| Dim | Score | Why |
|---|---|---|
| a New | 1 | First appearance |
| b Checkable | 1 | "3x" is a stated number you could quote accurately |
| c Decision | **0** | You cannot act on one unreproduced report |
| d Primary | **0** | Forum post = tier 3 |
| e Interest | 1 | Interest 1, project `serving-stack` |
| f Durable | **0** | An unverified single report ages into nothing |

Total 3 — clears `MIN_SIGNAL`. But dimension d is 0, so the section 4 tier rule
blocks it. **Correct handling:** open the scheduler's own commit log or config
docs (tier 0). Two outcomes:

- The flag exists and the docs state the tradeoff → re-score. d becomes 1, c
  becomes 1, f becomes 1. Total 5, and it appears with the tier-0 citation.
- You cannot confirm it → it does not appear at all, and you do **not** write
  "some users report". That is laundering tier 3 through a hedge.

---

**E5 — score 2. FAILS. Cut before it was even scored.**

> Robotics startup raises $30M Series A to build warehouse manipulation.

| Dim | Score | Why |
|---|---|---|
| a New | 1 | First appearance |
| b Checkable | 1 | "$30M", "Series A" |
| c Decision | **0** | Nothing the user does differently |
| d Primary | **0** | Reported by a trade outlet = tier 2 |
| e Interest | **0** | Adjacent to interest 3, but funding is not the interest |
| f Durable | **0** | Textbook noise-of-the-day |

Total 2. It should never have reached the rubric: "funding rounds under $50M" is
on the noise list, so section 2.1 drops it first. If you find yourself scoring
something the profile already banned, you skipped step 1.

---

**E6 — score 1. FAILS.**

> Company X announced a strategic partnership with Company Y to accelerate
> enterprise AI adoption (industry news site).

| Dim | Score | Why |
|---|---|---|
| a New | 1 | First appearance |
| b Checkable | **0** | No number, no date, no named artifact. "Accelerate adoption" is not checkable |
| c Decision | **0** | None |
| d Primary | **0** | Secondary write-up of a press release = tier 2 |
| e Interest | **0** | No match |
| f Durable | **0** | Nothing to remember in 30 days |

Total 1. This is the archetypal newsletter item and the reason Gate 2 exists.
Note that even the *press release itself* (tier 1) would only lift the total to
2 — a primary source does not rescue an item with no consequence.

### 2.4 Ranking after scoring

Within a section, sort by: **total descending → dimension c (decision)
descending → dimension f (durable) descending → shorter item first.** Then cut
to the section's `max_items` from `state/config.json` (never above
`MAX_ITEMS_PER_SECTION = 8`; the linter's `SEC004` checks this). Then cut the
whole brief to the word budget by dropping the lowest-ranked items across
sections — never by shortening the survivors. That is `LEN001`, an ERROR.

---

## 3. The source catalogue

Read the columns as instructions, not description. "Freshness window" is the
maximum age an item from that source may have **and still be quoted in a brief**;
it is capped by `STALE_HOURS` for the slot regardless (section 3.11).

Sources are described by **what they are**, not by asserting a URL. Locate them
with whatever search or fetch rung is available this session
(`references/conventions.md` §6) and cite the host you actually reached.

### 3.1 Family: research — preprints and peer review

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Preprint server subject listings (`cs.LG`, `cs.CL`, `cs.RO`, `cs.CV`, `stat.ML` on arxiv.org) | New method + the numbers table; the abstract's stated limits | Judging importance; there are hundreds a day | Daily, weekday-weighted | 72 h | Volume. Reading titles only and picking the one with the biggest claimed number |
| A model hub's daily curated papers page | Which preprints practitioners actually opened | Anything outside the popularity distribution | Daily | 48 h | Popularity is not signal. Same trap as a trending list |
| An open peer-review platform's venue forum (submissions, reviews, rebuttals, decisions) | The strongest available counter-argument to a paper, written by an expert who was paid to find it | Timeliness; reviews land in bursts around deadlines | Bursty — heavy in review season, silent between | 14 days for a review thread | Reading only the paper and missing that a reviewer already refuted the headline number |
| Conference proceedings and accepted-paper lists (NeurIPS, ICML, ICLR, ACL, CVPR, CoRL, RSS, ICRA, IROS) | Confirming a preprint survived review; finding the camera-ready that fixed the numbers | News. By publication the work is 6-12 months old | Annually per venue | 30 days from posting | Treating an acceptance as new information about the method |
| A lab's or group's own publication index | Following a specific research line the user tracks | Breadth | Weekly to monthly | 7 days | Becoming a fan feed for one group |

**Search discipline for this family.** Query the user's interest terms from
`state/profile.md`, not the field. "speculative decoding batch" beats "LLM
inference". Cap at 3 full paper reads per agent (`CONCURRENCY.md` §2); for
everything else read the abstract and the results table only.

### 3.2 Family: releases — models, weights, datasets

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Model cards on a model hub (huggingface.co and equivalents) | Parameter count, context length, tokenizer vocab, license, stated eval numbers, quantization variants | Independent quality claims; the card is written by the publisher | Continuously; a hub sees thousands of uploads a day | 48 h from first publication | Quoting the card's benchmark table as if it were third-party |
| Model card revision history | Catching a quietly edited license, a retracted eval number, a changed context claim | Anything about the weights themselves | Whenever the publisher edits | 7 days from the edit | Never looking. A silent license change is a high-value item that nobody reports |
| Dataset cards | Episode/row counts, composition, collection method, license, known gaps | Fitness for a purpose the card does not discuss | Weekly | 7 days | Reporting size and omitting composition (see §1.1 pair 8) |
| Quantized or re-hosted mirrors of a release | Practical availability, file sizes | Provenance and correctness | Hours after an original release | 48 h | Citing a mirror as the source. Cite the original card |

### 3.3 Family: releases — code, packages, changelogs

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Release/tag pages on a code host (github.com and equivalents) | Version string, changed defaults, breaking changes, deprecations | Whether it matters; release notes are written by the author | Per project; weekly for active infrastructure | 72 h | Repeating the summary line instead of finding the changed default |
| `CHANGELOG` / migration notes in the repository tree | The breaking-change list the release page compressed | Anything unreleased | Per release | 72 h | Reading the release page and stopping there |
| Commit log on the default branch | Confirming a behaviour change actually landed and when | Signal — most commits are not items | Continuously | 7 days | Turning commits into a brief. Commits are evidence for an item, not items |
| Issue threads on a regression | The reproduction, the affected versions, the workaround | Neutrality; issue threads amplify | Hours | 48 h | Reporting an issue's *existence*. Report the version range and the workaround |
| Package registry version pages | Exact published versions and dates, yank/deprecation status | Anything about behaviour | Per publish | 72 h | Assuming a tag on the code host equals a published package |
| Trending listings on a code host | A lead on something you did not know existed | Ranking, importance, durability. Tier 3 | Daily, heavily gamed | Lead only — never cited | Publishing "trending" as an item. It scores 0 on c, d, and f |

### 3.4 Family: industry — vendor docs, pricing, changelogs

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Pricing pages | Exact per-unit prices, tier limits, minimums, region differences | History; pages rarely say what changed | Irregular, unannounced | 24 h — quote with the date you read it | Quoting a remembered price. Section 5, temptation 1 |
| API reference and model documentation | Parameter names, defaults, limits, supported values, context windows | Roadmap | Weekly | 72 h | Inferring a parameter that "should" exist |
| Deprecation and sunset notices | An effective date and a required migration — high-value, high-durability | Anything not yet announced | Per announcement | 14 days from posting; keep until the date passes | Missing them entirely because they are not "news" |
| Rate limit and quota documentation | The number the user's capacity plan depends on | Actual enforced behaviour | Irregular | 72 h | Treating documented limits as observed limits |
| Status and incident history pages | Whether an outage the user noticed was real and its scope | Root cause, usually | Per incident | 24 h | Reporting an incident already resolved with no consequence |
| Vendor engineering blogs | Method detail, architecture, honest-ish numbers, tier 1 | Comparative claims about competitors | Weekly to monthly | 7 days | Repeating a benchmark comparison a vendor made about a rival |
| Official announcement / newsroom posts | Dates, names, exact wording, tier 1 | Magnitude; every post is framed as important | Per announcement | 48 h | Adopting the post's framing as the consequence |

### 3.5 Family: industry — evals and leaderboards

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Eval harness repositories (the code, not the scores) | The scoring method, its version, what changed in it | Which model is best | Per release | 7 days | Ignoring the harness version while comparing scores across it |
| Public leaderboards | Whether a claim is reproduced anywhere; the submission date | Rank movement, which is noise (dimension f = 0) | Continuously | Lead only, unless the method changed | Publishing rank changes. See §1.1 pair 5 |
| Contamination and dataset-leak analyses | Invalidating a benchmark the user relies on — very high durability | Speed; these arrive late | Rare | 30 days | Never checking, then quoting a contaminated benchmark |
| An eval suite's own version notes | Whether last month's numbers are still comparable | Model quality | Per release | 14 days | Assuming a benchmark name means one fixed thing |

### 3.6 Family: industry — hardware and silicon

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Vendor product pages and spec sheets | Memory per package, bandwidth, interconnect, power, availability date | Real throughput; specs are ceilings | Per product | 14 days | Reporting peak FLOPS as if achievable |
| Accelerator and datacenter whitepapers | Architecture detail that explains a real bottleneck | Timeliness | Per generation | 30 days | Depth with no consequence for the reader's actual stack |
| Driver, kernel, and compiler release notes | The change that alters achieved performance on hardware the user already owns — often the highest-value hardware item | Marketing claims | Weekly to monthly | 7 days | Ignoring this row and reporting product announcements instead |
| Supply, capacity, and earnings disclosures | Lead times and availability that gate a plan | Anything technical | Quarterly | 30 days | Turning a brief into market commentary |

### 3.7 Family: industry — standards, policy, and legal

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Standards body drafts and published specifications | Exact normative text, version, status (draft vs final) | Timelines; standards slip | Per revision | 30 days | Quoting a draft as if it were final |
| Regulator consultations, guidance, and final texts | Effective dates and who the obligation lands on | Interpretation — that is a lawyer's job | Per publication | 30 days; keep an unexpired effective date indefinitely | Reporting a proposal as a rule. Always state draft or in-force, and the date |
| Official registers and gazettes | The authoritative text and its date | Readability | Per publication | 30 days | Preferring the news write-up because it is easier to read |
| Model and dataset license texts | What the user may actually ship | Enforcement reality | Per revision | 14 days | Reading "open" off a headline instead of the license file |
| Court dockets and filings | That a dispute exists and what is claimed | Outcome. A filing is an allegation | Per filing | 30 days | Restating an allegation as a fact. Section 5, temptation 3 |

### 3.8 Family: research/releases — robotics

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Robot-learning venues (CoRL, RSS, ICRA, IROS, Humanoids) proceedings and accepted lists | Method work that was reviewed by people with hardware | Speed | Annually per venue | 30 days | Treating a video-only demo as equivalent to a reviewed result |
| Robot dataset and embodiment-collection releases | Episode counts, embodiments covered, gripper and sensor configuration, license | Transfer to a different robot | Monthly | 7 days | Size without composition |
| Simulation and benchmark repositories | The task suite, its version, the success metric definition | Real-world transfer | Per release | 7 days | Comparing success rates across simulator versions |
| Teleoperation and robot hardware release notes | Firmware and SDK changes that break an existing rig | Anything about learning | Per release | 7 days | Ignoring, because it looks like plumbing. It is often the only actionable item |
| Robotics lab and group blogs with a hardware demo | What the system actually does; failure cases if they are honest | Reproducibility, almost always | Irregular | 14 days | Reporting a demo with no code, no paper, no numbers. That item scores ≤ 2 |

### 3.9 Family: aggregation and social — tier 3, leads only

| Source | Good for | Bad for | Changes | Freshness window | Failure mode |
|---|---|---|---|---|---|
| Link aggregators and forums | Discovering something exists; finding the practitioner comment that names the catch | Being cited. Ever | Continuously | Lead only | Citing the thread instead of the artifact it links to |
| Microblog posts by a maintainer or author | A pointer to their own release, sometimes hours early | Facts. Threads are compressed and later corrected | Continuously | Lead only | Quoting a number from a post rather than the card or docs |
| Curated newsletters | Coverage check — did you miss a whole story | Novelty. The user probably subscribes | Weekly | Lead only | Reproducing a newsletter inside the brief |
| Podcast and talk transcripts | A claim worth verifying elsewhere | Precision; speech is imprecise | Weekly | Lead only | Quoting a spoken number as a figure |

**The rule for this whole family:** a tier-3 source may set dimension a (new) to
1 and may point you at the artifact. It may never appear in a citation, and it
can never make dimension d equal 1.

### 3.10 Family: local and work state — no external source, no agent

`mail`, `calendar`, `tasks`, `repos`, `health-habits`, `manual`. These read the
user's own systems through whatever adapter rung is available
(`references/conventions.md` §6) and are handled **inline by the orchestrator**, never by a
subagent: they need the full user context and they are covered by Gate P
(personal data stays local). Never send inbox or calendar content to an external
search. Never put it in a subagent prompt that will itself call out to the web.

Freshness for local sections is a **delta**, not an age: "3 new since 22:00", not
"47 unread". `references/formatting.md` has the layout.

### 3.11 Converting `STALE_HOURS` into a date test

`STALE_HOURS` is in hours; `as_of` is an ISO date. Apply this table literally.

| Slot | `STALE_HOURS` | An item may be quoted if its `as_of` is | Reject |
|---|---|---|---|
| morning | 24 | today or yesterday | anything dated 2+ days before the run |
| afternoon | 8 | today only, and the underlying change must postdate this morning's brief | anything from yesterday, and anything already in this morning's brief |
| night | 16 | today only | yesterday |

Where a source's own cadence exceeds the window (a conference proceedings list, a
quarterly disclosure), the item is admissible only if **your first sight of it**
is inside the window, and you say so: `(as of 2026-07-27, published 2026-06-12)`.
Do not backdate `as_of` to the publication date; `as_of` is when the fact was
checked. Both dates are ISO, always (`FMT004`).

---

## 4. Primary versus secondary — the four tiers

| Tier | What it is | Examples | May be cited? |
|---|---|---|---|
| **0** | The artifact itself | Paper PDF or abstract page, repository tree, commit, tag, `CHANGELOG`, model card, dataset card, pricing page, API reference, license file, spec sheet, official register text, leaderboard submission record | Yes. Preferred |
| **1** | The maintainer's or author's own writing about their own artifact | Release notes, engineering blog post, announcement post, project documentation, a review thread on an open peer-review platform | Yes |
| **2** | Competent secondary analysis by someone with no stake | An independent reproduction, a specialist outlet's technical write-up, a third-party benchmark run, an analyst teardown | Only when it *is* the finding (an independent reproduction is itself a tier-0 artifact of that reproduction). Never as a stand-in for tier 0 |
| **3** | Aggregation and social | Forums, link aggregators, microblogs, newsletters, "trending" lists, podcast summaries | **No.** Lead only |

**The rule.** A brief cites tier 0 or tier 1. Tier 3 exists to tell you where to
look. Tier 2 is used when the analysis is the news — and then you cite the
analysis as the artifact it is, and you say who ran it.

**The escalation move**, which is most of the work in this desk: you found it at
tier 3, so you go get the tier 0-1 version before writing anything.

| You have | Go get | Then |
|---|---|---|
| A forum thread about a speedup | The flag in the project's docs or the commit that added it | Cite the docs. Re-score |
| A post saying "prices dropped" | The pricing page, read today | Cite the page with today's date |
| A news article about a model | The model card | Cite the card. The article's numbers often came from the card anyway |
| A newsletter blurb about a paper | The abstract and the results table | Cite the preprint id |
| A tweet with a benchmark chart | The harness repository and its version | Cite the harness version and say if it changed |

**What to do when escalation fails.** Drop the item. Do not write "reportedly",
"some users report", "according to posts", or "unconfirmed reports suggest".
Those phrases move a tier-3 claim into the brief while appearing not to. If the
user specifically asked about the rumour, answer in conversation and label it —
it still does not enter the brief file.

---

## 5. Gate 4 — no invented facts

**If a number is not in a source you retrieved this session, it does not appear
in the brief.** Not rounded, not approximated, not recalled, not inferred, not
"about". There is no override, no `--force`, and no situation where a plausible
number is better than no number.

When a source could not be reached, the item says `unavailable` and the brief
notes the gap at the end (`STATE001` fires if you skip the note). "Unavailable"
is a useful fact. A guess is a liability, because a brief is trusted by default
and read in 90 seconds — nobody is going to check it.

### 5.1 The three temptations, by name

**Temptation 1 — rounding a remembered figure.**

You know roughly what a token price is. The pricing page did not load.

WRONG
```
- Long-context input is around $3 per million tokens, so the batch job costs
  roughly $40 a day.
```
RIGHT
```
- The provider's pricing page did not load (checked 2026-07-28); the
  long-context rate is unavailable, so the batch cost estimate is unresolved.
```
Diagnosis: "around" and "roughly" read as measurement, not as memory. A wrong
price with a hedge on it still produces a wrong budget.

---

**Temptation 2 — inferring a value from a pattern.**

Three sibling models are documented at 128k context. The fourth's page is a 404.

WRONG
```
- The 30B variant also takes 128k context, so it drops into the same serving
  config.
```
RIGHT
```
- The 30B variant's context length is not stated on its card (checked
  2026-07-28); the other three in the family document 128k, but this one is
  unconfirmed, so do not plan the serving config on it yet.
```
Diagnosis: consistency across siblings is evidence, not a fact. The right
version keeps the evidence, labels it, and gives the reader the correct action.
`references/conventions.md` §4: guessed, inferred, and verified are three different words.

---

**Temptation 3 — restating a claim as a fact.**

A filing alleges training on licensed material. A vendor's post claims a 2x win.

WRONG
```
- The model was trained on licensed material without permission, which puts any
  downstream fine-tune at risk.
- The new runtime is 2x faster, so switching pays for itself in a week.
```
RIGHT
```
- A complaint filed 2026-07-21 alleges training on licensed material; the
  allegation is untested and the vendor has not responded on the record, so
  treat downstream risk as unquantified for now (docket entry, as of
  2026-07-27).
- The vendor's own post claims 2x on their benchmark and their hardware; no
  independent run exists yet, so do not budget the win (vendor blog, as of
  2026-07-26).
```
Diagnosis: dropping the attribution verb ("alleges", "claims") converts someone
else's assertion into the brief's own. The attribution verb is load-bearing and
never gets cut for word budget — cut the item instead.

### 5.2 The five phrases that mean you are about to violate Gate 4

`approximately` · `roughly` · `on the order of` · `should be around` ·
`if I recall`

Each one is either a number you did not retrieve, or a retrieved number you are
degrading for no reason. If the source says 8.3%, write 8.3%.

---

## 6. Agent contracts

Every spawned agent gets: a one-line job, a named source family, the user's
interest terms (never their private data — Gate C and Gate P), the exact JSON
schema, the caps, and the no-narration line. All six parts, every time.

### 6.1 The no-narration line — include verbatim in every contract

```
Return JSON only. No preamble, no summary, no explanation of your process, no
markdown code fence, and no text after the closing brace.
```

This single line is what keeps returns under 4 KB (`CONCURRENCY.md` §3). Do not
paraphrase it, do not shorten it, do not move it to the end where it gets
skimmed. Put it as the last line of the contract, immediately after the schema.

### 6.2 The shared return schema

`scripts/brief.py plan` prints the five-key core:
`{"items":[{"title","url","consequence","as_of","signal"}]}`. This file requires
two additional keys, `key` and `tier`, because the orchestrator cannot dedup
(section 9) or apply the tier rule (section 4) without them. Additive schema
change per `references/conventions.md` §5.

```json
{"items": [
  {"key": "arxiv:2607.11111",
   "title": "Speculative decoding with a 1B drafter, batch-size threshold",
   "url": "arxiv.org/abs/2607.11111",
   "consequence": "2.1x throughput on 70B serving above batch 8; below batch 8 it loses to plain batching, so it does not help interactive traffic.",
   "as_of": "2026-07-27",
   "tier": 0,
   "signal": 5}
]}
```

| Field | Type | Cap | Rule |
|---|---|---|---|
| `key` | string | 60 chars | Section 9.2 format. Required |
| `title` | string | 120 chars | The artifact's own name. No editorializing |
| `url` | string | 200 chars | The tier 0-1 source actually reached. Never a tier-3 link |
| `consequence` | string | **240 chars** | Names a concrete effect. No adjective-only text. Section 1 |
| `as_of` | string | 10 chars | ISO date, the day the agent checked. Not the publication date |
| `tier` | integer | 0-3 | Section 4 |
| `signal` | integer | 0-6 | The agent's self-score. **The orchestrator re-scores; this is a hint** |
| `items` | array | **5 items max** | Return fewer rather than padding |

**Hard rules for every agent, stated in every contract:**

- Maximum **5** items. Fewer is correct if fewer qualify.
- Read at most **3** documents in full; excerpt everything else
  (`CONCURRENCY.md` §2).
- If nothing qualifies, return `{"items": []}`. An empty array is a valid,
  useful answer. Never invent an item to avoid returning empty.
- Never spawn a subagent (`CONCURRENCY.md` §2, nesting depth 1).
- If the total return would exceed 5 items or ~4 KB, write to disk and use the
  pointer form (section 6.7).

### 6.3 Contract — `research` family

```
You are gathering candidate items for one section of a daily brief. Source
family: research preprints and peer review.

Interest terms: <topic 1>, <topic 2>, <topic 3>   (from state/profile.md)
Freshness: only work whose abstract or review you can date on or after
<YYYY-MM-DD>. Anything older is out of scope.

Search the preprint subject listings for these terms, plus any open
peer-review threads for the same work. For each candidate, read the abstract
and the results table. Read at most 3 papers in full.

For each item, the `consequence` field must state the boundary condition under
which the result stops holding — the batch size, the model scale, the
hardware, the dataset. "Shows improvements" is not a consequence and the item
must be dropped instead of softened.

Skip: survey papers with no new numbers; position papers; work whose only claim
is a leaderboard rank; anything whose numbers come from a press release.

Return at most 5 items in this exact shape:
{"items":[{"key","title","url","consequence","as_of","tier","signal"}]}
key: "arxiv:<id>" or "openreview:<forum-id>" or "doi:<doi>"
consequence <= 240 characters. as_of: ISO date you checked. tier: 0 or 1 only.
signal: your 0-6 estimate.
Return JSON only. No preamble, no summary, no explanation of your process, no
markdown code fence, and no text after the closing brace.
```

### 6.4 Contract — `releases` family

```
You are gathering candidate items for one section of a daily brief. Source
family: releases — model and dataset cards, code-host releases and tags,
changelogs, package registry versions.

Projects and stack the user depends on: <project: what it is built on>
Freshness: releases published on or after <YYYY-MM-DD>.

For each release, open the release notes AND the changelog or migration notes.
The item is the changed default, the breaking change, the new limit, or the
altered license — not the summary line. If a release has no behaviour change
the user would notice, it is not an item.

For a model or dataset card, report composition and constraints: parameter
count, context length, tokenizer vocabulary, license, what the data does not
cover. Also check the card's revision history for a quietly edited license or
a retracted number, which is a high-value item.

Skip: trending lists (tier 3, lead only); mirrors and re-uploads (cite the
original); version bumps with no user-visible change.

Return at most 5 items in this exact shape:
{"items":[{"key","title","url","consequence","as_of","tier","signal"}]}
key: "gh:<owner>/<repo>@<tag>" or "hfmodel:<org>/<name>" or
"hfdataset:<org>/<name>" or "pypi:<pkg>@<version>" or "npm:<pkg>@<version>"
consequence <= 240 characters and must name the changed value, old -> new,
where one exists. as_of: ISO date you checked. tier: 0 or 1 only.
Return JSON only. No preamble, no summary, no explanation of your process, no
markdown code fence, and no text after the closing brace.
```

### 6.5 Contract — `industry` family

Covers vendor docs and pricing, evals and leaderboards, hardware, and
standards/policy. If a run needs two of these deeply, split them into two agents
and count both against the budget in section 7.

```
You are gathering candidate items for one section of a daily brief. Source
family: industry — vendor pricing and documentation, deprecation notices, eval
harness changes, hardware specifications, standards and regulation.

The user's stack and obligations: <providers used, models served, jurisdictions>
Freshness: changes dated on or after <YYYY-MM-DD>.

Priority order, highest first:
1. A deprecation or sunset notice with an effective date that touches the
   user's stack.
2. A changed default, limit, quota, or price on a service the user uses.
3. A change to an eval harness's scoring method that invalidates existing
   comparisons.
4. A regulation with an effective date and a named obligation.
5. Hardware whose availability date is within two quarters.

Read the artifact: the pricing page, the documentation page, the harness
release notes, the official text. Do not use a news article as your source
when the artifact is reachable. If a page did not load, say so with
"as_of" set to today and put "unavailable" in `consequence` — never estimate a
price or a limit.

Skip: funding rounds; personnel moves; partnership announcements; leaderboard
rank movements with no method change; anything whose only number is a
valuation.

Return at most 5 items in this exact shape:
{"items":[{"key","title","url","consequence","as_of","tier","signal"}]}
key: "price:<vendor>/<sku>" or "doc:<vendor>/<page-slug>" or
"bench:<harness>@<version>" or "hw:<vendor>/<part>" or "policy:<body>/<slug>"
consequence <= 240 characters, and must include the effective date where one
exists. as_of: ISO date you checked. tier: 0 or 1 only.
Return JSON only. No preamble, no summary, no explanation of your process, no
markdown code fence, and no text after the closing brace.
```

### 6.6 Contract — `custom-prompt` family

Used by the user-written question sections (`params.question` in
`state/config.json`; see `references/registry.md`). The question is passed
through unchanged; only the caps and schema are added.

```
You are gathering candidate items for one section of a daily brief.

Question to answer: <params.question, verbatim>
Sources you may use: <named source families only>
Freshness: on or after <YYYY-MM-DD>.

Answer only from sources you retrieve in this session. If the question cannot
be answered from a retrieved source, return {"items": []} — do not answer from
memory and do not reason your way to a number.

Return at most 5 items in this exact shape:
{"items":[{"key","title","url","consequence","as_of","tier","signal"}]}
key: "<family>:<stable-id>" using the namespaces in references/sources.md §9.2.
consequence <= 240 characters and must answer the question, not restate it.
as_of: ISO date you checked. tier: 0 or 1 only.
Return JSON only. No preamble, no summary, no explanation of your process, no
markdown code fence, and no text after the closing brace.
```

### 6.7 Contract — the pointer form, for large output

Use when a family produced more than 5 qualifying items, or when the raw
material is needed later (a Mode C deep dive, a Mode D review).
`CONCURRENCY.md` §4.

```
Write every candidate you found, one JSON object per line, to
state/raw/<family>-<YYYY-MM-DD>.jsonl using the item schema above. Then return
only:
{"path":"state/raw/<family>-<YYYY-MM-DD>.jsonl","count":<n>,"summary":"<=200 chars","top_keys":["...","...","..."]}
top_keys: at most 3 keys, your highest-signal candidates.
Return JSON only. No preamble, no summary, no explanation of your process, no
markdown code fence, and no text after the closing brace.
```

A 20 KB return becomes a 200-byte one, and the work survives the orchestrator
dying. `state/raw/` is inside the skill's state directory, which is gitignored
(`references/conventions.md` §5, Gate P).

### 6.8 Contract — the refuter (optional, +1 agent)

Spawn one only when an item would embarrass the user if wrong — a price they
will quote, a benchmark they will act on, a legal claim.
`CONCURRENCY.md` §6 last-but-one row.

```
Your job is to REFUTE this claim, not to confirm it. Default to "refuted" when
you cannot verify it.

Claim: <the exact consequence text>
Stated source: <url>

Check: does the cited source actually say this? Is the number current as of
today? Is there a condition, footnote, region, tier, or version constraint the
claim omits? Has the page changed since?

Return exactly:
{"verdict":"holds|partly|refuted","reason":"<=200 chars","evidence_url":"...","as_of":"YYYY-MM-DD"}
"partly" requires reason to name the missing condition.
Return JSON only. No preamble, no summary, no explanation of your process, no
markdown code fence, and no text after the closing brace.
```

Anything not `holds` means the item is rewritten to include the missing
condition, or dropped. Never shipped as-is with the refutation noted elsewhere.

### 6.9 What a bad contract looks like

WRONG
```
Research what's happening in AI research this week and report back with
anything interesting you find. Include links and a short summary of why each
one matters.
```
Diagnosis: no item cap, no field caps, no schema, no freshness date, no skip
list, no no-narration line. This returns 30 KB of prose, and the orchestrator's
context absorbs all of it. `CONCURRENCY.md` §3.

WRONG
```
Return JSON: {"items":[...]}. Keep it short.
```
Diagnosis: "short" is not a number. Caps must be integers — 5 items, 240
characters — because a weaker agent has no way to interpret an adjective.

WRONG
```
Return JSON only, max 5 items. Also decide which two are most important for
the user and drop the rest.
```
Diagnosis: the agent cannot see `state/profile.md` or `state/seen.jsonl`, so it
cannot make that cut. Section 7.

---

## 7. The fan-out plan

`scripts/brief.py plan --brief <slot>` prints the sections in weight order, the
provider families, the agent count, and the schema. Run it first; it is cheaper
and more accurate than re-deriving the plan.

### 7.1 Budget

| Limit | Value | Source |
|---|---|---|
| One agent per **source family** | — | `SKILL.md`, `CONCURRENCY.md` §7 |
| Concurrent agents | **≤ 5** | `CONCURRENCY.md` §2 |
| Total agents per brief run | **≤ 12** | `CONCURRENCY.md` §2 |
| Typical for this desk | **3-4** | `CONCURRENCY.md` §7 |
| Nesting | **1** — agents never spawn agents | `CONCURRENCY.md` §2 |
| Bytes per return | **≤ ~4 KB** | `CONCURRENCY.md` §2 |
| Full-document reads per agent | **≤ 3** | `CONCURRENCY.md` §2 |

The canonical morning fan-out is **3 external agents** — `research`, `releases`,
`industry` — plus local state read inline. That is the whole plan. If you are
about to spawn 8, your decomposition is wrong: you have split by *source* rather
than by *source family*.

Note: `plan` counts every provider family in the registry, including local ones,
and prints `min(families, 5)`. Local providers (section 3.10) do not get agents,
so the real agent count is usually lower than what `plan` prints. Trust section
3.10 over the printed count.

### 7.2 Pipeline, not barrier

Use `pipeline()`. Sections render as they land, the orchestrator's context grows
gradually instead of all at once, and a slow family does not hold the brief.
`CONCURRENCY.md` §5.

The one place a barrier is legitimate: the **final cut to word budget**, which
genuinely needs every section's items at once to know what to drop. Everything
before that streams.

### 7.3 What the orchestrator does, and never delegates

| Step | Where | Why not a subagent |
|---|---|---|
| Read `state/profile.md` and `state/config.json` | Orchestrator | Gate P: the profile is personal data and does not go into an external prompt |
| Score each candidate against the 6 dimensions | Orchestrator | Dimensions a and e require the profile and `seen.jsonl`. An agent scoring without them is guessing |
| Dedup against `state/seen.jsonl` | Orchestrator | Only it has the history. Section 9 |
| Rank within and across sections | Orchestrator | Ranking needs the user's interest order, which is in the profile |
| Cut to the word budget | Orchestrator | Cutting is the judgment the user is paying for |
| Write the file, run the linter, `mark-seen` | Orchestrator | Gate 3 and Gate 1 |

Subagents return **candidates**. The orchestrator decides what the user sees.
`references/conventions.md` §7: the orchestrator keeps the judgment.

### 7.4 When a family returns nothing

A `null`, an error, or `{"items": []}` are three different facts and get three
different lines at the end of the brief.

| What happened | What the brief says |
|---|---|
| Agent returned `{"items": []}` | `research: nothing above the signal threshold today.` |
| Agent errored or timed out | `releases: not reached this run (agent failed).` |
| No adapter available this session | `mail: no mail access this session (Rung 3).` |
| You dropped a family to stay under 5 | `industry: skipped this run to stay in budget.` |

Never omit the line. `STATE001` fires when a registry section is missing with no
gap note, and silent degradation reads as "nothing happened" — a different and
false claim. If you dropped a family for budget, that is also the case
`CONCURRENCY.md` §6 requires you to log rather than truncate silently.

---

## 8. Deep dive — Mode C

Trigger: "tell me more about item 3", "why does that matter", "is that real".

The instinct is to search for more commentary about the item. That is the wrong
move and it is the main thing this section exists to prevent. **Read the primary
source. One tier-0 document beats six tier-2 summaries**, because the summaries
are all derived from the same document and they each dropped a different
constraint.

### 8.1 The five steps, in order

1. **Re-read the item and name the exact claim.** Write the one sentence being
   tested, with its number. "2.1x throughput on 70B above batch 8." If you
   cannot state it in one sentence with a number, the item was underspecified
   and that is the finding.
2. **Open the tier-0 artifact.** The paper, not the summary. The pricing page,
   not the post about it. The `CHANGELOG`, not the release blurb. If the item's
   `url` is tier 2 or 3, find the tier 0-1 source first and say that you had to.
3. **Find the constraint the item did not have room for.** Every tier-0 document
   has one: the batch size, the hardware, the context length, the region, the
   tier, the sample size, the version, the license carve-out. This is the payload
   of a deep dive — the reader already had the headline.
4. **Find the strongest available counter-argument.** In order of preference:
   an open peer-review thread on the same work; an issue thread reporting the
   regression; an independent reproduction; the document's own limitations
   section. Report what it says even when it does not change the conclusion.
5. **State what would change the user's mind, and what to do now.** Two lines.
   "If your batch sizes sit under 8, this does nothing for you — measure your
   p50 batch before spending a day on it."

Add: **no new items.** A deep dive answers one question. It does not turn into a
second brief. If step 2 turns up something unrelated and genuinely good, it is a
candidate for tomorrow's brief and goes through section 2 like everything else.

### 8.2 Worked deep dive

WRONG
```
Speculative decoding is a technique where a smaller draft model proposes
tokens that the larger model verifies in parallel. Several papers this year
report speedups between 1.5x and 3x. It has been adopted by most major serving
frameworks and is generally considered a solid win for latency-bound
workloads. Worth trying if you care about inference cost.
```
Diagnosis: this is a tutorial assembled from memory, it violates Gate 4 twice
("between 1.5x and 3x", "most major serving frameworks"), it cites nothing, and
it answers a question the user did not ask. They already knew what speculative
decoding was — that is why it was in their brief.

RIGHT
```
Claim under test: 2.1x throughput on 70B serving above batch 8
(arxiv:2607.11111, read 2026-07-28).

The constraint the item did not have room for: table 3 measures on 8xH100 with
FP8 weights and a 2k-token prompt. At 8k prompts the gain falls to 1.3x,
because draft acceptance drops as the prompt grows — the paper says this in
§5.2 and not in the abstract.

Strongest counter-argument: the open review thread on the same submission has
a reviewer noting the baseline used no continuous batching, so part of the
2.1x is baseline weakness rather than drafter gain. The authors' rebuttal
concedes "roughly 1.6x against a continuous-batching baseline" and has not
updated table 3.

What would change your mind: your p50 prompt length. Your serving-stack
traffic is mostly 6-10k prompts, which sits in the regime where the gain is
1.3x before the baseline correction.

Do now: measure p50 batch size and p50 prompt length on serving-stack. If
prompts are above 4k, this is not worth a sprint. Nothing to decide today.
```

Note what the right version does: it names the section numbers, it quotes the
rebuttal's own hedge as a quote rather than adopting it as the brief's number,
and it ends with a measurement the user can take rather than an opinion.

---

## 9. Deduplication

### 9.1 What makes two items the same

Two items are the same item when they are about the **same artifact and the same
change**. Apply these tests in order; the first that applies decides.

| Test | Same? |
|---|---|
| Same stable key (section 9.2) | Yes. Always |
| Same repository, different tag | **No** — a new version is a new change |
| Same repository, same tag, different write-up | Yes. Cite the tier 0-1 one |
| Same preprint id, v1 then v2 | Yes, unless the numbers changed — then section 9.3 |
| Preprint and its later conference version | Yes. Same work |
| Same pricing page, price unchanged | Yes |
| Same pricing page, a different SKU changed | **No** — different fact |
| Two papers with the same finding, different groups | **No** — an independent replication is news. Say it is a replication |
| A model card and its quantized mirror | Yes. Cite the original |
| Same policy text, draft then in force | **No** — the effective date is the change (section 9.3) |

### 9.2 The stable key format for `seen.jsonl`

```
<namespace>:<stable-id>
```

Lowercase, no spaces, ASCII only, **≤ 60 characters**. The test that matters:
**two different people looking at the same source must produce the same key.**
If the key encodes your reading (a slug you invented, a date you added), dedup
silently fails and the user sees the item twice.

| Namespace | Stable id | Example |
|---|---|---|
| `arxiv` | the bare identifier | `arxiv:2607.11111` |
| `openreview` | the forum id | `openreview:aB3xY9kQpL` |
| `doi` | the DOI | `doi:10.1145/3712345.3712399` |
| `gh` | `owner/repo@tag` | `gh:vllm-project/vllm@v0.9.4` |
| `ghissue` | `owner/repo#number` | `ghissue:vllm-project/vllm#18422` |
| `hfmodel` | `org/name` | `hfmodel:acme/acme-30b-instruct` |
| `hfdataset` | `org/name` | `hfdataset:acme/manip-2m` |
| `pypi` / `npm` | `package@version` | `pypi:vllm@0.9.4` |
| `price` | `vendor/sku` | `price:acmecloud/long-context-input` |
| `doc` | `vendor/page-slug` | `doc:acmecloud/rate-limits` |
| `bench` | `harness@version` | `bench:swe-repair@2.3` |
| `hw` | `vendor/part` | `hw:acme/x9-288` |
| `policy` | `body/slug` | `policy:eu/gpai-transparency` |
| `blog` | `host/post-slug` | `blog:acme-eng/kv-cache-blocks` |
| `title` | fallback only: first 6 words of the artifact's own title, lowercased, hyphenated | `title:speculative-decoding-with-a-1b-drafter` |

Use `title:` only when no identifier exists. It is the least stable form and
will occasionally miss a repeat.

Record it after the brief ships, one call per item:

```bash
python scripts/brief.py mark-seen --key "arxiv:2607.11111" \
  --title "Speculative decoding with a 1B drafter" \
  --brief morning --section research --date 2026-07-28
```

Check before you write, one call per candidate:

```bash
python scripts/brief.py seen-check --key "arxiv:2607.11111"
```

Exit **0** = not seen, or last shown more than `SEEN_WINDOW_DAYS = 30` ago →
usable. Exit **1** = shown within 30 days → drop unless section 9.3 applies.
Exit **2** = usage error (bad flag, no state store).

**How the linter's `DUP001` relates.** `lint` loads keys from `seen.jsonl` within
the 30-day window and fires `DUP001` (ERROR) when a key string appears verbatim
inside an item's text. That is a **backstop**, not the mechanism — it only
catches repeats where you pasted the identifier into the item. `seen-check`
before rendering is the mechanism.

Useful consequence: citing a preprint as `(arxiv:2607.11111, as of 2026-07-27)`
rather than as a full URL satisfies the source requirement `SIG002` **and** makes
`DUP001` able to see it. Prefer that form for preprints.

### 9.3 When to re-show something

Re-show only when the **fact changed**, not when the coverage changed. The item
then leads with the delta and states the previous value.

| Change | Re-show? | The item must say |
|---|---|---|
| A number the user acted on moved | Yes | Old value → new value, and the date of each |
| A license changed | Yes | The old license, the new one, what it now forbids |
| A retraction, withdrawal, or corrected number | Yes. Highest priority in the brief | What was wrong and what the user should undo |
| A deprecation date moved | Yes | The old date and the new one |
| A draft became in force | Yes | The effective date and the obligation |
| A new version with a real behaviour change | Yes — and it gets a **new** key (`@v0.9.5`) | Old default → new default |
| More outlets covered it | **No** | — |
| It rose on a leaderboard or a trending list | **No** | — |
| A vendor reposted it | **No** | — |
| Someone wrote a good thread about it | **No.** That is Mode C material if the user asks | — |

Phrasing for a legitimate re-show:

RIGHT
```
- Correction to 2026-07-21: the drafter paper's 2.1x is 1.6x against a
  continuous-batching baseline; the authors conceded this in rebuttal and have
  not updated the table, so unwind any capacity plan built on 2.1x
  (openreview:aB3xY9kQpL, as of 2026-07-28).
```
WRONG
```
- Following up on the speculative decoding paper from last week — more
  discussion has emerged and it is still worth watching.
```
Diagnosis: "more discussion has emerged" is a coverage change, not a fact
change. It also trips `SIG003` ("last week" — undated) and `SLOP003`
("worth watching").

---

## 10. Source hygiene checklist

Run this before writing the brief file. Ten items, all binary.

1. Every item's `url` points at tier 0 or tier 1 (section 4). No forum, no
   aggregator, no microblog in any citation.
2. Every item carries an ISO `as_of` that is the date **you checked**, not the
   publication date, and it is inside the slot's `STALE_HOURS` window
   (morning 24, afternoon 8, night 16 — see section 3.11).
3. Every number in every item was read off a source retrieved this session. No
   `approximately`, `roughly`, `on the order of`. Gate 4, section 5.
4. Every claim someone else made keeps its attribution verb — `alleges`,
   `claims`, `reports`, `states`. Section 5.1, temptation 3.
5. Every candidate was checked with `seen-check`, and every exit-1 item was
   either dropped or re-shown under a section 9.3 rule with the old value named.
6. Every item scored ≥ 3 on the six dimensions, scored against the actual
   `state/profile.md` and not against your own sense of importance.
7. Nothing on the profile's noise list survived. If something did, section 2.1
   was skipped.
8. Every item names a consequence, or leads with a time (the schedule
   exemption, section 1). Nothing ends in "worth keeping an eye on".
9. Every family that returned nothing has a gap line at the end, with the
   correct one of the four wordings in section 7.4.
10. `python scripts/brief.py lint state/briefs/<date>-<slot>.md` exits **0**.
    Exit 1 means ERRORs or WARNs remain; exit 2 means a usage problem. Fix the
    brief, not the linter.

Then, and only then, `mark-seen` each item that shipped.
