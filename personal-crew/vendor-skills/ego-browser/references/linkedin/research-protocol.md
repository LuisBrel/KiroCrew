# Research Protocol — Gate 1 and Gate 2

How to research a story until the post contains specifics a reader can check. This file is the procedure for **Gate 1 (brief before draft)** and **Gate 2 (falsify the thesis)** as defined in `references/linkedin/desk.md`.

## Preconditions

Do not start until all four are true.

| # | Precondition | How to satisfy |
|---|---|---|
| 1 | You have read `references/linkedin/voice.md` | Read it in full. It is the constitution; this file defers to it. |
| 2 | You have read `../../data/linkedin/voice-profile.md` | If missing, create it first using `references/linkedin/templates/voice-profile.md`. It defines what the user may credibly claim and Gate 5 employer limits. |
| 3 | State store exists | `python tools/linkedin/state.py init` |
| 4 | You have a topic | One artifact, link, paper, repo, launch, or chosen idea from Mode A (`references/linkedin/discovery.md`). If you have a *theme* and not an artifact, go back to Mode A. |

**Tool requirements.** You need a web search tool (`WebSearch` or equivalent) and a fetch tool (`WebFetch` or equivalent). If no fetch tool is available you cannot read primary sources, therefore you cannot reach Tier 0, therefore you cannot satisfy Gate 1. In that case **STOP** and tell the user: "I can search but not open pages in this session, so I can't verify a primary source. Options: you paste the paper/pricing page text, or we postpone."

## Output of this protocol

Two artifacts, both required before a single line of post prose is written.

1. **The brief** at `../../data/linkedin/briefs/<slug>.md`, created from `references/linkedin/templates/post-brief.md`, every slot filled. "TBD" in any slot = Gate 1 fails.
2. **The claim ledger**, a table inside that brief (§5 of this file).

`<slug>` = `YYYY-MM-DD-<kebab-subject>` (`references/linkedin/state-schema.md` §4): the date you start the brief, then 3-6 lowercase hyphenated words, e.g. `2026-07-27-agentkit-retry-cost`, `2026-07-27-vllm-prefix-cache-license`.

The brief must contain these slots. (If `references/linkedin/templates/post-brief.md` disagrees on wording, the template's slot names win, but every item below must exist somewhere in it.)

- [ ] Slug, research date, candidate archetype(s) from the 8 in `references/linkedin/desk.md`
- [ ] **Thesis** — one sentence, falsifiable
- [ ] **The checkable specific** (voice.md Law 1)
- [ ] **Named mechanism + where it stops working** (Law 2)
- [ ] **Tradeoff with an owner** (Law 3)
- [ ] **Steel-man** (Law 4)
- [ ] **Uncertainty log** — what you do not know, dated (Law 5)
- [ ] **Usable close** (Law 6)
- [ ] **Source table** — 5+ sources with tier labels
- [ ] **Claim ledger** — §5 format
- [ ] **Falsification attempt + outcome** — §6, Gate 2
- [ ] **Arithmetic worksheet** — §7, if any number is derived
- [ ] **Gate 5 statement** — one line: "No non-public employer/customer/internal information is used. Every claim traces to a public URL in the ledger."
- [ ] **First-comment plan** — which URLs go in comment 1
- [ ] **Open questions / dead ends**

---

## 1. Source tiers

Every source gets a tier before it gets used. Tier is a property of the *artifact*, not the publisher's reputation.

| Tier | Definition | Examples | How it may be used |
|---|---|---|---|
| **0** | **Primary artifact.** The thing itself, machine-readable or authored-as-record. You opened it. | Paper PDF, repo source file, license file, pricing page, model card, API reference, eval harness code, release notes, commit/diff, benchmark result file, config default, DPA/terms page, leaderboard submission JSON | **Quotable as fact.** Quote verbatim or cite the figure. Deep-link with line/section anchor where possible. |
| **1** | **First-party statement.** The org or maintainer speaking officially about their own work. | Official blog post, docs page, changelog entry, maintainer comment in a GitHub issue/PR, recorded conference talk, official model announcement | **Quotable, attributed.** "Their launch post says X." Not "X is true" — a first-party claim is a claim. |
| **2** | **Independent technical reproduction or measurement.** Someone else ran it and published method + numbers. | Third-party benchmark with published methodology, a reproduction repo, an independent latency/cost measurement, an academic replication | **Quotable with attribution *and* caveat.** "In <who>'s reproduction, X — single run, their hardware." Always name the measurer. |
| **3** | **Quality journalism / analyst writeup.** Reported or analyzed, not measured. | Reputable trade press with named reporting, a research-firm note, a detailed technical blog that cites but does not measure | **Context only.** May establish that something happened, who said what, or that a debate exists. **Never the sole support for a number.** |
| **4** | **Social and aggregation.** | X/Twitter posts, HN and Reddit threads, Discord/Slack screenshots, newsletters, other LinkedIn posts, "AI news" roundups, LLM-generated summaries | **LEADS ONLY.** Never cited in the post. Never the basis of a claim. Use them to find the Tier 0 artifact, then discard them. |

### Hard rules

| Rule | Threshold |
|---|---|
| **R1 — Minimum sources** | **5 distinct sources** in the ledger's source table. |
| **R2 — Primary floor** | **At least 2 at Tier 0.** |
| **R3 — Adversarial source** | **At least 1 source that argues against the thesis** (see below for what counts). |
| **R4 — Number provenance** | Any number in the post traces to **Tier 0 or Tier 1**, or **Tier 2 with attribution in the post text**. No exceptions. |
| **R5 — Opened, not assumed** | You may only tier a source you actually fetched. Search-result snippets are Tier 4 until opened. |

**"Distinct" source counting.** Two artifacts of *different type* from the same org count separately (the paper and the pricing page = 2). Two blog posts from the same org on the same launch count as 1. The abstract page and the PDF of the same paper count as 1. A newsletter summarizing a paper does not count at all (Tier 4).

**What counts as R3, an adversarial source** — any *one* of:
- A reproduction, benchmark, or measurement whose result contradicts your thesis.
- A maintainer/author statement that explains the design choice you are criticizing.
- A documented workload where the limitation you found does not apply.
- A credible technical argument (Tier 1-3) for the opposite conclusion.

What does **not** count: a generically positive launch post; a Tier 4 fan reply; your own restatement of the counter-argument. R3 requires a *found* source, not an *imagined* one.

---

## 2. The search plan — six angles

Run all six. Each angle has literal example queries; substitute the artifact name. If your search tool ignores operators like `site:` or `filetype:`, drop the operator and keep the keywords.

Record every query you ran in the brief's "Open questions / dead ends" area or an appendix. A weaker model skipping angles is the #1 cause of thin posts.

### Angle 1 — Primary artifact hunt
Goal: get the actual thing in front of you. Paper, repo, docs, model card.

```
"<name>" arxiv paper pdf
"<name>" site:github.com repository
"<name>" model card huggingface
```
Then fetch the artifact directly. For a paper, fetch the PDF, not the abstract page. For a repo, fetch specific files (`README`, `LICENSE`, `pyproject.toml`, the eval directory), not just the repo landing page.

**Exit condition:** you have opened at least 1 Tier 0 artifact. If you cannot find one, the story may not be real — go to §9.

### Angle 2 — Limitations / appendix / footnote hunt
Goal: the constraint the announcement omitted. This is where most posts on this beat are won.

```
"<name>" limitations appendix evaluation details
"<name>" paper "we do not" OR "future work" OR "does not support"
"<name>" appendix hyperparameters compute budget
```
Then read, inside the artifact: Limitations, Broader Impact, all appendices, the hyperparameter table, the compute/hardware footnote, the "we report the best of N runs" sentence, and every table caption.

### Angle 3 — Price / license / terms hunt
Goal: the commercial or legal fact that changes a decision.

```
"<name>" pricing per million tokens rate limits
"<name>" license LICENSE acceptable use policy restrictions
"<name>" terms of service data retention training on customer data
```
Then fetch the pricing page, the LICENSE file, the acceptable-use policy, and the rate-limit table. Check the license *file in the repo* against the license *named in the blog post* — they disagree more often than you would expect.

### Angle 4 — The "who tried it" hunt
Goal: independent measurement (Tier 2) and real failure reports.

```
"<name>" site:github.com issues error OR regression OR slower
"<name>" benchmark reproduction results independent
"<name>" site:news.ycombinator.com OR site:reddit.com performance
```
HN/Reddit/X results are **Tier 4 leads only**. Their value is naming the thing you should then verify at Tier 0/1: a specific issue number, a repo, a config flag. Follow the lead, cite the artifact.

### Angle 5 — Prior-art hunt
Goal: what this is a descendant of. Feeds archetype 3, The Older Idea.

```
"<technique>" original paper 2016 OR 2017 OR 2018
"<technique>" prior work "similar to" OR "builds on" OR "inspired by"
"<technique>" survey history of approaches
```
Then check the new paper's own Related Work for the ancestor it cites, and find the ancestor's reported failure mode. The post-worthy insight is usually: *the ancestor failed for reason R; the new work does not address R; here is where R will show up again.*

### Angle 6 — Counter-evidence hunt (this is Gate 2's search step)
Goal: kill your own thesis. Full protocol in §6.

```
"<name>" works well OR successful deployment production
"<name>" rebuttal OR "in defense of" OR "why we chose"
"<thesis's opposite stated plainly>"
```

### Angle coverage checklist
- [ ] A1 primary artifact opened
- [ ] A2 limitations/appendix read
- [ ] A3 price/license/terms checked
- [ ] A4 independent measurement or failure report searched
- [ ] A5 prior art identified
- [ ] A6 counter-evidence searched (>= 3 queries, §6)

---

## 3. Where the good specifics hide

Work this checklist against the artifact. Most items take under 60 seconds and any one of them can carry a post.

| # | Location | What you are looking for |
|---|---|---|
| 1 | Paper **Limitations** section | The sentence the launch post paraphrased away |
| 2 | Paper **Appendices** | The prompt templates, the ablation that failed, the per-task breakdown |
| 3 | **Hyperparameter table** | Batch size, sequence length, learning-rate schedule that the headline number depends on |
| 4 | **Compute footnote** | GPU-hours, node count, hardware generation. Converts "efficient" into a number. |
| 5 | **Model card: intended use / out-of-scope** | The uses the authors explicitly disclaim, which marketing then implies |
| 6 | **LICENSE file + diff vs previous version** | Field-of-use limits, revenue thresholds, "open" that isn't OSI |
| 7 | **Acceptable-use policy** | Prohibited categories that exclude a plausible buyer |
| 8 | **Pricing page fine print** | Cached vs uncached input rates, minimum billable units, per-request surcharges, egress |
| 9 | **Rate limits table** | The TPM/RPM ceiling that makes the throughput claim unreachable on the advertised tier |
| 10 | **API reference defaults** | The default that differs from the demo (temperature, max tokens, retention window, retry policy) |
| 11 | **Eval harness prompt templates** | The prompt distribution the benchmark actually used vs. production traffic |
| 12 | **Eval harness scoring code** | What "correct" means: exact match, judge model, pass@k with k>1 |
| 13 | **Repo issues labeled bug / performance / help wanted** | Reproducible failure modes, with maintainer replies (Tier 1) |
| 14 | **Leaderboard submission details** | Test-time compute used, ensembling, retries, self-consistency N |
| 15 | **Changelog silences** | A feature announced in a blog post that never appears in the changelog; a version that quietly reverted something |
| 16 | **A company's own docs contradicting its own blog** | The strongest, fairest post there is: both sources are first-party |
| 17 | **Config defaults in the repo** | `config.yaml`, `defaults.py` — the value the benchmark used vs. the shipped default |
| 18 | **Deprecation notices and "legacy" labels** | Moved-but-not-announced changes (label as inference, per voice.md Law 5) |

**Yield rule.** If you have worked items 1-10 and have zero specifics, the topic is thin. Go to §9 rather than writing around the hole.

---

## 4. Retrieval hygiene

1. **Fetch before you cite.** Never put a URL in the ledger you did not open this session.
2. **Copy the quote verbatim.** Into the ledger's quote column, in quotation marks, with section/line/table reference. Paraphrase in the post, quote in the ledger.
3. **Date everything.** Retrieved column = ISO date, e.g. `2026-07-27`. Pricing pages, rate limits, docs and "as of" claims change; the date is what makes the post survive.
4. **Deep-link.** `.../blob/v0.4.0/evals/config.yaml#L18` beats the repo root. Pin to a tag or commit when the repo has one.
5. **Paywalled or unreachable:** record the failure in the ledger Notes (`fetch failed 403`) and either find another route to the fact or disclose it in the post (§8, rule 3).
6. **Version-pin names.** "v0.4.0", "the 2026-07-14 pricing page", "the July 2026 model card". Unversioned claims rot.

---

## 5. The claim ledger

The ledger is the contract between research and prose. **Every sentence in the final post that contains a number, a name, a date, or an attribution must map to a ledger row ID.** When you draft, keep the ledger open and annotate each such sentence with its ID in the brief.

### Format

Exact columns, exact order, markdown table in the brief:

```
| ID | Claim as it will appear in the post | Source URL | Tier | Retrieved | Exact quote or figure | Confidence | Notes |
```

| Column | Rule |
|---|---|
| **ID** | `C1`, `C2`, … Sequential. Never reused, never renumbered after drafting. |
| **Claim as it will appear in the post** | The post's own wording, not the source's. If the wording changes during drafting, update this cell. |
| **Source URL** | The deepest link that shows the fact. |
| **Tier** | 0-4 per §1. A claim resting on Tier 3 or 4 alone must be deleted or downgraded to labelled speculation. |
| **Retrieved** | ISO date you opened it. |
| **Exact quote or figure** | Verbatim, in quotes, with location (`§4.2`, `Table 3`, `L18`, `appendix B`). For a derived number, write `derived — see worksheet W1`. |
| **Confidence** | `fact` \| `inference` \| `speculation`. Definitions below. |
| **Notes** | Caveats, single-run warnings, fetch failures, contradicting sources, absence-of-evidence method. |

### Confidence levels map to required post language

| Confidence | Means | Post must say it like this |
|---|---|---|
| **fact** | Stated or shown in a Tier 0/1 artifact you opened | State it plainly. "The pricing page lists $0.30 per million input tokens." |
| **inference** | You derived or concluded it from facts | Mark the move. "Recompute with retries included and the per-task cost roughly triples." / "That's my read of the docs, not an announcement." |
| **speculation** | Plausible, unverified, could be wrong | Label explicitly and take responsibility. "I'd guess X, and I have no evidence for it beyond the changelog gap." Never more than one speculation per post. |

### Absence claims

"Nobody publishes X" / "the announcement never mentions Y" is a claim and needs a row. Method goes in Notes: which artifacts you searched, for which terms, on what date. Phrase the post conservatively: "I couldn't find it in the model card, the docs, or the launch post as of 2026-07-27" — not "it doesn't exist".

### Worked example (4 rows)

**ILLUSTRATIVE ONLY. The project, URLs, and numbers below are invented to demonstrate the format. Never copy a number out of this file into a post.**

Thesis: *AgentKit's headline per-task cost excludes retries, which is where agent systems spend their money.*

| ID | Claim as it will appear in the post | Source URL | Tier | Retrieved | Exact quote or figure | Confidence | Notes |
|---|---|---|---|---|---|---|---|
| C1 | The benchmark runs at 12 tool calls per task | `https://github.com/EXAMPLE-ORG/agentkit/blob/v0.4.0/evals/config.yaml#L18` | 0 | 2026-07-27 | `max_tool_calls_per_task: 12` (L18) | fact | Shipped default in `src/defaults.py#L44` is 6, so the benchmark config is not the default — worth one line in the post |
| C2 | Their own trace logs show a median of 3 retries per call | `https://arxiv.org/pdf/EXAMPLE.2607.01234#appendix-b` | 0 | 2026-07-27 | "median retries per tool call: 3 (p90: 7)", appendix B, Table 6 | fact | Headline latency table (Table 2) is labelled "excluding retries" in the caption only |
| C3 | Include retries and per-task cost roughly triples | derived from C1, C2 + vendor pricing | 0+inference | 2026-07-27 | derived — see worksheet W1 | inference | Inputs and formula published in first comment. Assumes retried calls re-send full context. |
| C4 | More retry transparency than the two comparable projects offer | `https://github.com/EXAMPLE-ORG/orchestra/tree/v2.1/evals` + `https://docs.example-flow.dev/benchmarks` | 0 | 2026-07-27 | searched both for "retry", "retries", "attempts" — 0 hits in eval configs or benchmark docs | fact (absence) | Absence claim: phrase as "I couldn't find" not "they don't measure" |

Note what the ledger did here beyond bookkeeping: C1's Notes surfaced a second specific (benchmark config ≠ shipped default) and C4's Notes forced conservative phrasing. Filling the ledger honestly generates post material.

---

## 6. Gate 2 — falsification procedure

Blocking. Run it after research, before drafting. Write the whole thing into the brief under "Falsification attempt", including the searches that found nothing.

### Protocol

1. **State the thesis in one sentence.** It must be falsifiable — a sentence someone could disprove with evidence. "Agents are overhyped" is not a thesis. "AgentKit's published per-task cost excludes retries, and retries roughly triple it" is.
2. **Write the 3 strongest counter-arguments.** Steel-manned, as their holder would state them. Not straw men. If you cannot write three, you do not understand the topic well enough to post about it — return to §2.
3. **Run at least 3 searches designed to find evidence AGAINST the thesis.** Angle 6 queries. The test of a good falsification search: *if the thesis were wrong, this query would show it.* Searching "AgentKit retry problem" is confirmation, not falsification.
4. **Record what you found.** Every search, and its result including "nothing relevant". New sources go in the ledger with tiers.
5. **Choose exactly one outcome** and write it in the brief:

| Outcome | When | Action |
|---|---|---|
| **Thesis holds** | Counter-evidence exists but does not defeat the claim | Proceed. The strongest counter-argument becomes the post's steel-man (voice.md Law 4). |
| **Thesis narrows** | True in a smaller domain than you first claimed | Rewrite the thesis with the scope limit *in it*, then proceed. Narrowed theses make better posts — they are more checkable. |
| **Thesis inverts** | The evidence points the other way, or a bigger finding is on the other side | Adopt the new thesis. Re-run §2 angles 1-3 for the new thesis. Do not keep the old framing. |
| **Thesis dies** | Wrong, or already well covered, or unsupportable at Tier 0/1 | **STOP.** Do not write a hedged version. Log the dead end (§9) and return to Mode A for another idea. |

6. **If the thesis was published before and is now dead:** that is archetype 8, The Correction. Log to `../../data/linkedin/corrections.jsonl` and propose the correction post to the user.

### STOP checkpoint

If the outcome is **thesis dies**, do not draft. Tell the user, in one message:

```
Gate 2 killed the thesis for <slug>.

Thesis tested: <one sentence>
What killed it: <source + tier + the quote>
Logged as a dead end.

Options:
1. Pivot to the finding I hit instead: <one sentence, or "none">
2. Go back to Mode A and pick another idea
3. Drop the topic
```

### Worked example — a thesis that inverts

**ILLUSTRATIVE. Invented project and numbers.**

1. **Thesis (v1):** "Nimbus-Code-8B's low advertised price is misleading because its tokenizer emits about 30% more tokens on code than the model it benchmarks against, so real cost per task is comparable."

2. **Three strongest counter-arguments:**
   - a. Tokenizer overhead on code is usually single-digit percent between modern BPE vocabularies; 30% is a big claim needing a measurement.
   - b. Even at +30% input tokens, if the price gap is 10x, the price still wins by a wide margin.
   - c. The vendor published a tokenizer comparison; if it were unflattering they would not have.

3. **Three falsification searches:**
   - `nimbus-code tokenizer tokens per line of code comparison` → found an independent Tier 2 measurement across 12 repos.
   - `nimbus-code pricing cached input discount` → found the Tier 0 pricing page fine print.
   - `nimbus-code cost per task production report` → found a Tier 1 engineering blog from an adopter.

4. **What was found:**
   - The Tier 2 tokenizer comparison measured **+4%** on Python, +6% on Go — not 30%. **Thesis v1's core number is wrong.** (Where the 30% came from: a Tier 4 thread. Exactly the laundering §8 forbids.)
   - The Tier 0 pricing page: cached input is billed at **full rate**, while the comparison model discounts cached input by 90%. Footnote under the rate table, not in the launch post.
   - The Tier 1 adopter blog: their workload re-sends a large shared system prompt on every call — so nearly all their input tokens are cacheable.

5. **Outcome: thesis inverts.** The tokenizer angle is dead. The real finding is bigger and sits one layer over: **on the repeated-system-prompt traffic the vendor uses as its own example workload, the missing cache discount erases most of the advertised price advantage — and the tokenizer, the thing the discourse fixated on, is a rounding error.**

6. **Consequence:** re-ran angles 1-3 for the new thesis, added a worksheet comparing cached-heavy vs cache-free traffic, moved the +4% tokenizer measurement into the post as the *dismissal* of a popular wrong theory (which is itself a specific), and used counter-argument (b) as the steel-man: at low cache-hit rates the price advantage is real and large.

This is the ideal Gate 2 result. The post that ships is more specific, more surprising, and more defensible than thesis v1 — and thesis v1 would have published a fabricated 30%.

---

## 7. Arithmetic rules

Derived numbers are the highest-value content on this beat and the easiest place to lose credibility. Every derivation gets a numbered worksheet (`W1`, `W2`) in the brief, referenced from the ledger.

### The five requirements

1. **State the inputs**, each with a ledger ID.
2. **State the formula** in plain arithmetic.
3. **State the assumptions** explicitly, one per line, and mark which one the result is most sensitive to.
4. **Round honestly.** Round *after* computing, never during. Match precision to input precision: two significant figures for a result built on an assumption. `$0.0234` → "about 2.3 cents". Never present a derived figure with more precision than its weakest input.
5. **Label it an estimate** in the post. "About", "roughly", "on my numbers", "order of".

### Publication rule

**Never publish a derived number without showing the inputs somewhere the reader can reach** — in the post if it fits in two lines, otherwise in the first comment, and say so in the post ("arithmetic in the first comment"). A derived number with hidden inputs is indistinguishable from a made-up one.

### Standard formulas

| Quantity | Formula | Mandatory disclosures |
|---|---|---|
| Cost per million tokens | published rate; **check cached vs uncached, input vs output separately** | date of pricing page; tier |
| Cost per request | `(in_tokens/1e6 × in_rate) + (out_tokens/1e6 × out_rate)` | token counts and where they came from |
| Cost per task (agentic) | `cost_per_call × calls_per_task × retry_multiplier` | retry multiplier source; whether retries re-send full context |
| Cost at scale | `cost_per_task × tasks_per_day × days` | days per month used (state 30) |
| Latency budget | `sum(component P50s)` for typical; **`sum(component P99s)` is not a valid P99** | say "sum of P50s"; note that tail latencies do not add |
| Throughput | `tokens_per_second × utilization` | batch size, sequence length, hardware, utilization assumption |
| Tokens per unit of work | measured, not guessed | tokenizer name and version |

**Latency trap:** you cannot add P99s to get a system P99. If you only have component P99s, say "each stage's P99, which is not the system P99" and stop there.

### Worked cost calculation

**ILLUSTRATIVE. Invented rates and counts.**

```
Worksheet W1 — per-task cost of AgentKit's benchmark config, retries included

INPUTS
  i1  tool calls per task ............ 12          [C1, Tier 0, evals/config.yaml L18]
  i2  input tokens per call .......... 3,200       [C5, Tier 0, appendix B Table 5 mean]
  i3  output tokens per call ......... 180         [C5, same table]
  i4  input rate ..................... $0.30 / 1M  [C6, Tier 0, pricing page 2026-07-24]
  i5  output rate .................... $2.40 / 1M  [C6, same]
  i6  median retries per call ........ 3           [C2, Tier 0, appendix B Table 6]

FORMULA
  input_tokens  = i1 x i2                        = 12 x 3,200   = 38,400
  output_tokens = i1 x i3                        = 12 x 180     =  2,160
  input_cost    = 38,400 / 1e6 x $0.30           = $0.01152
  output_cost   =  2,160 / 1e6 x $2.40           = $0.00518
  happy_path    = $0.01152 + $0.00518            = $0.01670
  retry_mult    = see A3 below                   = 1.4
  per_task      = $0.01670 x 1.4                 = $0.02338

ASSUMPTIONS
  A1  Retried calls re-send the full input context. (Most sensitive assumption:
      if the framework replays only the failed step, the multiplier drops toward 1.05.)
  A2  Mean token counts, not median. Distribution is right-skewed, so this
      under-states the tail.
  A3  "3 retries" in appendix B is retries per *failing* call, and Table 6 puts
      the failure rate at 11%, so multiplier = 1 + (0.11 x 3) = 1.33, rounded up
      to 1.4 for the p90 tail. This is the number most likely to be wrong.
  A4  Pricing as of 2026-07-24. Uncached rate. No volume discount.

RESULT
  about 2.3 cents per task, vs about 1.7 cents on the published happy path
  -> roughly 40% higher, not 3x. NOTE: this contradicts an earlier draft claim
     of "triples" — ledger row C3 must be corrected to "about 40% higher"
     before drafting.

AT SCALE (only if the post needs it)
  50,000 tasks/day x $0.02338 = $1,169/day -> about $35,000/month (30 days)
  Report as "roughly $35k a month", not "$35,070".
```

Two lessons in that worksheet, both mandatory practice: the assumptions block named the load-bearing assumption (A3), and doing the arithmetic honestly **contradicted the ledger's earlier estimate**, which must then be corrected before drafting rather than rounded toward the more exciting story.

---

## 8. Anti-laundering rules

Laundering = presenting a fact with more authority than its provenance supports. It is the fastest way to destroy this desk's only asset.

| # | Rule | In practice |
|---|---|---|
| 1 | **Never repeat a number found only in Tier 3/4.** | A newsletter says "40% faster". Find it at Tier 0/1 or drop it. If you cannot find it, that absence may itself be the post. |
| 2 | **Never cite a citation without opening it.** | Source A says "per B, X". You cite B only after fetching B. If B is unreachable, you write "A reports X, attributing it to B; I couldn't open B" or drop it. |
| 3 | **Paywalled or unreachable primary source: say so in the post.** | "The full report is paywalled; I'm working from the free summary and the figures it reproduces." Never let the reader assume you read something you did not. |
| 4 | **Distinguish "the paper claims" from "measured".** | Tier 0/1 self-reported numbers are claims. Say "their reported figure", "the paper claims", "on their harness". Reserve "measured" for Tier 2 independent measurement, and name the measurer. |
| 5 | **No transitive authority.** | A Tier 3 article about a Tier 0 paper does not make its added interpretation Tier 0. Tier the *sentence* you are relying on, not the page. |
| 6 | **No LLM output as a source.** | Another model's summary — including your own recall — is Tier 4 at best. Your training data is not a citation. If you "know" a fact, verify it before it enters the ledger. |
| 7 | **No round-number authority.** | "10x faster" needs the baseline, the workload, and the source (voice.md §4d). |
| 8 | **Absence is not proof.** | "I couldn't find it as of 2026-07-27" not "they never published it" (§5). |
| 9 | **Do not launder your own inference into fact.** | An inference-confidence ledger row must stay hedged in the post. If drafting removed the hedge, restore it. |
| 10 | **Gate 5 has no research override.** | Internal wikis, tickets, code reviews, design docs, and employer non-public data are not sources at any tier. If the insight came from internal work, find a public artifact that supports the same point or drop the point. |

### Self-check before Gate 1 exit
- [ ] Every number in the brief has a Tier 0/1 URL, or Tier 2 + attribution written into the claim wording
- [ ] Every URL in the ledger was opened this session
- [ ] Every `inference` and `speculation` row has hedging language already in its claim cell
- [ ] No ledger row's evidence is "I recall" or a Tier 4 link
- [ ] Gate 5 line is written and true

---

## 9. Time-boxing and the empty-research rule

Budget: **25-40 minutes.** More than 40 means the story is not there or you are reading the discourse instead of the artifact.

| Step | Min | Max | Cut first when short on time |
|---|---|---|---|
| A1 primary artifact | 6 | 9 | never — this is the post |
| A2 limitations / appendix | 4 | 7 | never |
| A3 price / license / terms | 3 | 4 | only if irrelevant to the thesis |
| A4 who tried it | 3 | 5 | yes, if 2 Tier 0 sources already secured |
| A5 prior art | 2 | 4 | yes, unless archetype 3 |
| A6 counter-evidence (Gate 2) | 4 | 6 | never — Gate 2 is blocking |
| Ledger + brief writeup | 3 | 5 | never |
| **Total** | **25** | **40** | |

**At 40 minutes, stop and classify** into exactly one of three states:

| State | Test | Action |
|---|---|---|
| **Sufficient** | R1-R5 satisfied (5 sources, 2 at Tier 0, 1 adversarial) **and** at least one checkable specific in the brief | Proceed to Gate 2 outcome, then drafting |
| **Salvageable** | 4 sources and a real specific, one gap remaining | One extension of up to 10 minutes, targeted at the single gap. One extension only. |
| **Empty** | No Tier 0 specific, or fewer than 2 Tier 0 sources, or the only interesting claim rests on Tier 3/4 | **STOP. Do not write a thin post.** |

### Signs the research is empty (any one is decisive)
- The only specifics you have came from launch-announcement adjectives.
- Every number traces to a newsletter, a thread, or your own recall.
- You cannot write 3 real counter-arguments (§6 step 2), meaning you have no model of the thing.
- The post's would-be insight is "this is interesting" or "worth watching".
- You are considering writing "it remains to be seen".

### The empty-research procedure

1. **Do not draft.** A hedged post about nothing costs more credibility than posting nothing.
2. **Log the dead end** to `../../data/linkedin/ideas.jsonl` (exact field names in `references/linkedin/state-schema.md`; the reason must name the gap, the sources checked and the time spent). `state.py` has no `dead_end` status: a dead end is a `rejected` idea whose reason says so:
   ```bash
   python tools/linkedin/state.py set-status --idea <slug> --status rejected \
     --reason "dead end: no Tier 0 source for the cost claim, only newsletter numbers; checked paper (no cost section), pricing page (no per-task figures), 2 GitHub issues; ~35 min"
   ```
   An idea that was never logged needs `add-idea` first (`references/linkedin/discovery.md` §4).
3. **Record any partial finding.** Half the value of a dead end is the artifact you now know exists. Note it — it may become a post when the missing number publishes.
4. **Return to Mode A** (`references/linkedin/discovery.md`) and pick the next idea. Do not re-pitch the dead one in the same session.
5. **Tell the user** in one short message:
   ```
   Researched <topic> for ~35 min. Not postable: <the specific gap>.
   Checked: <artifact 1>, <artifact 2>, <artifact 3>.
   Logged as a dead end. Next best idea from the queue: <one line>. Want that instead?
   ```

Dead ends are a success condition of this protocol, not a failure. The desk's output standard is one checkable thing per post; a protocol that never rejects a topic cannot meet it.

---

## Gate 1 exit checklist — all boxes or no prose

- [ ] `../../data/linkedin/briefs/<slug>.md` exists, created from `references/linkedin/templates/post-brief.md`, **no TBD slots**
- [ ] Source table: **5+ distinct sources**, tiered
- [ ] **2+ at Tier 0**, each opened this session
- [ ] **1+ adversarial source** found (not imagined)
- [ ] Claim ledger complete, §5 columns, every row has URL + tier + retrieval date + quote/figure + confidence
- [ ] Every derived number has a worksheet with inputs, formula, assumptions, honest rounding
- [ ] All six search angles run and recorded
- [ ] §8 self-check passed
- [ ] Gate 5 line written
- [ ] Gate 2 outcome recorded: holds / narrows / inverts / dies
- [ ] Thesis is one falsifiable sentence, and at least one checkable specific supports it

Then: pick the archetype (check rotation rules in `references/linkedin/desk.md`) and go to `references/linkedin/post-anatomy.md`.
