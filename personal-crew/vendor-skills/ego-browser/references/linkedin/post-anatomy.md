# Post Anatomy — the structural playbook

Given a chosen archetype and a filled brief, this file tells you exactly how to assemble the post, line by line.

---

## Preconditions

Do not open this file until all four are true. If any is false, go back.

| # | Precondition | Where it comes from | If not met |
|---|---|---|---|
| 1 | **Gate 1 passed** — `../../data/linkedin/briefs/<slug>.md` complete, every claim carries a URL and retrieval date, 5+ sources, 2+ Tier 0, 1+ against the thesis | `references/linkedin/research-protocol.md` | Stop. Finish the brief. No prose before the brief. |
| 2 | **Gate 2 passed** — one honest falsification attempt recorded in the brief | `references/linkedin/research-protocol.md` | Stop. Try to kill the angle first. |
| 3 | **Archetype chosen** — exactly one of the 8 below, rotation checked with `python tools/linkedin/state.py rotation-check` (the last 5 posts) | references/linkedin/desk.md "Post archetypes" | Read the rotation rules. Choose. Never blend two. |
| 4 | **`../../data/linkedin/voice-profile.md` read** — you know the user's authority limits and employer constraints | references/linkedin/desk.md "State" | Read it. If it does not exist, create it first. |

Also loaded and non-negotiable: `references/linkedin/voice.md`. When this file and voice.md disagree, **voice.md wins**. Nothing here overrides Gate 5 (confidentiality).

Output of this file: one plain-text file at `../../data/linkedin/drafts/<slug>.txt`, ready for Gate 3 (the linter).

---

## 1. The universal skeleton

Five blocks, always in this order, for all 8 archetypes. Restated compactly from voice.md §5.

| # | Block | Lines | Char budget | Job |
|---|---|---|---|---|
| 1 | **HOOK** | 1–2 | 90–190 | One concrete checkable fact. Must land **fully above the fold**. |
| 2 | **CONTEXT** | 2–3 | 150–300 | What was announced/claimed and by whom, neutrally. Catches up the reader who missed the news. |
| 3 | **THE SECOND LOOK** | 3–6 | 300–600 | The number, clause, mechanism, or limitation. The longest block. This is the post. |
| 4 | **STEEL-MAN** | 1–3 | 150–300 | Best case for the other side in a full generous sentence, then your position. |
| 5 | **CLOSE** | 1–2 | 100–250 | What to do, test, watch, or discount. |
| — | hashtags (optional) | 1 | ≤60 | 0–3, own line, at the very end. |

Total target **900–1,600 characters**. Hard cap 3,000.

**The fold rule.** LinkedIn truncates at roughly 200 characters or 3 lines on mobile, whichever comes first. The HOOK must be complete and comprehensible in the first 190 characters — not "intriguing", *complete*. A reader who never taps "…see more" should still have learned the fact.

Verify the fold mechanically before the linter:

```bash
python -c "t=open(r'../../data/linkedin/drafts/<slug>.txt',encoding='utf-8').read(); print(repr(t[:200])); print('HOOK CHARS:', len(t.split('\n\n')[0]))"
```

If `HOOK CHARS` > 200, split the first paragraph: keep the fact in paragraph 1, push the elaboration into paragraph 2 (CONTEXT). Do not shrink the fact.

**Block merging.** CONTEXT may merge into HOOK's paragraph only when the archetype is #7 or #8 and the total stays under 190 chars for the visible part. Never merge STEEL-MAN into CLOSE — the reader must see the concession as its own move.

---

## 2. Hook construction

The hook decides whether the post is read. Build it from one of the 8 patterns below. All 8 are compatible with voice.md §4a (banned openers) — none of them is a meta-observation about the discourse, a single-word sentence, or an "everyone is talking about" frame.

**Rule that governs all 8:** the hook states a fact, not a promise of a fact. "The number is worse than you think" is a promise. "Uncached input is $0.55" is a fact.

### Pattern H1 — The bare number (`number_first`)
**Shape:** `[Subject]'s [metric] is [number] [unit]. [Second sentence that reframes or bounds it.]`
**Filled:** `Corvid-Mini's headline price is $0.14 per million input tokens. That rate applies to cached prefixes only.`
**Fails when:** the number needs three clauses of setup to mean anything, or the reader cannot tell whether the number is good or bad. Add the baseline in sentence two or pick another pattern.

### Pattern H2 — The quoted footnote (`quote_from_source`)
**Shape:** `[Document] says [short verbatim quote]. That's [location: section/table/line], and [why it matters in one clause].`
**Filled:** `The model card's own text says retrieval quality "degrades beyond 8k tokens". That's section 4.2, under a 32k context headline.`
**Fails when:** the quote is longer than about 15 words (it stops being a hook and becomes a block quote), or you are paraphrasing and presenting it as a quote. Quote exactly or do not use quotation marks.

### Pattern H3 — The two numbers that do not match (`spec_contradiction`)
**Shape:** `[Source A] reports [number A]. [Source B] reports [number B]. [Same thing, one clause naming the discrepancy.]`
**Filled:** `The blog post says 2.1 seconds to first token. The benchmark script in the same repository sets a 4-second timeout and logs P50 at 3.4.`
**Fails when:** the two numbers measure genuinely different things and you have not checked. Verify the units, the hardware, and the batch size match before claiming a discrepancy. A false discrepancy is the fastest way to lose credibility.

### Pattern H4 — The config default (`config_default`)
**Shape:** `[Thing] ships with [setting] set to [value] by default. [Consequence for the default-accepting user.]`
**Filled:** `The SDK ships with prompt logging on by default, retention 30 days. Turning it off is one flag most teams never find.`
**Fails when:** you have not confirmed the default in the actual code, schema, or docs as of a date. Defaults change silently. Include "as of 2026-07-27" in the body if the claim is version-sensitive.

### Pattern H5 — The date pair (announced X, shipped Y) (`date_anchored_claim`)
**Shape:** `[Thing] was announced [date A]. [What actually shipped / what is still missing] as of [date B].`
**Filled:** `The API was announced on 2026-03-11 with function calling listed as available. As of 2026-07-27 it is behind a waitlist and the docs page returns a 404.`
**Fails when:** the gap is under about 6 weeks (normal shipping latency, not a story), or you have not checked for a changelog entry that explains the delay. Check first; a stated reason kills the angle.

### Pattern H6 — The arithmetic result (`arithmetic_result`)
**Shape:** `[Operation] costs [result] at [stated conditions]. [The inputs to the arithmetic, compressed.]`
**Filled:** `Running that agent loop over a 50,000-document corpus costs about $3,100 at the published rate. That's 12 tool calls per task times 1,800 tokens times the uncached price.`
**Fails when:** you cannot show the full arithmetic in the body. The hook may compress; the SECOND LOOK block must show every operand and cite where each came from. Never publish an arithmetic hook whose inputs are not in the brief with URLs.

### Pattern H7 — The license clause (`license_clause`)
**Shape:** `[Artifact] is licensed under [name]. [Section reference] [does the thing the announcement did not mention].`
**Filled:** `Vantage-8B ships under Open Weights Community 1.1. Section 4(b) requires a separate paid agreement above 1 million monthly active users.`
**Fails when:** you are reading a summary, a badge, or an SPDX identifier instead of the license text. Open the LICENSE file. Also fails if you characterize legal effect — report the text and who should read it, do not give legal advice.

### Pattern H8 — The reproduction result (`personal_run_result`)
**Shape:** `I ran [the thing] on [conditions] and got [your number]. The published figure is [their number].`
**Filled:** `I ran the 620-task public set with tools disabled against a plain 8B model. It scored 38%.`
**Fails when:** you did not actually run it. This pattern is only available for work the user personally reproduced. If the user did not run it, use H3 with someone else's reproduction cited, or attribute it: "a reproduction filed in issue #214 reports…".

### The hook rejection test

Run all three. Any failure means rewrite the hook, not the post.

| Check | Question | Reject if |
|---|---|---|
| **T1 — Fact test** | Does the hook contain a specific a reader could go verify in under 2 minutes? | It contains only a claim, a tease, or an adjective. |
| **T2 — Fold test** | Is the first paragraph ≤ 200 characters and complete on its own? | It is truncated mid-idea, or the payoff is below the fold. |
| **T3 — Substitution test** | Swap the subject for a competitor's name. Is the hook now false? | It stays true — that means the hook is generic and says nothing about *this* thing. |

**Worked rejection.**
- Bad: `AI inference pricing is more complicated than it looks.` → fails T1 (no specific), fails T3 (true of everything).
- Better: `Inference pricing pages hide the cache assumption.` → still fails T1, no number.
- Good: `Corvid-Mini's headline price is $0.14 per million input tokens. That rate applies to cached prefixes only. Uncached input is $0.55.` → passes all three.

---

## 3. The 8 archetype templates

Same names and numbers as references/linkedin/desk.md. Never renumber, never rename, never blend two in one post.

Every worked example below is 900–1,600 characters, plain text, publishable as-is, and passes the voice.md ban lists.

> **NOTE ON ALL 8 EXAMPLES: every product name, version, price, percentage, table reference, and date in them is an illustrative placeholder invented for this template. None of it is a real fact. Do not copy a number out of these examples into a real post. Replace every bracketed slot and every specific with something traced to a URL in your brief.**

---

### Archetype 1 — The Missing Number

**Definition:** Everyone is discussing a launch; you supply the cost, latency, context, or throughput math the announcement skipped.

| | |
|---|---|
| **Use when** | A public claim implies a quantity that is absent, and you can compute it from published inputs. |
| **Do not use when** | The number exists and you just did not find it (search the docs, changelog, and pricing page first), or your arithmetic needs an assumption you cannot source. |
| **Research artifact required** | The pricing page or benchmark config *plus* the arithmetic written out in the brief with every operand's URL and retrieval date. Assumptions labelled as assumptions. |
| **Default hook pattern** | H1, H6 |

**Skeleton:**

```
[H1/H6 hook: the number the announcement gave, then the condition that limits it.]

The [launch post / paper / release notes] claims [claim] against [comparison].
The measurement ran at [condition you found in the fine print], so [what that
condition does to the result].

Recompute with [realistic condition]. At [your assumption, labelled], [operand 1]
and [operand 2] give [your result]. [The un-discounted part] stays at [value].

For [a concrete unit of work with its token/request profile] that is [your cost]
against [their comparison's cost]. The [gap] is about [corrected multiple], not
[headline multiple].

[Steel-man: the mechanism is genuinely good, and here is the traffic shape where
the headline number is honest.] I still think [your position], because [reason
tied to the number].

[Close: the one question to ask a vendor, plus the measurement to take yourself.]
```

**Worked example (illustrative numbers only):**

```
Corvid-Mini's headline price is $0.14 per million input tokens. That rate applies to cached prefixes only. Uncached input is $0.55.

The launch post compares cost per task against Lumen-7B and reports a 4x saving. The comparison run reused one system prompt across 5,000 requests, so almost everything after the first request hit the cache.

Recompute with a mix that looks like production. At a 60% hit rate, which is what I measure on a support-triage workload with per-customer context, blended input lands near $0.30. Output was never discounted and stays at $2.10.

For a task averaging 1,800 input and 400 output tokens that works out to $0.0013 against $0.0018 for Lumen. The saving is about 1.4x, not 4x.

Prefix caching is a real engineering win and plenty of traffic genuinely is prefix-heavy. If your system prompt is fixed and your retrieval payload is stable you will get close to the published rate. I still think a launch benchmark has to state its cache hit rate, because that one number is what separates their reported saving from the 1.4x I measure.

Ask any vendor for the cost at a 0% hit rate before you model anything. Then measure your own hit rate for a week. Mine was 20 points below the number I would have guessed.
```

**Most common failure mode:** publishing arithmetic whose assumption is invisible. If the post does not name the assumption ("at a 60% hit rate, which is what I measure on…"), a reader who assumes differently thinks you fabricated the result. State the assumption in the same paragraph as the result.

---

### Archetype 2 — The Fine Print

**Definition:** You read the license, pricing page, model card, DPA, or footnote, and report the constraint that changes the decision.

| | |
|---|---|
| **Use when** | You have the actual document text and the constraint would change a real adoption decision. |
| **Do not use when** | You only have a summary, a badge, an SPDX tag, or a journalist's characterization. Also not for constraints that are already the headline. |
| **Research artifact required** | **The actual license / pricing / DPA / model-card text**, quoted verbatim, with section or line references and a retrieval date. A URL to the document root is not enough — you must have read the clause. |
| **Default hook pattern** | H7, H2, H4 |

**Skeleton:**

```
[H7/H2 hook: the artifact, the document, the clause reference, the constraint.]

That [constraint] is not in [where readers look: announcement, badge, README].
It is in [exact location] and [second corroborating location].

[Two or three clauses that matter more than the headline one.] [Section X] does
[effect] , defined broadly enough to cover [concrete case a reader would not
expect]. [Section Y] lets [party] [action] on [terms].

[Steel-man: why this document is reasonable or generous relative to the
alternatives, stated so its author would nod.] Even so, [the confusion you are
correcting] and [why the distinction matters].

[Close: who at the reader's company should read which section, plus the version
and date of the text you read.]
```

**Worked example (illustrative numbers only):**

```
Vantage-8B ships under a license called Open Weights Community 1.1. Section 4(b) requires a separate paid agreement once the model serves more than 1 million monthly active users.

That threshold is not in the announcement post or the README badge, which both say open weights. It is in the LICENSE file at the repository root and in the FAQ entry on commercial use.

Two clauses matter more than the user cap for most teams. Section 5 bans using outputs to train a competing general-purpose model, defined broadly enough to cover a distilled classifier if you sell the classifier. Section 7 lets the licensor revoke the grant on 30 days notice for any breach, with no cure period for Section 5.

The case for the license holds up. It is more permissive than anything else at this weight class, internal use is exempt from the cap, and 1 million monthly users is a threshold most teams never reach. Open releases get funded somehow, and a usage cap is gentler than a research-only restriction.

Even so, open weights and MIT are being used interchangeably this month and they are not the same thing. Hand the LICENSE to whoever signs your contracts and ask about Sections 5 and 7. As of 2026-07-27 the text is version 1.1, changed from 1.0 on 2026-06-30.
```

**Most common failure mode:** drifting into legal advice. Report the text, name who should read it, stop. Write "ask whoever signs your contracts", never "this means you cannot".

---

### Archetype 3 — The Older Idea

**Definition:** This "new" technique has an ancestor from an earlier year; what that ancestor's documented failure mode predicts about this one.

| | |
|---|---|
| **Use when** | You can cite the specific earlier work *and* the specific failure mode it documented, and the new work has not reported the measurement that would show whether the failure recurs. |
| **Do not use when** | The resemblance is superficial, or the new work explicitly addresses the old failure (then the story is that it worked — consider #7). Never use this to imply the new work is unoriginal; the point is a prediction, not a plagiarism claim. |
| **Research artifact required** | The earlier paper with its result, the new paper's methods section, and a confirmed **absence**: the specific plot, table, or metric the new paper does not report. Search the appendix before claiming absence. |
| **Default hook pattern** | H1, H3 |

**Skeleton:**

```
[Hook: the new technique is an instance of the older mechanism. Name the year and
the failure in one clause.]

[What this month's work does.] The [year] work measured the failure in
[setting]. The [later year] follow-ups found the same shape on [other setting].
[The signature of the failure, in mechanism terms.]

The new paper reports [their headline metric and value] over [horizon]. It does
not report [the specific missing measurement], and [the metric that is reported]
stops at [point]. In the older results [the two objectives] came apart at
roughly that point.

[Steel-man: the strongest structural reason the new design might genuinely escape
the old failure.] That is a real difference and [your honest read of how much
headroom it buys].

[Close: the single plot or run that would settle it, plus what to log yourself in
the meantime.]
```

**Worked example (illustrative numbers only):**

```
Self-generated rubric rewards are hill climbing on a learned reward model. The 2017 reward-hacking result applies: the policy finds the model's blind spots faster than retraining closes them.

This month's agent papers reach for rubrics the policy writes for itself. The 2017 work measured the failure in games and simulated control. The 2019 preference-learning follow-ups found the same shape on text. Divergence from the reference policy grows, the proxy score keeps climbing, and human preference peaks and then falls.

The new paper reports proxy reward at 0.82 and a 14-point task success gain over 3,000 gradient steps. It does not report divergence from the reference policy, and the held-out human score stops at step 1,200. In the older results the proxy and the true objective came apart at roughly that point in training.

The strongest version of the counter-argument: rubrics regenerated per task are harder to game than one global reward model, because the attack surface changes every episode. That is a real structural difference and I think it buys real headroom.

One plot would settle it. Held-out human preference against training step, run to three times the current horizon. Until that exists, log the divergence yourself from step 0 and treat proxy gains after the knee as unproven.
```

**Most common failure mode:** "nothing is new" smugness. The post must make a *falsifiable prediction* about where the new work will break, and name the experiment that would prove you wrong. Without that it is just seniority as an argument.

---

### Archetype 4 — The Unbenchmarked Alternative

**Definition:** The boring baseline that gets most of the result; when it wins and when it does not.

| | |
|---|---|
| **Use when** | A comparison table omits an obvious cheap baseline, and you have a number for that baseline (yours or published). |
| **Do not use when** | You have no number for the baseline. "They should have compared against X" without a score is an opinion, not a post. Also do not use it to claim the sophisticated method is worthless. |
| **Research artifact required** | The comparison table (screenshot or transcription with source), plus a **measured score for the missing baseline** on the same split — either your own run with the command recorded, or a published number with a URL. |
| **Default hook pattern** | H8, H3 |

**Skeleton:**

```
[Hook: on [named split], [cheap baseline] reaches [score]. [Sophisticated
option] reaches [score].]

[The cost delta, in money or operational surface.] That comparison table lists
[the rows it has], and it has no [missing row]. The omission is common: of
[N] [artifacts] I checked, [M] either skip it or run it with defaults.

[Where the cheap baseline actually wins, as concrete query/input classes.] It
loses on [classes], and it loses there badly. The [N]-point gap is almost
entirely [one class], which is [share] of the set.

[Steel-man: the sophisticated or hybrid answer is correct and here is why.] My
objection is narrower. [The score] arrives after [effort most teams skip], and
[the baseline score] is available in [small effort].

[Close: run the baseline first, and what its score tells you about the decision.]
```

**Worked example (illustrative numbers only):**

```
On RetrievalBench's 4,200-question support split, tuned BM25 with query expansion reaches 0.71 recall at 10. The dense pipeline the vendor comparison recommends reaches 0.78.

The dense stack also costs 22x more to index and adds a service to operate. That comparison table lists dense, hybrid, and two reranker configurations, and it has no tuned lexical row. The omission is common: of four retrieval benchmarks published since 2026-05-01, three either skip lexical search or run it with default parameters and no stemming.

Lexical wins on exact identifiers, error codes, part numbers, anything a user copies and pastes. It loses on paraphrase and cross-lingual, and it loses there badly. The 7-point gap in that split is almost entirely one query class, how-do-I phrasings with no shared terms, which is 12% of the set.

Hybrid is the honest answer and the vendor is right that it wins. My objection is narrower. The 0.78 arrives after tuning most teams never do, and the 0.71 is available in an afternoon with a library already in your stack.

Run the lexical baseline first and write the score down. It is the number that tells you whether the vector store earned its operating cost, and often it has not.
```

**Most common failure mode:** overclaiming for the baseline. You must state where it loses, in the same specificity you used for where it wins. A post that says the cheap thing is always fine is the same hype in reverse.

---

### Archetype 5 — The Eval Gap

**Definition:** What the benchmark measures versus what the job needs, and the specific failure it cannot see.

| | |
|---|---|
| **Use when** | You have read the scoring code or the harness, and can name a failure the metric is structurally blind to. |
| **Do not use when** | Your complaint is only "benchmarks are imperfect", or you have not opened the scoring function. Also avoid implying deliberate cheating — report the measurement problem, not an accusation. |
| **Research artifact required** | The **scoring code or harness config** (file and function), the dataset split composition, and ideally a floor measurement — the score of a trivial or ablated system on the same set. |
| **Default hook pattern** | H8, H2 |

**Skeleton:**

```
[Hook: how the benchmark scores, then the composition fact that undermines it.]

[Your ablation: what you ran, on what, and the score.] The leaderboard leader
scores [X], and the top [N] systems span [range].

So the floor for [doing nothing] is [floor], and the spread separating the
leaders is [comparison to the floor]. That is a measurement problem, not an
accusation.

[The second, worse gap: the failure the metric cannot see at all, described as a
concrete operational event.] [Why it matters to whoever is on call.]

[Steel-man / credit: what the authors did right, and what made your finding
possible.]

[Close: the two numbers to report instead, and who each one is for.]
```

**Worked example (illustrative numbers only):**

```
AgentArena scores tool-use tasks by string match on the final answer. In its public split, 41% of tasks are solvable with no tool call at all, because the answer is already in the prompt.

I ran the 620-task public set with tools disabled against a plain 8B model. It scored 38%. The leaderboard leader scores 71%, and the four systems at the top are spread from 71 to 64.

So the floor for doing nothing is 38, and the spread separating the leaders is small enough that prompt leakage is a live explanation for part of it. That is a measurement problem, not an accusation.

The gap that worries me more is what pass or fail cannot see. An agent that calls the payment API twice and reports the right total scores exactly like one that calls it once. Duplicate side effects are what page you at 4 in the morning, and no public agent suite I checked reports calls per task.

Credit to the authors: they publish full traces and flag the no-tool subset in the repository README. The leakage is visible only because they were open with the data.

If you use it, report two numbers. Score on the tools-required subset, and mean redundant calls per task. The first is the honest headline. The second is the one your on-call rotation lives with.
```

**Most common failure mode:** sliding from "this metric is blind to X" into "these results are fake". Keep the claim at the level of measurement, add the explicit disclaimer sentence, and give the authors credit for whatever transparency let you find it.

---

### Archetype 6 — The Deployment Reality

**Definition:** What breaks between demo and production: P99, cold start, cost at scale, ops burden, safety, data movement.

| | |
|---|---|
| **Use when** | The demo condition and the deployable condition are both documented, and the delta is large. |
| **Do not use when** | You are guessing at the production number. If the source does not give it and you have not measured it, the post is speculation — either label it as such and keep it small, or drop it. |
| **Research artifact required** | Both configurations side by side: the demo's hardware/rate/batch settings **and** the deployable configuration's result, each with a table/section reference. Plus the mechanism that connects them. |
| **Default hook pattern** | H1, H3 |

**Skeleton:**

```
[Hook: the demo's headline result, then the condition it was measured under.]

[What the deployable configuration gives, with the exact table/row reference.]
[How the coverage handled it.]

The mechanism is not mysterious. [Why the constraint has this effect, in terms of
how the system works.] [A contrast case in the same source where the same change
costs much less, showing the mechanism is specific.]

[Credit: they published the harder number, and why the demo configuration is
still a legitimate claim.]

[Close: the exact question to ask before a pilot, and the second-order thing that
kills the budget.]
```

**Worked example (illustrative numbers only):**

```
The cloth-folding demo reports 94% success. The appendix says that number was measured at 5 Hz control with a 40 ms perception budget, on a desktop accelerator the arm is tethered to.

Untethered, the same policy runs on the arm's onboard compute. The paper gives that one line: 61% success at 3 Hz, Table 7, third row. None of the coverage published since 2026-07-14 used the 61%.

The mechanism is not mysterious. The policy conditions on a 4-frame history, so control rate sets the observation window, and cloth drifts inside a 330 ms gap in a way a rigid box does not. Same hardware change, rigid pick-and-place in the same paper loses 2 points. Deformables lose 33.

Credit where it is due: they published the onboard number, and a tethered result is a legitimate research claim about a policy. Plenty of comparable work reports only the best configuration and leaves you to guess.

If you are scoping a pilot, ask for success at the control rate your hardware sustains with the payload attached. Then ask what happens at 2 Hz, because thermal throttling inside an enclosed arm is where a 3 Hz budget goes to die.
```

**Most common failure mode:** treating a research demo as if it claimed to be a product. Researchers are allowed to report a tethered number. The post's target is the *coverage and the buyer's expectation*, not the authors. Say so explicitly, as the example does.

---

### Archetype 7 — The Quiet Release

**Definition:** Genuinely underrated work nobody covered. No contrarianism, pure signal.

| | |
|---|---|
| **Use when** | The work is real, checkable, low-visibility (verify: search for coverage and find none), and you can state what it unblocks. **Required at least once per four posts, with #8.** |
| **Do not use when** | You have not read the code or paper, the project is already widely covered, or you cannot name a limitation. A praise post with no limitation is a press release. |
| **Research artifact required** | The artifact itself (repository, paper, dataset) with a date, a size/scope measurement, the license, and a **maintenance-risk assessment**: authors, CI status, release cadence. Mark any performance figure you did not reproduce. |
| **Default hook pattern** | H1, H5 |

**Skeleton:**

```
[Hook: who published what, when, with two hard scope facts (license, size,
stars/downloads as of a date).]

[What it unblocks, in one sentence.] What is in it: [contents, concretely]. The
[specific component] is the notable part, because [the pain it removes].

[Performance, explicitly labelled as unreproduced by you: their numbers, at their
conditions.] [The mechanism behind the interesting part of the result.]

The limitation is [the real risk], and it is a serious one. [Concrete evidence of
the risk.] [What depending on it obliges you to own.]

[Close: the specific contribution or test that would help, and why it matters for
small projects.]
```

**Worked example (illustrative numbers only):**

```
One developer published fused attention kernels for the second-generation accelerators from the two non-incumbent silicon vendors on 2026-07-21. MIT licensed, 3,100 lines, 41 stars as of 2026-07-27.

It closes the piece that has kept alternative-silicon inference a research project rather than a deployment. What is in it: flash-attention forward and backward for BF16 and FP8, plus a paged key-value variant matching the memory layout the vendor runtime already uses. The paged variant is the notable part, because that is the file every port had to write by hand and get subtly wrong.

Reported throughput, which I have not reproduced: 0.86x the vendor's closed kernel at sequence length 4,096, and 1.2x at 32,768. The long-context crossover comes from a tiling choice that spends extra arithmetic to cut scratchpad round trips.

The limitation is maintenance surface, and it is a serious one. One author, no continuous integration against firmware releases, and a runtime interface that changed twice in 18 months. Building on this in production means owning it.

If you are evaluating alternative accelerators, it is worth an afternoon of benchmarking and worth a filed issue when it breaks. Small kernel repositories live or die on whether the first ten users report anything at all.
```

**Most common failure mode:** the limitation block goes soft ("of course it's early days"). The praise is only credible because the limitation is specific and costly. Name the risk in operational terms — who maintains it, what breaks, what you would own.

---

### Archetype 8 — The Correction

**Definition:** You were wrong; here is the update and what changed your mind.

| | |
|---|---|
| **Use when** | A previous public claim of the user's is now contradicted by evidence. Check `../../data/linkedin/corrections.jsonl` and `../../data/linkedin/posts.jsonl` for the original. **Required at least once per four posts, with #7.** |
| **Do not use when** | Nothing was actually wrong (a nuance is not a correction), or the original claim was someone else's. Never invent a correction to look humble — that is the most detectable fake move on the platform. |
| **Research artifact required** | The **original claim quoted with its date**, the new measurement or source that contradicts it, and the diagnosis of *why* the original reasoning failed. Plus the boundary: where the old reasoning still holds. |
| **Default hook pattern** | H1, H8 |

**Skeleton:**

```
[Hook: in [month year] I wrote [the wrong claim with its number]. Measured, it is
[correct number]. I was wrong.]

The reason is worth writing down. My [method] used [what you included]:
[the arithmetic]. What I left out is [the omitted factor with its numbers]. At
[conditions], [why the omission mattered].

The correction has a boundary. [Where the new result stops applying.] At
[other conditions] I measured [number], close to my original estimate. [The
one-sentence synthesis.]

I would still defend [the part of the method that was sound], because [reason].
The mistake was [the precise error, named in one clause].

[Close: what a reader who used your old number should do now, with the corrected
figures restated.]
```

**Worked example (illustrative numbers only):**

```
In March 2026 I wrote that memory bandwidth would cap batch-1 decode throughput on this accelerator generation at roughly 1.6x the previous one. Measured, it is 2.4x. I was wrong.

The reason is worth writing down. My arithmetic used off-package bandwidth alone: 4.8 against 3.2 TB/s, so 1.5x, plus a little for clocks. What I left out is on-package memory growing from 96 to 320 MB. At batch 1 with an 8B model in FP8, a real share of per-token weight traffic now comes from the on-package tier, so effective bandwidth beats the headline figure.

The correction has a boundary. That benefit shrinks as the model grows relative to cache. At 70B in BF16 I measured 1.7x, close to my original estimate. The wall is real, it moved, and where you land depends on whether your weights fit.

I would still defend the method. Bandwidth-first estimates are usually right for decode and they are the fastest way to sanity-check a vendor claim. The mistake was treating one memory tier as the whole memory system.

If you ran the same arithmetic, redo it with two tiers and your actual weight footprint. And if you cited my March number anywhere, the corrected figures are 2.4x for 8B-class models and 1.7x for 70B-class.
```

**Most common failure mode:** performing humility instead of correcting a fact. The post must restate the corrected number plainly enough that someone who quoted the old one can update. No self-flagellation, no "learning in public" framing, no thanking the audience for keeping you honest.

---

## 4. Assembly procedure

Ten steps, in order. Do not skip step 6 or step 7.

**Step 1 — Set the slug.** Apply §6 rules. Confirm `../../data/linkedin/drafts/<slug>.txt` does not already exist; if it does, the user is revising, so read it first.

**Step 2 — Extract the payload from the brief.** Copy into a scratch list, from `../../data/linkedin/briefs/<slug>.md`:
- the single checkable specific that is the point of the post (exactly one; if you list two, you have two posts — see voice.md §3 "One idea per post")
- the mechanism sentence (why, in terms of how it works, and where it stops)
- the tradeoff with an owner (helps whom, costs whom)
- the steel-man, in the strongest form you found during Gate 2
- the close (do / test / watch / discount)
- every number with its source URL and retrieval date

**Step 3 — Write the hook.** Pick a pattern from §2 using the archetype's "default hook pattern" row. Write three candidate hooks, run the hook rejection test (T1/T2/T3) on each, keep the survivor. If none survives, the brief is missing the specific — go back to research.

**Step 4 — Fill the archetype skeleton.** Use the bracketed template for the chosen archetype. Replace every slot. Any slot you cannot fill from the brief is a research gap, not a place to improvise.

**Step 5 — Insert the date discipline.** Every time-sensitive claim gets an absolute date. Use `2026-07-27` (today) for "as of" statements and retrieval dates. Never "last week", "recently", "just now".

**Step 6 — Cut 15% of the words (mandatory).** Count words. Target = 0.85 × count. Cut in this order until you hit the target:
1. adverbs and intensifiers (also catches voice.md §4b entries)
2. throat-clearing transitions ("That said", "Interestingly", "It turns out")
3. any sentence restating the previous sentence
4. qualifier stacks ("could potentially maybe")
5. the second example when you gave two of the same kind

```bash
python -c "t=open(r'../../data/linkedin/drafts/<slug>.txt',encoding='utf-8').read(); w=len(t.split()); print('words',w,'-> target',int(w*0.85))"
```

**Step 7 — The delete-the-first-line test (mandatory).** Delete the first line. Read the post. If it is as good or better, the deletion is permanent and you now need a new hook from §2 — the old first line was throat-clearing. Repeat until deleting the first line clearly damages the post. (voice.md §7)

**Step 8 — Rhythm pass.** Read aloud. Fix in place:
- three consecutive sentences of similar length → break one to under 8 words
- more than one em-dash in the whole post → convert extras to periods or commas (voice.md §4c)
- any paragraph over 4 lines → split at the logical seam
- any paragraph of a single short sentence, three or more times in a row → merge (that is the staircase)

**Step 9 — Run the §5 formatting checklist.** Every box. Then write the file:

```bash
mkdir -p ../../data/linkedin/drafts
# write the source to ../../data/linkedin/drafts/<slug>.md (body only, no front matter, no fold marker), then:
python3 tools/linkedin/format_post.py ../../data/linkedin/drafts/<slug>.md --out ../../data/linkedin/drafts/<slug>.txt --preview
```

The draft files contain the post body and nothing else: `<slug>.md` is what you edit, `<slug>.txt` is what `format_post.py` made of it and what gets inserted (`references/linkedin/formatting.md` §1). Notes, sources, and the fold marker live in the brief and in `references/linkedin/templates/post-draft.md`, not in the text that gets pasted into LinkedIn.

**Step 10 — Gate 3.** Run the linter and iterate to exit 0.

```bash
python tools/linkedin/lint_post.py ../../data/linkedin/drafts/<slug>.txt
```

ERROR findings are blocking — fix, do not argue. WARN findings need a one-line justification appended to the brief or a fix. Then hand off to `references/linkedin/quality-gate.md` for the scoring rubric and AI-tell audit, then Gate 4.

**STOP HERE.** Do not publish. Do not open a browser. Gate 4 requires the human to approve this exact text; Gate 5 requires the confidentiality check. Present: the `format_post.py --preview` block (the exact text, its UTF-16 count and the fold), plus the fold preview (first 200 characters), the hashtags, and the first-comment plan. Publishing procedure is in `references/linkedin/browser-ops.md` and starts only after explicit approval.

---

## 5. Formatting mechanics checklist

Copy this block into your working notes and check every line before running the linter. Rules restated from voice.md §5; that file is authoritative.

```
[ ] MARKDOWN — zero in <slug>.txt. In <slug>.md only **bold**, *italic*,
    ***bold-italic***, - / 1. lists and # headings, which format_post.py
    converts; no _italics_, [text](url) or backticks. Styling sparingly.
[ ] FOLD — first paragraph <= 200 characters, and it is a complete fact.
[ ] LENGTH — 900-1600 characters total. Hard cap 3000. Under 900 means the
    specific is missing, not that the post is tight.
[ ] PARAGRAPHS — every paragraph 2-4 lines. None longer.
[ ] BLANK LINES — exactly one between paragraphs. Never two in a row. No blank
    line between every sentence (the staircase).
[ ] LISTS — at most one list, at most 5 items, marker "-" or "1." or none.
    Never emoji markers.
[ ] EMOJI — 0 is the default, 1 is the absolute maximum, inline in a sentence
    only, never in the hook, never as a bullet.
[ ] HASHTAGS — 0 to 3, last line, own line, specific (#LLMInference not #AI).
[ ] EM-DASHES — at most 1 in the whole post.
[ ] ALL-CAPS — none for emphasis. Acronyms only.
[ ] LINKS — none in the body. Primary source URLs go in the first comment, and
    the post says so: "Link to the paper in the first comment." Body links only
    if the user explicitly accepts the reach hit.
[ ] NUMBERS — digits, with units and the baseline stated.
[ ] DATES — absolute (2026-07-27 or July 2026). Never "last week".
[ ] NAMES — no individual named as a negative example. Companies, artifacts, and
    public decisions only.
[ ] BAN LIST — re-read voice.md 4a/4b/4c/4d against the final text.
[ ] SEVEN LAWS — specific, mechanism, tradeoff with owner, steel-man, labelled
    uncertainty, usable close, zero slop.
```

---

## 6. The first comment

Links in the body suppress reach. The primary sources still have to be reachable, or the post fails the desk's own standard. Resolution: the post says where the link is, and the first comment carries it.

**Requirements.**

1. Post the first comment **immediately** after publishing, before any other engagement, from the same account. Late links get less traffic and look like an afterthought.
2. The post body must contain the pointer sentence, in the CLOSE block or on its own final line before hashtags: `Link to the paper in the first comment.` (Adapt the noun: pricing page, license, repository, model card.)
3. The comment contains, in this order:
   - 1–3 primary source URLs, each with a one-line label and a retrieval date
   - **one extra specific held back from the post** — a second table reference, the exact command you ran, a version number, a secondary figure. It rewards the reader who came looking and it proves the reading was real.
   - nothing else

**Banned in the first comment:** self-promotion, newsletter links, "follow me", calendars, DM invitations, a repeat of the post's thesis, more hashtags. Gate 6 applies here too — no reciprocal-engagement asks.

**Length:** 200–500 characters. Same ban list as the post body (voice.md §4). No markdown; comments render plain text as well.

**Copy-paste template:**

```
Sources:
- [Label], [URL] (retrieved 2026-07-27)
- [Label], [URL] (retrieved 2026-07-27)

One more thing that did not fit: [the held-back specific, with its location].
```

**Filled example (matching Archetype 1 above; placeholder URLs):**

```
Sources:
- Corvid-Mini pricing page, https://example.com/pricing (retrieved 2026-07-27)
- Launch benchmark config, https://example.com/repo/bench.yaml (retrieved 2026-07-27)

One more thing that did not fit: the benchmark harness sets cache_ttl to 3600 in bench.yaml line 41, so the cache never expired during the 5,000-request run.
```

**Recording it.** The first-comment text is part of what the human approves at Gate 4. Log it with the post in `../../data/linkedin/posts.jsonl` (format in `references/linkedin/state-schema.md`).

---

## 7. Slug rules

The slug names the brief, the draft, and the row in `../../data/linkedin/posts.jsonl`. All three must match exactly.

| Rule | Detail |
|---|---|
| Format | `YYYY-MM-DD-<kebab-subject>` (`references/linkedin/state-schema.md` §4): the date the brief was started, then the subject |
| Case | lowercase only |
| Separator | single hyphen; no underscores, spaces, or dots |
| Charset | `a-z`, `0-9`, `-` only. Strip apostrophes, slashes, parentheses. |
| Length | 61 characters maximum, date included (what `state.py` accepts) |
| Dates | only the leading date, and it never changes afterward, not even if publishing slips |
| Content | 2–5 words after the date: the subject, then the finding |
| Uniqueness | if taken, append `-2` |
| Stop words | drop "the", "a", "of", "and", "for" |

**Verify:**

```bash
python -c "import re,sys; s='<slug>'; print('OK' if re.fullmatch(r'\d{4}-\d{2}-\d{2}(-[a-z0-9]+)+',s) and len(s)<=61 else 'BAD')"
```

**Examples:**

| Topic | Bad slug | Good slug |
|---|---|---|
| Archetype 1 example | `Corvid_Mini_Pricing_2026-07-27.txt` | `2026-07-27-corvid-mini-cache-pricing` |
| Archetype 2 example | `2026-07-27-the-license-of-vantage-8b-and-what-it-means-for-teams` (63 chars) | `2026-07-27-vantage-8b-license-cap` |
| Archetype 5 example | `2026-07-27-agentarena` (no finding) | `2026-07-27-agentarena-no-tool-floor` |
| Archetype 8 example | `decode-bandwidth-correction` (no date) | `2026-07-27-decode-bandwidth-correction` |
