# Personalization — the profile and the feedback loop

This file owns everything that turns a newsletter into a brief: the five first-run
questions, `state/profile.md` and its fields, the noise list, depth calibration,
and the rules for learning from what the user does. Load it on first run (before
the first brief), whenever the user reacts to a brief ("stop showing me X", "more
of that"), during a Mode B configuration conversation, and during the monthly
recalibration described in `references/review.md`.

**Every name, version, and number in the examples below is invented for
illustration.** Gate 4 forbids copying any of them into a real brief.

---

## 1. Why this file exists

A brief tuned to nobody is a newsletter, and the user already has too many of
those. Personalization is not decoration on top of good sourcing — it is the only
thing that makes a 400-word morning brief beat a 4,000-word feed reader.

**The one-sentence test.** After reading the brief, the user knows at least one
thing they would have missed, and it matters to something they are actually doing
this week. If every item is something they had already seen on their own, the
brief failed, even if every fact in it is correct.

Three consequences of that test, which the rest of this file implements:

| The test implies | So |
|---|---|
| "would have missed" | Ranked interests and `state/seen.jsonl` do the work. An item the user has already read is worse than no item. |
| "matters to something they are doing" | Named projects are the sharpest relevance filter available (§8). |
| "at least one thing" | One item that lands beats five that are merely on-topic. The word budget forces this. |

The profile is not optional context. It is read at the start of **every** brief,
not just the first one.

---

## 2. The five first-run questions

Ask all five **in one message**, then the timezone question. These are verbatim
from `assets/templates/profile.md` — keep them identical, because a weaker model
paraphrasing them produces vaguer answers.

1. **What do you work on?** One sentence — enough that I can tell whether a paper
   about inference cost is relevant to you or not.
2. **What are your top three interests on this beat**, in order? Ranked, not a
   set — rank feeds the scoring.
3. **What are you actually building right now?** Name the projects. A project name
   turns a generic item into a relevant one.
4. **What is noise to you?** What should never appear — funding rounds, hiring
   news, blog posts about blog posts, anything without a number?
5. **How deep?** A headline, a one-line consequence, or a short paragraph per
   item. And do I assume you know the jargon?

Then, once: **timezone and working hours.** Times in a brief are useless without
them.

### Why each one matters, and what a vague answer costs

| # | What it controls | If left vague, the brief fails like this |
|---|---|---|
| 1 | Whether an item is judged relevant at all | Every item scores 1/6 on relevance and the brief becomes a general AI feed |
| 2 | The relevance axis of the scoring rubric (§4) | Nothing can be ranked, so the cut to budget is arbitrary |
| 3 | The strongest relevance signal there is (§8) | Items stay generic: "cheaper inference" instead of "cheaper for serving-migration" |
| 4 | What is dropped before scoring (§5) | The user re-teaches the same exclusion every week and stops trusting the brief |
| 5 | Words per item, and whether terms get explained | Wrong depth is the most-cited reason a brief goes unread |
| — | Every time printed in every brief | Times are ambiguous or wrong; the morning brief plans the wrong day |

### Handling a vague answer

Never accept a vague answer by writing it into the profile as given. Convert it
with **one** closed follow-up, then move on. Do not interrogate.

WRONG:

> **You:** What are your top three interests on this beat, in order?
> **Them:** just AI stuff, keep me current
> **You:** Got it, I'll keep you current on AI.

Diagnosis: "AI stuff" is not rankable, so nothing downstream can score. The model
accepted an unusable answer because asking again felt pushy.

RIGHT:

> **Them:** just AI stuff, keep me current
> **You:** Too broad to rank, so pick three of these and put them in order:
> inference cost/latency, training methods, agents and tool use, evals and
> benchmarks, robotics, multimodal, safety/policy, silicon and hardware. If you
> would rather not choose, I will assume inference, agents, evals, robotics in
> that order and say so in the first brief.

Diagnosis: the closed set of eight makes ranking a two-second decision, and the
stated default means the conversation cannot stall.

The same pattern for each question:

| Vague answer | The one closed follow-up |
|---|---|
| "AI stuff" (Q2) | The eight beats above — "pick three, in order" |
| "everything, I want to be thorough" (Q2) | "Three is the cap. Which three would you still read at 23:00?" |
| "I work on a lot of things" (Q1) | "One sentence about the thing you touched most this week is enough." |
| "nothing much" (Q3) | "Then no project filter for now. I will ask again in the first review." |
| "I'll know noise when I see it" (Q4) | "Here are three candidate items — tell me which you would delete." (§5) |
| "medium depth" (Q5) | "One-line consequence, then. That is the default. Say if items feel thin." |
| "I'm in the US" (timezone) | "Which IANA zone — America/New_York, America/Chicago, America/Denver, America/Los_Angeles?" |

### When the user will not answer at all

Assume these exact defaults, write them into `state/profile.md`, and **say you
assumed them**. Do not stall the first brief waiting for a profile.

| Field | Default to assume |
|---|---|
| interests | inference, agents, evals, robotics (in that order) |
| depth | one-line consequence |
| technical level | assume expert |
| noise | funding rounds, hiring news, unsourced claims |
| working hours | 09:00–18:00 local |
| timezone | the machine's local timezone, and name it in the brief header |

The disclosure line goes at the top of the first brief, verbatim:

```
assuming: expert level, one-line depth, no funding news. Say if that is wrong.
```

Rules on that line: it appears in the **first** brief only, it is one line, and
it is deleted as soon as any of the assumed fields is confirmed or corrected. A
brief that still carries it in week three is a brief that never asked again.

WRONG: "I don't have your preferences yet, so this brief is a best guess — let me
know what you'd like changed and I'll tune it going forward!"
Diagnosis: three sentences of apology, a sign-off the linter flags (`SLOP001`),
and it never says *what* was assumed, so the user cannot correct one field.

---

## 3. The profile file

`state/profile.md` — created by `python scripts/brief.py init` as a stub with
`<angle-bracket slots>`. Fill every slot. `brief.py validate` prints
`NOTE: profile.md still has unfilled <slots>` while any remain, so an unfilled
profile is visible rather than silent.

Fields, matching `assets/templates/profile.md` exactly:

| Section | Field | Format | Rule |
|---|---|---|---|
| Who | `role:` | one line, lowercase | Enough to judge relevance. Job title alone is not enough. |
| Who | `timezone:` | IANA name | `Europe/Lisbon`, not `WEST`, not `UTC+1` |
| Who | `working hours:` | `HH:MM-HH:MM` | 24-hour. Sets what counts as "today" and what is out of hours. |
| Interests | numbered list | 3 lines, ranked | Exactly 3. A 4th is noise pretending to be an interest. |
| Current projects | `- name: what it is, what counts as news for it` | 1–4 projects | The "what counts as news" half is the part that does the work. |
| Noise | `- category` | 3–8 lines | Categories, not single URLs. See §5. |
| Depth | `default:` | `headline` \| `one-line consequence` \| `short paragraph` | One of the three, exactly. See §6. |
| Depth | `technical level:` | `assume expert` \| `explain terms` | One of the two, exactly. |

A filled example — a staff engineer on the AI/ML beat, invented for illustration:

```markdown
# Brief profile

## Who
role:              staff engineer on LLM serving infrastructure, owns the
                   inference tier for two internal products
timezone:          Europe/Lisbon
working hours:     09:00-18:00

## Interests, most important first
1. inference cost and latency at scale
2. agent evaluation and where benchmarks mislead
3. robotics manipulation — following, not building

## Current projects
- serving-migration: moving the inference tier to a new stack this quarter. News =
  throughput numbers, KV-cache behaviour, quantization support, or published
  pricing on the candidate stacks.
- eval-harness: internal agent evals. News = published eval methodology, or a
  paper showing a benchmark we use is saturated or leaked.
- oncall-load: reducing pager volume. News = anything about autoscaling or
  cold-start latency for large models.

## Noise — never show these
- funding rounds, valuations, acquisition rumours
- hiring, layoffs, org changes, exec moves
- benchmark or leaderboard claims with no methodology link
- summaries of things I could read directly
- conference and webinar announcements
- vendor launch posts with no price, latency, or limit in them

## Depth
default:           one-line consequence
technical level:   assume expert, no term explanations
```

Two things to copy from that example specifically: every project line says **what
counts as news for it**, and every noise line is a *category* that will recur, not
a one-off complaint.

WRONG project line: `- serving-migration: important work project`
Diagnosis: no news criterion, so it filters nothing. It is a label, not a filter.

---

## 4. Interests are ranked, not a set

Rank is the whole point of question 2. A set of three interests tells you what is
on-topic; a ranking tells you what to cut when the 400 words run out — which is
the decision the brief actually has to make every day.

The scoring rubric is owned by `references/sources.md` §3: items score 0–6 and
anything under **3** does not appear. Rank sets the **relevance axis** of that
rubric, worth 0–2 points. The other axes belong to `sources.md` §3; do not
redefine them here.

| Where the item sits | Relevance points (of 6 total) |
|---|---|
| Names a current project from §8 | 2 |
| Matches ranked interest #1 | 2 |
| Matches ranked interest #2 | 1 |
| Matches ranked interest #3 | 1 |
| On the beat but in none of the above | 0 |
| Matches a noise category | **dropped before scoring** — not scored 0 |

That last row matters: noise is a filter, not a penalty. An item on the noise list
cannot be rescued by scoring well on the other axes. If it could, one loud funding
announcement with a big number in it would outrank a paper the user needs.

Tie-breaks, in order, when two items have the same total:

1. The one matching the higher-ranked interest wins.
2. Then: the one that names a project wins.
3. Then: the more recent `as_of` date wins.
4. Then: the one from a source family that has produced nothing else in this
   brief wins — it adds coverage rather than doubling down.

Two composition rules that follow from rank, applied by the orchestrator (the
linter does not check these):

- **At most one item per brief from interest #3.** Interest #3 is "following, not
  building". It does not get to fill the brief.
- **If nothing scored on interest #1 or a named project, say so** in the gap note
  rather than promoting three interest-#3 items to fill the space. "No inference
  or serving items cleared 3/6 today" is information. Filler is not.

WRONG: `## Interests\n- inference, agents, evals, robotics`
Diagnosis: a comma-separated set. Nothing can be ranked, so every item scores the
same on relevance and the cut to 400 words becomes whatever order the agents
happened to return in.

---

## 5. The noise list

Noise is the highest-value field in the profile because it removes work rather
than adding it, and because it is the field users are worst at volunteering.

### Eliciting it

Do not ask "what is noise to you?" and stop there — the answer is usually "I'll
know it when I see it". Show candidates.

RIGHT:

> Three things I could put in tomorrow's brief. Tell me which you would delete:
> (a) a Series B raise by a serving startup, (b) a leaderboard post claiming a new
> top score with no methodology link, (c) a vendor blog announcing a model with no
> pricing. My default is to delete all three — confirm or correct.

Diagnosis of why this works: deleting is easier than enumerating, and the three
candidates cover the three most common noise families at once.

### The eight categories users usually want gone

Offer these by name. Most users take 4–6 of them.

| # | Category | Typical wording from the user | Config action |
|---|---|---|---|
| 1 | Funding rounds, valuations, M&A rumours | "I don't care who raised what" | profile Noise line + `feedback --section industry --signal less` |
| 2 | Hiring, layoffs, org and exec moves | "no personnel news" | profile Noise line |
| 3 | Benchmark/leaderboard claims with no methodology link | "not another SOTA post" | profile Noise line + raise `params.min_signal` on the research section |
| 4 | Second-hand summaries — a post about a post, a thread about a paper | "link me the paper, not the recap" | profile Noise line |
| 5 | Opinion, predictions, hot takes with no new data | "no think-pieces" | profile Noise line |
| 6 | Events: conferences, webinars, CFPs, meetups | "I'm not going to any of these" | profile Noise line |
| 7 | Vendor marketing with no number (no price, no latency, no limit) | "if there's no number it's an ad" | profile Noise line |
| 8 | A technology the user has explicitly ruled out | "we decided against X, stop tracking it" | profile Noise line, naming X |

### The rule: feedback goes into state immediately

**"Stop showing me X" is a config change, not a conversational acknowledgement.**
Run the command in the same turn the user says it, before writing anything else:

```bash
python scripts/brief.py feedback --section industry --signal less \
    --note "no funding rounds"
```

What each signal does to `state/config.json`, exactly as the script implements it:

| `--signal` | Effect on the section | Effect on `feedback.jsonl` |
|---|---|---|
| `off` | `enabled: false` | appended |
| `less` | `max_items` −1 (floor 1), `weight` −1 (floor 0) | appended |
| `more` | `max_items` +1 (ceiling 8), `weight` +1 (ceiling 10) | appended |
| `good` | **nothing** — the registry is untouched | appended |

Two failure modes to name explicitly:

- **`good` is not a promotion.** It only records approval for the monthly review.
  If the user wants more of a section, the signal is `more`.
- **`less` shrinks a section; it does not exclude a topic.** The script has no
  topic filter. So a category exclusion is always **two** actions: the
  `feedback` command (audit trail, and it shrinks the noisy section) *and* a new
  line in the `## Noise` block of `state/profile.md` (the actual filter, applied
  by the orchestrator at scoring time per §4).

Unknown section id or a signal outside the four exits **2** with the list of known
ids. Read that list rather than guessing an id.

WRONG:

> **Them:** stop showing me funding rounds
> **You:** Noted — I'll leave funding news out from now on.

Diagnosis: nothing was written to disk. Tomorrow's run reads `config.json` and
`profile.md`, not this conversation, so funding rounds come back and the user has
to say it twice. SKILL.md lists this as a named failure mode.

RIGHT:

> **Them:** stop showing me funding rounds
> **You:** *(runs `feedback --section industry --signal less --note "no funding
> rounds"`, then adds `- funding rounds, valuations, acquisition rumours` to the
> `## Noise` block of `state/profile.md`)*
> Done: industry is now max_items=1, weight=4, and "funding rounds, valuations,
> acquisition rumours" is on the noise list. If industry has nothing but funding
> next week the section will print empty — say `off` and I will disable it.

Diagnosis of why this is right: it states the exact new values, and it names the
next decision instead of waiting to be asked.

---

## 6. Depth calibration

Three depths, exactly. `state/profile.md` sets the default; the user can override
per item by asking for a deep dive (Mode C).

| Depth | Words per item | Use when |
|---|---|---|
| `headline` | 8–15 | The user tracks the field closely and wants a pointer, not an argument. Also the right depth for the afternoon brief's 200-word budget. |
| `one-line consequence` | 20–35 | **The default.** One clause of what happened, one clause of what it changes for them. |
| `short paragraph` | 45–70 | The item changes a decision the user is currently making, or it is the single lead item of a morning brief. At most **one** per brief — two paragraphs and the 400 words are gone. |

Depth does not exempt an item from Gate 2. A `headline` still needs a
consequence; it just gets fewer words to carry it. `SIG001` fires either way.

### The same item at all three depths

Invented item: a serving stack release that changes cost per token for a user
whose `serving-migration` project is choosing between stacks.

```
headline
- Kestrel 0.9 adds cross-replica prefix caching (2026-07-27, kestrel.example/releases)
  — cuts prefill on shared system prompts, so serving-migration's cost model needs redoing.

one-line consequence  [default]
- Kestrel 0.9 ships cross-replica prefix caching (2026-07-27,
  kestrel.example/releases). Your serving-migration cost model assumes per-replica
  cache, so the shared-prompt workload gets cheaper than you modelled — re-run the
  estimate before the stack decision on Friday.

short paragraph
- Kestrel 0.9 ships cross-replica prefix caching (2026-07-27,
  kestrel.example/releases). The release notes claim 40% lower prefill latency on
  a shared-system-prompt workload; they do not publish the cache hit rate, so treat
  40% as an upper bound. This matters for serving-migration because your cost model
  assumes each replica holds its own cache, which is the assumption that made
  Kestrel look more expensive than the incumbent. Two unknowns before Friday:
  whether cache sharing survives a rolling restart, and whether it is available on
  the plan you priced.
```

Note what stays constant across all three: the source, the ISO date, the project
name, and a consequence. Depth changes how much *analysis* is attached, never
whether the item is attributed.

### Technical level changes wording, not content

| `technical level` | Same fact, written for it |
|---|---|
| `assume expert` | "Prefix caching is now cross-replica, so your prefill cost drops on shared system prompts." |
| `explain terms` | "The stack can now reuse the work of processing a repeated prompt prefix across servers, not just on one server — repeated system prompts get cheaper. (That reused work is called the prefix cache.)" |

Rules for `explain terms`: define the term **once, in parentheses, after** the
plain-language statement — never before it, and never twice in one brief. The
explanation costs words against the same budget, so an `explain terms` profile
gets roughly one fewer item per brief. Say that once when the profile is set, not
every day.

WRONG for `assume expert`: "Kestrel 0.9 adds prefix caching, which is a technique
where the model reuses previously computed attention keys and values..."
Diagnosis: explaining a term to someone whose profile says they own the inference
tier. It reads as condescending and it spends 20 words of a 400-word budget on
something they already know.

---

## 7. Learning from behaviour without being creepy

The brief gets better by watching a small, declared set of signals. It does not
get better by profiling the user.

### Infer from these

| Signal | What it means | Proposed change |
|---|---|---|
| The user asked for a deep dive on an item (Mode C) | That section or topic is under-served | `--signal more` on the section |
| A section has produced no deep dive, no reply, and no reaction for 4 weeks | It is being skipped | `--signal off`, or `less` if they hedge |
| The user pastes a link and says "you missed this" | A source gap, not a scoring gap | Add or widen a section (Mode B) |
| The user says "too long" twice | Item count, not word count | Lower `max_items` on the lowest-weight section |
| The user consistently acts on the first item only | Ranking is right, length is not | Cut the tail; do not re-rank |
| An interest never yields an item that clears 3/6 | The interest is stale or the sources are wrong | Ask which of the two it is — do not silently drop it |

`brief.py review --days 30` prints items shown per section and the last eight
feedback records, which is the evidence for all six rows. Use it rather than
recalling.

### Do not infer these — ever

- Mood, stress, health, or energy from message tone, message timing, or hours
  worked.
- Anything about the user's employment: performance, risk, job search.
- Anything about a third party from their inbox or calendar — colleagues,
  managers, customers. Gate P and Gate C both apply.
- Political, religious, or personal views from what they read.
- A relationship graph: who they meet most, who they avoid.
- "They are behind on project X" from repo activity, and certainly not written
  into a brief where someone else might read it.

If a candidate inference would make the user uncomfortable to read written down in
`profile.md`, it does not go in `profile.md`.

### Inference is proposed, never applied silently

**Rule: an inference from behaviour changes the config only after the user
confirms it in that turn.** An explicit instruction ("stop showing me X") needs no
confirmation — it is already the user's decision, and §5 says apply it
immediately. The distinction is who decided.

WRONG:

> I noticed you've been skipping the robotics section and you seem busier than
> usual lately, so I've turned robotics off and shortened your morning brief.

Diagnosis: two separate violations. It inferred "busier than usual" from
behaviour (denylisted above), and it changed the config without asking, so the
user now has to discover what was removed.

RIGHT:

> The robotics section has produced 9 items in 30 days and you have not asked
> about any of them (`review --days 30`). Two options: `less` drops it to 1 item
> and weight 3, `off` disables it. Which — or leave it alone?

Diagnosis of why this is right: it cites the counted evidence, offers a closed
choice of three including "no change", and changes nothing until the answer.

---

## 8. Projects as a relevance filter

A named project is the strongest relevance signal in the profile, because it
converts an item's generic consequence into a specific one. Question 3 exists only
for this.

The transformation is mechanical: take the generic consequence, ask "which project
does this land on, and what does it change there", and rewrite. If the answer is
"none of them", the item loses 2 relevance points and usually falls under 3/6.

Four worked examples, all invented, all against the §3 profile:

**1. A paper.**
- Generic: "New paper on speculative decoding with a smaller draft model
  (2026-07-26, arxiv.example/2607.11111)."
- Project-anchored: "Speculative decoding paper reports 2.1x throughput with a
  0.5B draft model (2026-07-26, arxiv.example/2607.11111). serving-migration's
  candidate stacks both support draft models, so this is a config change rather
  than a code change — worth 30 minutes before Friday's decision."
- What did the work: `serving-migration`'s news criterion says "throughput
  numbers".

**2. A pricing change.**
- Generic: "A vendor cut prices on their mid-tier model (2026-07-27,
  vendor.example/pricing)."
- Project-anchored: "Vendor cut mid-tier input pricing 30% (2026-07-27,
  vendor.example/pricing). That is the fallback path in oncall-load's autoscaling
  plan, so the cost argument for keeping self-hosted capacity for burst traffic is
  weaker than when you wrote it."
- What did the work: `oncall-load` names autoscaling as news.

**3. An item that looks relevant and is not.**
- Generic: "New robotics manipulation benchmark released (2026-07-25,
  robobench.example)."
- Project check: no project touches robotics; robotics is interest #3, so 1
  relevance point, and §4 caps the brief at one interest-#3 item. It appears only
  if nothing better cleared 3/6.
- What did the work: the absence of a project match. This is the useful case —
  the filter is supposed to reject things.

**4. An item whose project link is not obvious.**
- Generic: "Benchmark maintainers disclosed test-set contamination in a widely
  used agent benchmark (2026-07-24, evalorg.example/notice)."
- Project-anchored: "The agent benchmark that eval-harness reports against
  disclosed test-set contamination (2026-07-24, evalorg.example/notice). Every
  score you have published internally since the contaminated split shipped is
  inflated by an unknown amount — the number to re-run is the Q2 baseline, before
  anyone quotes it in the roadmap review."
- What did the work: `eval-harness`'s news criterion explicitly includes "a paper
  showing a benchmark we use is saturated or leaked". Without that clause this
  reads as industry trivia.

WRONG anchoring: "This is relevant to your serving-migration project."
Diagnosis: it asserts relevance instead of stating it. Name what changes — a
number, a decision, a date — or drop the item.

---

## 9. The recalibration conversation

Run monthly, as part of the Mode D review (`references/review.md`). Ask exactly
these four, which are also the four printed by `brief.py review`:

| Question | Answer | Config change |
|---|---|---|
| Which section produced something you acted on? | names a section | `feedback --section <id> --signal more --note "acted on"` |
| | "none of them" | The brief is not working. Cut to 3 sections in the morning brief and rebuild from there. |
| Which section did you skip every day? | names a section | `feedback --section <id> --signal off` |
| | "none, I read it all" | Nothing. Do not add a section to reward this. |
| What did you learn elsewhere that the brief should have caught? | names a source or topic | Mode B: add one section, and name what it displaces |
| | "nothing" | Nothing. Coverage is adequate; do not widen. |
| Was the length right? | "too long" | Lower `max_items` on the lowest-weight enabled section by 1 |
| | "too short" | Check `LEN002` first — a short brief usually means a provider returned nothing, not that the day was quiet. Fix the provider before raising a cap. |

Three rules for this conversation:

1. **The default outcome of a good review is a smaller brief.** A section with no
   action in four weeks gets disabled, not defended.
2. **One addition per review, maximum**, and it must name what it displaces. The
   word budget did not grow.
3. **Run `python scripts/brief.py validate` after any change.** It exits 1 if the
   registry now promises more items than the budget fits (roughly budget ÷ 20
   items: 20 for morning, 10 for afternoon, 17 for night).

WRONG: "How's the brief been going? Anything you'd like changed?"
Diagnosis: an open question gets "it's fine", which produces no change, and the
next month is identical. The four questions above each force a decision.

---

## 10. Privacy

`state/` is gitignored in every desk (Gate P) because these files accumulate a
person's interests, projects, working hours, and — through the mail and calendar
providers — other people's names and private messages. The profile is a local
file, not a shareable document.

**Belongs in `state/profile.md`:**

- Role at the level of "what I work on so relevance can be judged".
- Three ranked interests.
- Project names the user themselves gave, plus the news criterion for each.
- The noise list.
- Timezone, working hours, depth, technical level.

**Does not belong in `state/profile.md`:**

| Do not write | Why |
|---|---|
| Employer-internal detail: unreleased product names, internal metrics, customer names, internal system names beyond a codename the user chose to give | Gate C. The profile gets excerpted into agent prompts, and agents reach external services. |
| Any third party's name, contact details, or message content | Gate P. Build no profile of anyone but the user. |
| Credentials, tokens, API keys, file paths containing secrets | It is a plain-text file the user may paste into a chat. |
| Health, mood, family, or financial detail | Not needed to rank an item. If the user tracks a metric, it belongs in a `health-habits` section's params, not in the profile prose. |
| Salary, performance-review content, job-search activity | §7 denylist. |
| Anything inferred rather than stated | §7. Inferences are proposed in conversation and only written after confirmation. |

**The excerpt rule.** When a source-family agent needs the profile, pass only the
ranked interests, the project *names* with their news criteria, and the noise
list. Do not pass the role line if it contains employer detail, and never pass the
whole file. The orchestrator keeps the rest, which is consistent with SKILL.md:
scoring and the final cut happen in the orchestrator because only it has the
profile and the history.

WRONG profile line: `role: staff engineer on Project Halberd, the unreleased
inference tier for the ACME contract (renewal at risk)`
Diagnosis: an unreleased internal codename, a customer name, and a commercially
sensitive fact, in a field that gets copied into prompts sent to external
services. Gate C, no override.

RIGHT: `role: staff engineer on LLM serving infrastructure, owns the inference
tier for two internal products`
Diagnosis of why this is enough: it supports every relevance judgment the scoring
rubric needs, and it names nothing non-public.
