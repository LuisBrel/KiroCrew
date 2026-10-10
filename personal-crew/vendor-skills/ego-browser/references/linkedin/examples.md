# Examples — the calibration corpus

Annotated bad-to-good rewrites, full posts, and galleries of parts. Read the entry closest to your archetype immediately before drafting.

---

## READ THIS FIRST — the numbers here are fake

Every figure, version, price, and finding below is **invented to teach the form**. `41%`, `$0.55`, `1,240 tokens/sec`, `Vendor A` — none of it is real.

- **Never** copy a number, date, or claim from this file into a real post.
- **Never** cite this file as a source. It is not Tier 4; it is fiction.
- Copy the *moves*: where the number sits, how the concession is phrased, how the close hands the reader a test.

Real posts get their specifics from the claim ledger in `../../data/linkedin/briefs/<slug>.md` and nowhere else (`references/linkedin/research-protocol.md`).

Named stand-ins used throughout: **Vendor A / Vendor B** (model providers), **the framework** (an agent library), **the open-weights model**, **the accelerator**. Real project *categories* are named; fake numbers are never attached to a real product name.

---

## How to use this file

| You are about to | Read |
|---|---|
| Draft any post | §1 the rewrite closest to your failure risk, then §2 the annotated post for your archetype |
| Write the hook | §3 the hook gallery, then `references/linkedin/post-anatomy.md` §2 for the pattern definitions |
| Write the close | §4 the close gallery |
| Write the steel-man block | §5 the steel-man library |
| Reply to a comment | §6, paired with `references/linkedin/engagement.md` §2–3 |
| Write the first comment | §7 |
| See the whole loop once | §8 the walkthroughs |

**The one rule for using examples:** copy structure, never sentences. A sentence lifted from here is a fabricated claim in your post.

---

## 1. Twelve bad-to-good rewrites

Each entry: the bad post, a numbered diagnosis citing `references/linkedin/voice.md`, the rewrite, and what made it work. Every GOOD version passes `tools/linkedin/lint_post.py` with zero ERRORs.

---

### 1.1 The pure hype launch post

**BAD — do not imitate**

```
🚀 This changes EVERYTHING for AI agents.

Vendor A just dropped their new model and it is a total game-changer.

Faster. Cheaper. Smarter.

The future of automation is here. Thoughts? 👇

#AI #Innovation #Future #Tech #Agents #MachineLearning #LLM
```

**Diagnosis**

1. Banned opener — "changes everything" (§4a). Emoji in the hook (§5).
2. `game-changer` (§4b). ALL-CAPS emphasis (§4c).
3. Tricolon of one-word fragments (§4c).
4. Zero checkable specifics — Law 1 fails outright.
5. No mechanism (Law 2), no tradeoff (Law 3), no steel-man (Law 4).
6. "Thoughts? 👇" — engagement bait (Law 6).
7. Seven hashtags; limit is 3 (§5).
8. Staircase formatting, one sentence per line (§4c).

**GOOD**

```
Vendor A's new model prices uncached input at $0.55 per million tokens and cached input at $0.11.

The launch post leads with the 5x gap. The gap is real, but it only applies to the cached path, and caching requires a shared prefix across requests.

That distinction decides whether the number reaches your invoice. A support assistant with a fixed 2,000-token system prompt hits the cached path on nearly every call. A summarizer where every request carries a different document hits it never, and pays $0.55 throughout.

There is a second constraint under the same heading: the cache expires after 5 minutes. A low-traffic endpoint with a request every ten minutes never hits the cached rate at all, regardless of how well its prefixes match.

The fair reading: a headline built on the $0.11 path is defensible when the pricing page documents both rates, which this one does in the table under "prompt caching". Plenty of vendors publish one blended number and leave you to guess.

Before you model savings, count what fraction of your traffic shares a prefix and arrives inside five minutes of the last request. If it is under half, budget at the uncached rate.

#LLMInference
```

**Why it works.** Opens on two prices, names the mechanism (shared-prefix caching), splits the audience into who wins and who pays, credits the vendor for publishing both paths, closes with an arithmetic task the reader can do today.

---

### 1.2 The emoji-bullet listicle

**BAD — do not imitate**

```
5 things you MUST know about the new framework 🧵

✅ It's blazing fast
✅ Seamless integration
❌ No more boilerplate
🔥 Production ready
💡 Game-changing DX

Which one surprised you most? Comment below! 👇
```

**Diagnosis**

1. "🧵" thread opener (§4a); emoji above the fold (§5).
2. Emoji-prefixed bullets — the single loudest AI tell (§4c).
3. `seamless`, `game-changing` (§4b); "blazing fast" is an adjective where a number belongs.
4. ALL-CAPS "MUST" (§4c).
5. Five claims, zero verifiable (Law 1).
6. "Comment below!" — bait (Law 6).
7. "Production ready" asserted with no evidence — Law 5 (unlabelled claim).

**GOOD**

```
The framework's quickstart is 14 lines. The same agent in plain Python, with a while loop and a dict, is 31.

That 17-line difference is the entire value proposition, and it is worth being honest about what it buys. The framework handles retry, tool-call parsing, and trace logging. The 31-line version handles the first two badly and the third not at all.

Where it stops paying: the abstraction assumes one tool call per turn. Parallel calls route through a callback that the docs mark experimental, and the trace format is not stable across minor versions, so dashboards built on it break on upgrade.

The strongest case for adopting anyway is real — retry and tracing are exactly the code teams write worst by hand, and 17 lines of someone else's tested logic beats 17 lines of yours.

If you already have a retry wrapper and a logger, the trade is smaller than it looks. Write the 31 lines and keep the trace format you control.
```

**Why it works.** A line count is a specific anyone can check. It names what the abstraction buys before naming where it breaks, and the close is a real decision rule, not a question.

---

### 1.3 The staircase

**BAD — do not imitate**

```
AI is changing everything.

And most companies aren't ready.

They think it's about tools.

It's not about tools.

It's about mindset.

Let that sink in.
```

**Diagnosis**

1. "changing everything" (§4a); "Let that sink in" (§4a).
2. "It's not about X. It's about Y." (§4c).
3. One sentence per paragraph throughout — the staircase (§4c, linter SLOP009).
4. No specific, no mechanism, no source, no subject. Nothing here is checkable.
5. "most companies" — unsourced statistic shape (§4d).

**GOOD**

```
Of the 40 agent deployments described in Vendor B's 2026 customer survey, 31 report their largest cost line as retries, not tokens.

That inverts how most teams budget. Token pricing is the number on the pricing page, so it is the number that ends up in the spreadsheet, and retries are treated as an implementation detail to be fixed later.

The survey's own breakdown, table 3, suggests they are not a detail. Median retries per completed task is 2.4, and each retry pays full input cost, because a failed tool call does not resume — it replays the whole context.

The counter-argument is fair: a survey of customers who agreed to be surveyed skews toward large deployments, where retries dominate. A two-person team running 500 tasks a day may never see it.

If you are budgeting an agent system, price it at 2.4x your naive token estimate until you have your own retry data. Then replace my number with yours.
```

**Why it works.** Real paragraphs. A cited table. It states the survey's selection bias itself instead of waiting to be caught, and the close tells the reader to discard the borrowed number once they have a better one.

---

### 1.4 The engagement-bait ender

**BAD — do not imitate**

```
The new model scores 82 on the benchmark.

The previous version scored 71.

That's a big jump.

What do you think this means for the industry? Agree? Drop your take below and let's discuss! 👇

P.S. Follow me for daily AI insights.
```

**Diagnosis**

1. Real numbers present, but no mechanism (Law 2) and no tradeoff (Law 3).
2. "That's a big jump" — an adjective doing a measurement's job.
3. "Agree?", "Drop your take", "P.S. Follow me" — three bait forms (Law 6, §4c).
4. Staircase formatting (§4c).
5. "the industry" — vague abstraction standing in for a claim.

**GOOD**

```
The new model scores 82 on the benchmark, up from 71. The eval's own README says the test set was refreshed between the two runs.

That makes the 11-point gap unattributable. Some of it is a better model; some of it is a different test. The README does not say how much overlap the old and new sets share, and without that number the comparison cannot be recovered.

The leaderboard still shows both scores in one column, sorted, with no marker on the row where the set changed. A reader scanning it sees a ranking, not two rankings spliced together.

This is not an accusation. Refreshing a contaminated test set is the correct thing to do, and the maintainers documented that they did it, which is more than most leaderboards manage.

It does mean the headline is measuring two changes at once. If the score matters to a decision you are making, the honest move is to run both model versions against the same frozen set yourself. The harness supports pinning a set with one flag.
```

**Why it works.** Same two numbers, but the second look is a methodology problem that makes the comparison invalid — something only a reader of the README would know. It refuses to turn the finding into an accusation, and the close is a specific action.

---

### 1.5 The humblebrag anecdote

**BAD — do not imitate**

```
A CTO asked me last week: "How do we get started with AI agents?"

I said one word.

"Don't."

The room went silent.

Then I explained why, and by the end, they'd cancelled a six-month roadmap.

Sometimes the most valuable thing you can say is no.
```

**Diagnosis**

1. Fake-dialogue framing (§4c) plus the room-went-silent trope.
2. "last week" — relative date (§5, linter SUB003).
3. The post's subject is the author's cleverness, not a finding. Fails the stranger test (§7 of voice.md).
4. Zero specifics: no scale, no workload, no cost, no what-instead.
5. Unverifiable claim about a private conversation, implying authority (Law 5, §4d).

**GOOD**

```
I have now watched three agent projects get cancelled at the same point: when someone finally priced the retry path.

The shape repeats. A demo works at 1 task per minute. Production needs 400. At 2.4 retries per task and a 6,000-token context replayed on every retry, the token bill is roughly 3x the estimate the roadmap was approved on.

The mechanism is that retries replay context rather than resuming from the failure point. Most frameworks report the happy path, so the estimate is built on it.

The tell is always the same: the demo notebook runs one task and the business case extrapolates from its token count. Nobody re-runs it fifty times to find the retry distribution, because the notebook passes on the first attempt.

To be fair, none of this makes agents the wrong tool. Two of those three projects would have survived a correct estimate — they died from the surprise, not the cost.

If you are writing the business case, put the retry multiplier in the first version of the spreadsheet. Ask your framework what its median retry count is. If it cannot tell you, that is the finding.
```

**Why it works.** The experience is used as evidence for a mechanism, not as a story about the author. First person appears where it carries evidence. The close is a question to ask a vendor.

---

### 1.6 The fake-contrarian empty take

**BAD — do not imitate**

```
Everyone is hyping the new agent framework.

Nobody is talking about the fact that it's just a wrapper.

Hot take: it's overrated.

Most people get this wrong.
```

**Diagnosis**

1. Three banned openers in four lines: "Everyone is hyping" / "Nobody is talking about" / "Hot take" / "Most people get this wrong" (§4a).
2. "just a wrapper" — dismissal with no evidence. Negativity is not insight (voice.md §1).
3. No number, no file, no version. Nothing to check (Law 1).
4. No steel-man (Law 4) — and the post is *only* a position.
5. This is the failure mode the skill exists to avoid: the same emptiness as hype, wearing a skeptic's coat.

**GOOD**

```
The framework's core loop is 190 lines, and 140 of them are the retry and tool-parsing logic. I counted after a comment thread argued it was "just a wrapper".

The wrapper claim is half right, which is the interesting part. The orchestration is thin: a while loop over a message list. The 140 lines are not thin, and they encode failure handling that takes most teams two production incidents to learn.

So the honest framing is not wrapper-versus-framework. It is: are you buying orchestration, or are you buying somebody's incident history? The second is worth more and gets discussed less.

The strongest case against adopting it stands: 190 lines you did not write is 190 lines you cannot debug at 3am, and the retry logic is where you will need to.

Read the loop before you decide. It is one file, and 190 lines is a fifteen-minute read that settles the argument better than any thread about it.
```

**Why it works.** Same skeptical instinct, but it went and counted. It concedes the opposing claim is half right, reframes the question, and the close sends the reader to the primary source. Skeptical, not cynical.

---

### 1.7 The both-sides mush with no position

**BAD — do not imitate**

```
Is RAG dead now that context windows are huge?

On one hand, long context is simpler. No retrieval infrastructure.

On the other hand, RAG is cheaper and more precise.

Both approaches have their place. It really depends on your use case.

There's no one-size-fits-all answer. The key is to evaluate carefully.
```

**Diagnosis**

1. "X is dead" framing (§4a); opens with a rhetorical question as structure (§4c).
2. "it depends on your use case" / "no one-size-fits-all" / "evaluate carefully" — the post has no position (Law 3 requires a tradeoff *with an owner*).
3. Balanced to the point of vacancy: an AI tell (`references/linkedin/quality-gate.md` §4).
4. No numbers. "cheaper" and "more precise" are unquantified.
5. Abstract nouns doing the work: "approaches", "the key".

**GOOD**

```
At 128k context and $0.55 per million input tokens, stuffing a full document set into every request costs about $0.07 per call. The same query against a retrieval index costs about $0.004.

That is the whole decision, and it is arithmetic, not architecture. At 100 calls a day the difference is $2 a day and retrieval is not worth the infrastructure. At 100,000 calls it is $6,600 a day and it obviously is.

The precision argument runs the other way from what people expect. The model card's own retrieval score drops to 41% past 32k, so long context is not just more expensive at volume — it is less accurate on exactly the multi-fact queries retrieval was built for.

The case for long context is still strong below the crossover: no index to keep fresh, no chunking strategy to get wrong, no embedding model to migrate. Those are real costs that never show up in a cost-per-call comparison.

Find your own crossover. Multiply your daily call volume by $0.066. If that number would bother your finance team, you need retrieval.
```

**Why it works.** Takes a position by making it conditional on a number the reader can compute. Both sides get their strongest argument, but the post commits. "Find your own crossover" is a usable close.

---

### 1.8 The unsourced-statistic post

**BAD — do not imitate**

```
Studies show 87% of AI projects fail.

Research indicates that most teams underestimate data preparation by 3x.

Experts say the talent gap is the #1 blocker.

The data is clear: we have a fundamental problem in how we approach AI adoption.
```

**Diagnosis**

1. "Studies show" / "Research indicates" / "Experts say" — unsourced statistics, all banned (§4d).
2. Three numbers, zero traceable to a Tier 0/1 source (`references/linkedin/research-protocol.md`). Every one would be a hard fail in the brief.
3. "The data is clear" asserting a conclusion the post never supported.
4. No mechanism, no tradeoff, no steel-man.
5. Would be a Gate 1 failure before drafting: no claim ledger rows exist.

**GOOD**

```
The "87% of AI projects fail" figure that keeps appearing in my feed traces back to a 2019 vendor blog post, which cites an analyst note that is no longer public.

I spent twenty minutes trying to find the primary source. The chain runs: LinkedIn post cites newsletter, newsletter cites vendor blog, vendor blog cites an analyst PDF, analyst PDF is a dead link. Nobody in the chain states the sample, the definition of "fail", or the year.

This matters more than the number being wrong. A statistic with no reachable definition cannot be argued with, so it gets used to support whatever the writer already believed.

The generous reading: project failure rates are high, and the people quoting it are directionally right even without a source. I would rather be directionally right with a citation.

If you are about to quote a failure-rate statistic, click through to the primary source first. If you cannot reach it in three clicks, say "I could not verify this" or drop it.
```

**Why it works.** Turns the absence of a source into the finding. The specific is the citation chain itself — checkable by anyone. Steel-mans the people using the number, then holds a standard.

---

### 1.9 The markdown-in-body post

**BAD — do not imitate**

```
## Why the new accelerator matters

**Three key points:**

1. **Memory bandwidth**: 3.2 TB/s
2. **Price**: `$28,000` per unit
3. **Availability**: [see the spec sheet](https://example.com/spec)

> The bandwidth is the story here.

---

Read more in my newsletter!
```

**Diagnosis**

1. Every markup element renders as literal characters on LinkedIn: `##`, `**`, backticks, `[text](url)`, `>`, `---` (§5, linter FMT001).
2. Body URL inside a markdown link — reach penalty *and* broken rendering (FMT011).
3. "Read more in my newsletter" — promotional bait (Law 6).
4. The numbers are present but nothing is done with them: no mechanism, no tradeoff, no comparison.

**GOOD**

```
The new accelerator lists 3.2 TB/s of memory bandwidth at $28,000 per unit. The part it replaces did 2.0 TB/s at $17,000.

Bandwidth per dollar is essentially flat: 114 MB/s per dollar versus 118. For inference workloads that are bandwidth-bound rather than compute-bound, which is most decode, that means the new part is not cheaper per token. It is faster per unit, which matters only if you are rack-limited rather than budget-limited.

That is a real distinction and it splits the buyers. If you are out of floor space or power, paying 65% more for 60% more bandwidth in the same slot is straightforwardly correct. If you have space and a fixed budget, two of the old parts beat one of the new.

The counter-case is that flat bandwidth-per-dollar across a generation is itself notable, because it has usually gotten worse.

Work out which limit you are actually against before reading any launch benchmark. Rack-limited and budget-limited buyers should reach opposite conclusions from the same spec sheet.

#Accelerators
```

**Why it works.** Plain text throughout. Derives a new number (bandwidth per dollar) from two published ones, and that derivation is the insight. The tradeoff has two named owners who should decide differently.

---

### 1.10 The hashtag wall

**BAD — do not imitate**

```
Interesting new paper on model distillation. Worth a read.

#AI #ML #MachineLearning #DeepLearning #ArtificialIntelligence #DataScience #LLM #LLMs #NLP #Tech #Innovation #Future #Research #Papers #Distillation
```

**Diagnosis**

1. Fifteen hashtags; limit is 3 (§5, FMT003).
2. "Interesting... worth a read" — the post contains no information. Fails the stranger test.
3. No paper named, no finding, no number, no link plan.
4. Length under the 900-character working range: a symptom that no research happened (LEN001).

**GOOD**

```
A distillation paper posted 2026-07-09 reports a student model matching 96% of teacher accuracy at 12% of the parameters.

The number in appendix D is the useful one: it took 40,000 teacher inferences to generate the training set.

That reframes distillation as a cost-shifting technique rather than a cost-saving one. You pay the teacher's inference bill once, up front, in exchange for a cheaper serving bill forever. Whether that trades well depends entirely on your serving volume.

At 40,000 teacher calls, roughly $220 at current pricing, the breakeven against just serving the teacher is somewhere near 300,000 student requests. Below that, distillation costs more in total.

The paper does not hide this — appendix D is where the honest numbers usually live, and it is there. The framing in the abstract is about accuracy retention, which is the more publishable result.

If you are considering distillation, compute your breakeven volume before your accuracy target. The accuracy question is settled; the volume question is yours.

#Distillation
```

**Why it works.** One hashtag. The specific comes from the appendix, which is the signature of having read the paper. Derives a breakeven and shows the inputs.

---

### 1.11 The "thread" that should be one post

**BAD — do not imitate**

```
🧵 1/7 A thread on why your RAG pipeline is broken.

2/7 First, chunking. Most people chunk wrong.

3/7 Second, embeddings. Your model is probably outdated.

4/7 Third, reranking. Are you even reranking?

5/7 Fourth, evaluation. You're not measuring recall.

6/7 Fifth, metadata. Underrated.

7/7 That's it. Follow for more RAG content. Repost if this helped!
```

**Diagnosis**

1. "🧵 Thread" opener (§4a); emoji in the hook (§5).
2. LinkedIn is not a thread format — numbered fragments read as a broken post.
3. Six claims, none supported. "probably outdated", "underrated" carry no information.
4. "Are you even reranking?" — rhetorical question as structure (§4c).
5. "Follow for more" + "Repost if this helped" — bait (Law 6, §4c).
6. Six topics means no topic. voice.md §3: one idea per post.

**GOOD**

```
Swapping the reranker in a retrieval pipeline moved recall@5 from 0.71 to 0.88 on our eval set. Changing the chunking strategy moved it 0.02.

I had the priority backwards for about two months. Chunking gets most of the discussion because it is the first thing you build and the easiest thing to have an opinion about. Reranking gets less because it feels like a bolt-on.

The mechanism is that chunking errors and ranking errors are not independent. A slightly wrong chunk boundary is usually recoverable if the ranker is good enough to surface the neighbouring chunk. A good chunk that ranks 11th is simply not retrieved.

Chunking still matters where documents have hard structure — tables split across a boundary are unrecoverable regardless of ranker quality. That case is real and it is why the advice exists.

If your recall is bad, measure the reranking step before you rewrite the chunker. The eval takes an afternoon and it will tell you which of the two you actually have.
```

**Why it works.** Picks the one claim from the six that has evidence and drops the rest. Two numbers with a stated eval. Admits the author's own wrong ordering, which is what makes the mechanism credible.

---

### 1.12 The correct-but-boring post (finding buried in paragraph four)

**BAD — do not imitate**

```
Vendor A released a new model version this week. As many of you know, model releases have become increasingly frequent in the AI space.

The release includes improvements to instruction following and a longer context window. The documentation has been updated accordingly.

There are various changes to the API surface as well, which developers should review before upgrading.

One thing I noticed is that the default temperature changed from 0.7 to 1.0, which means anyone who did not set it explicitly will see different outputs after the upgrade.

Overall it is a solid release and worth exploring.
```

**Diagnosis**

1. The actual finding — a silently changed default that breaks reproducibility — is in paragraph four, below the fold, where nobody reads it.
2. Opens with throat-clearing: "As many of you know" plus "in the AI space" (§4b).
3. "this week" — relative date (SUB003).
4. Paragraphs 1–3 contain no information ("various changes", "accordingly").
5. "worth exploring" — a close that asks nothing and offers nothing (Law 6).

**GOOD**

```
Vendor A's new model version changed the default temperature from 0.7 to 1.0. If you never set it explicitly, your outputs changed on upgrade and nothing in the release notes says so.

I found it in the API reference diff, not the changelog. The parameter table lists the new default; the changelog covers instruction following and context length.

The practical effect is narrow but sharp: anyone relying on default-temperature output for tests, snapshots, or cached responses now has a silent behaviour change. Anyone who set temperature explicitly, which is most production code, is unaffected.

Defaults are genuinely hard to change well — leaving a bad default forever is also a real cost, and 1.0 is the more standard choice. The complaint is about the disclosure, not the decision.

If you upgraded, grep your codebase for calls that omit temperature. That is the whole exposure, and it takes one search to know whether you have it.
```

**Why it works.** Same finding, promoted to the hook, where it belongs. Names where the finding was found (the reference diff, not the changelog), bounds the blast radius, separates the decision from the disclosure, and closes with a one-command check.

---

## 2. Four fully annotated posts

Annotations sit outside the post blocks so the post text stays copy-pasteable and lint-clean. `--- FOLD ---` marks roughly where "…see more" cuts on mobile; the marker is never in the draft file.

---

### 2.1 Archetype 1 — The Missing Number

```
Vendor A's new inference endpoint reports 1,240 tokens per second. That figure is measured at batch 64.

--- FOLD (~200 chars) ---

Most production traffic does not run at batch 64. Interactive workloads run at batch 1 to 4, because requests arrive when users send them, not in convenient groups.

The same endpoint's own docs list 385 tokens per second at batch 1, in the table below the headline. That is the number an interactive product will see, and it is 3.2x lower than the one in the announcement.

The gap is not a rounding difference. It changes which product you can build: 385 tokens per second is roughly 12 words a second of streamed output, which reads fine in a chat window and fails a live-translation feature.

Batching is not a trick — it is how accelerators stay busy, and 1,240 is a real number for a real workload. Anyone running offline evaluation or bulk document processing should use it.

If your traffic is interactive, plan on 385 and treat anything above it as upside. The batch-1 row is in the same table as the headline, which is more than most vendors publish.

#LLMInference
```

| Block | Lines | What it does | Source tier |
|---|---|---|---|
| HOOK | 1 | Two facts: the number, and the condition attached to it. Complete above the fold. | Tier 1 (announcement) + Tier 0 (docs table) |
| CONTEXT | 2 | Why the condition matters, in one plain observation about how traffic arrives. | none needed — reasoning |
| SECOND LOOK | 3 | The buried number and the derived ratio. The post's payload. | Tier 0 (docs table) |
| STEEL-MAN | 4 | Concedes batching is legitimate and names who should use the headline number. | none needed |
| CLOSE | 5 | A planning figure to use, plus credit where due. | Tier 0 |

Hook pattern: **H3, the two numbers that do not match** (`spec_contradiction`) (`references/linkedin/post-anatomy.md` §2). Ledger rows would cover 1,240 / batch 64 / 385 / 3.2x.

---

### 2.2 Archetype 2 — The Fine Print

```
The open-weights model everyone is evaluating this month ships under a license that caps commercial use at 700 million monthly active users. Clause 2 also requires attribution in your product UI.

--- FOLD (~200 chars) ---

The MAU cap gets discussed. The attribution requirement does not, and it is the one that will reach a product review, because it asks for a visible change to a screen somebody owns.

Attribution clauses are also the ones that survive acquisition diligence, where a lawyer reads the license line by line rather than skimming for the revenue threshold.

Clause 2 reads that any product using the model must display a notice stating the model name. It does not specify placement, size, or whether an About page counts. That ambiguity is the problem: legal will read it conservatively, and design will find out late.

The license is still permissive in the ways that matter for almost everyone. Under 700 million MAU covers every company I have worked at, and attribution is a smaller ask than a revenue share.

If you are evaluating this model, send clause 2 to whoever owns your UI before you send benchmarks to whoever owns your budget. The second conversation is easy; the first one has a queue.
```

| Block | What it does | Source tier |
|---|---|---|
| HOOK | Two license facts. Names the clause number, which proves the license was opened. | Tier 0 (LICENSE file) |
| CONTEXT | Explains why the *less* discussed clause is the consequential one. | none |
| SECOND LOOK | Quotes the clause's scope and names the specific ambiguity. | Tier 0 |
| STEEL-MAN | Concedes the license is permissive and the cap is irrelevant to most readers. | none |
| CLOSE | A sequencing instruction, and a reason grounded in how orgs work. | none |

Hook pattern: **H7, the license clause** (`license_clause`). Note there is no hashtag: optional, and this post does not need one.

---

### 2.3 Archetype 5 — The Eval Gap

```
The agent benchmark everyone is citing scores tasks as passed when the final answer matches. It does not check whether the agent's tool calls succeeded.

--- FOLD (~200 chars) ---

That means an agent can call a broken tool, get an error, guess the answer from its own priors, and score a pass. The harness code makes this explicit: scoring reads the last message and compares it to the expected string.

I ran the published traces for the top-scoring model and counted 18 of 200 passing tasks where at least one tool call returned an error and the final answer was still correct. That is 9% of the score attributable to lucky guessing rather than tool use.

The benchmark authors are not hiding this. The traces are published, which is how I could count it, and answer-matching is the only scoring method that generalizes across arbitrary tools.

If you are choosing an agent framework on this benchmark, download the traces and count error-then-correct cases yourself. It is a twenty-line script, and the ranking may not survive it.

#Evals
```

| Block | What it does | Source tier |
|---|---|---|
| HOOK | States what the eval measures and, in one sentence, what it omits. | Tier 0 (harness code) |
| CONTEXT | The failure mode the omission permits, traced to the scoring implementation. | Tier 0 |
| SECOND LOOK | An original measurement — the author counted. Strongest possible specific. | Tier 0, own measurement |
| STEEL-MAN | Credits the authors for publishing traces and concedes answer-matching is defensible. | none |
| CLOSE | A reproducible check, sized honestly ("twenty-line script"). | none |

Hook pattern: **H8, the reproduction result** (`personal_run_result`). The 18/200 count is the post's reason to exist; without it this is an opinion about benchmarks.

---

### 2.4 Archetype 8 — The Correction

```
On 2026-07-06 I posted that the framework's retry logic replays the full context on every retry, and priced agent workloads at 2.4x the naive token estimate on that basis. A maintainer showed me the code. That was wrong.

--- FOLD (~200 chars) ---

Retries resume from the last successful tool call. The context is rebuilt, but cached prefix tokens are billed at the cached rate, so the real multiplier is nearer 1.3x than 2.4x for typical workloads.

The error came from reading the retry wrapper and not the caching layer underneath it. The wrapper does reconstruct the message list, which is what I saw. What I missed is that reconstruction hits the same prefix, so most of it is cached.

The underlying point survives in weaker form. Against a naive token estimate, 1.3x is still a multiplier most budgets omit, and it still belongs in the spreadsheet. The figure I published was wrong by roughly double.

If you priced anything off the earlier number, re-run it against 1.3x instead. The caching layer sits in the same directory as the retry wrapper, which is where I should have looked.
```

| Block | What it does | Source tier |
|---|---|---|
| HOOK | The error, the correction, and who surfaced it — in the first three sentences. No burying. | Tier 0 + Tier 1 (maintainer) |
| CONTEXT | The corrected mechanism, stated precisely. | Tier 0 (code) |
| SECOND LOOK | *Why* the error happened. This is what makes a correction useful rather than performative. | none |
| STEEL-MAN | Inverted here: states honestly what survives and what does not, without rescuing the original claim. | none |
| CLOSE | Tells anyone affected exactly what to redo. | none |

Hook pattern: **`correction_admission`** — the correction states itself, and no hashtag. Per `references/linkedin/engagement.md` §4, a thesis-level error escalates to a post like this one, logged in `../../data/linkedin/corrections.jsonl`.

---

## 3. Hook gallery

Fifteen hooks that clear the fold and the ban list. Pattern names match `references/linkedin/post-anatomy.md` §2.

| # | Pattern | Hook | Why it clears |
|---|---|---|---|
| 1 | H1 bare number | "Uncached input on the new endpoint is $0.55 per million tokens." | A fact in nine words. Nothing to promise. |
| 2 | H1 bare number | "The model card puts retrieval accuracy at 41% past 32k tokens." | Names where the number lives, which proves it was read. |
| 3 | H2 quoted footnote | "Footnote 7 of the paper: 'we exclude runs that failed to converge.' Thirty-one of 96 runs failed to converge." | The quote plus the count the quote implies. |
| 4 | H2 quoted footnote | "The model card's out-of-scope section names medical advice. The launch demo answers a medical question." | Two primary sources in direct conflict. |
| 5 | H3 two numbers | "The benchmark reports 1,240 tokens per second. The docs table reports 385 at batch 1." | The gap is the post; no adjective needed. |
| 6 | H3 two numbers | "The announcement says 128k context. The retrieval curve flattens at 8k." | Claim versus measurement, both first-party. |
| 7 | H4 config default | "The new version changed default temperature from 0.7 to 1.0, and the changelog does not mention it." | A silent default change is inherently consequential. |
| 8 | H4 config default | "The framework retries three times by default, and each retry pays full input cost." | Default plus its financial consequence. |
| 9 | H5 date pair | "The deprecation notice went up 2026-06-02. The replacement API shipped 2026-07-18. The old one stops accepting traffic 2026-08-01." | Three dates that describe a squeeze without characterizing it. |
| 10 | H5 date pair | "The paper posted 2026-03-14. The code landed 2026-07-09, without the RL training loop." | The gap between claim and artifact. |
| 11 | H6 arithmetic | "At 100,000 calls a day, the long-context approach costs $6,600 more than retrieval. At 100 calls, it costs $2 more." | Same formula, two volumes, opposite conclusions. |
| 12 | H6 arithmetic | "40,000 teacher inferences to build the training set puts distillation breakeven near 300,000 student requests." | A derived number the reader can re-derive. |
| 13 | H7 license clause | "Clause 2 requires the model name to appear in your product UI. It does not say where." | A clause plus the ambiguity that makes it expensive. |
| 14 | H8 reproduction | "I counted 18 of 200 passing tasks where a tool call errored and the answer was still scored correct." | An original measurement. The strongest hook available. |
| 15 | H8 reproduction | "I could not reproduce the headline number. The eval script pins a seed the paper does not report." | A failed reproduction with the specific reason. |

### Eight rejected hooks

| Rejected hook | Why |
|---|---|
| "This changes everything for AI agents." | §4a banned opener; no content. |
| "Everyone is talking about the new model. But nobody mentions the cost." | §4a exhausted formula. Fix: lead with the cost. |
| "Hot take: agent frameworks are overrated." | §4a; a position with no evidence. |
| "🚨 BREAKING: new model just dropped" | §4a, emoji in hook (§5), relative-date framing. |
| "Wild." | §4a single-word opener. |
| "The number is worse than you think." | A promise of a fact, not a fact. State the number. |
| "Let me be blunt about what nobody will say." | §4a twice, plus implied insider access (§4d). |
| "5 things you must know about inference costs." | Listicle framing; "must know" asserts stakes instead of showing them. |

---

## 4. Close gallery

Ten usable closes. Each hands the reader an action, a test, a threshold, or a reason to discount.

1. "If your traffic is interactive, plan on 385 tokens per second and treat anything above it as upside."
2. "Before you model savings, count what fraction of your traffic shares a prefix. If it is under half, budget at the uncached rate."
3. "Download the traces and count error-then-correct cases yourself. Twenty-line script, and the ranking may not survive it."
4. "Grep your codebase for calls that omit temperature. That is the whole exposure."
5. "Send clause 2 to whoever owns your UI before you send benchmarks to whoever owns your budget."
6. "Multiply your daily call volume by $0.066. If that number would bother your finance team, you need retrieval."
7. "Ask your framework what its median retry count is. If it cannot tell you, that is the finding."
8. "Read the loop before you decide. It is one file, and fifteen minutes settles the argument."
9. "If you priced anything off my earlier figure, re-run it at 1.3x."
10. "Run your own document mix through the harness before trusting either number, including mine."

### Six rejected closes

| Rejected | Why |
|---|---|
| "Thoughts?" | Law 6, engagement bait (linter SLOP004). |
| "What's your experience? Drop it below!" | Bait. |
| "Follow me for more AI insights." | Self-promotion (§4c). |
| "The future is going to be interesting." | Says nothing. |
| "Overall, a solid release worth exploring." | No action, no threshold, no position. |
| "Agree or disagree? Let me know!" | Bait, and it invites a poll instead of a reading. |

---

## 5. Steel-man library

Eight generous counter-arguments followed by a held position. This block is Law 4, and it is the most-skipped block in the skeleton.

**1. Open versus closed weights.**
The case for closed weights is not just commercial. A provider that controls deployment can patch a jailbreak in hours across every user, and can decline a use case after launch — neither of which is possible once weights are public. That is a real safety property, not a pretext.
I still favour open weights for anything I have to debug, because I cannot instrument a model I cannot host.

**2. Benchmark validity.**
Benchmarks deserve more credit than they get. Before MMLU-style evals, model comparison was vibes and cherry-picked demos, and a flawed shared ruler beat no ruler at all.
I still would not choose a model on a public benchmark, because contamination is undetectable from the outside and your workload is not the test set.

**3. Agent frameworks versus plain code.**
The strongest case for a framework is not the abstraction, it is the incident history: retry, backoff, and trace logging are exactly the code that teams write badly by hand and only fix after an outage.
I still start with plain code, because 200 lines I wrote are debuggable at 3am and 200 lines I imported are not.

**4. RAG versus long context.**
Long context genuinely removes a whole subsystem: no index to keep fresh, no chunking strategy to get wrong, no embedding model to migrate when it is deprecated. Those costs are real and never appear in a cost-per-call comparison.
I still build retrieval above a few thousand calls a day, because the crossover is arithmetic and it arrives sooner than people expect.

**5. Fine-tuning versus prompting.**
Prompting advocates are right that most fine-tunes are premature. A prompt is versioned, reviewable, and reversible in one deploy, and a surprising share of fine-tuning projects are working around a prompt nobody iterated on.
I still fine-tune for output format compliance, because that is the one thing prompting keeps failing at under load.

**6. On-prem versus API.**
The API case is strong on total cost: someone else handles capacity, upgrades, and the 3am page, and per-token pricing has fallen faster than most hardware amortization schedules.
I still keep one workload on-prem, because a vendor's deprecation calendar is not mine and the migration cost is discovered at the worst time.

**7. Small models versus frontier.**
Frontier models earn their price on the tasks nobody scoped: the request that falls outside the spec, where a small model fails silently and a large one degrades gracefully.
I still route the scoped 80% to a small model, because the cost difference funds the evaluation work that finds the other 20%.

**8. Human teleoperation in robotics demos.**
Teleoperated demos are legitimate research communication. They show the mechanical capability is solved, which is genuinely hard, and separating manipulation from autonomy is normal staged engineering.
I still want the autonomy percentage stated in the video description, because without it the viewer cannot tell which half they are watching.

---

## 6. Comment reply examples

Eight pairs, one per class in `references/linkedin/engagement.md` §2. Reply length and objective follow that table.

**1. `agree_adds`**
> "Same pattern here — we measured 2.1 retries per task on a 4,000-token context, so your 2.4 tracks."
Reply: "2.1 at 4k is a useful data point, thanks — it suggests the multiplier scales with context length rather than task complexity, which I had not separated. Did you see it move when you shortened the system prompt?"

**2. `disagree_evidence`**
> "This is wrong. Batch 64 is achievable in production with continuous batching. We run it."
Reply: "Continuous batching is a fair correction and I should have named it — it does get interactive traffic to much higher effective batch sizes. My 385 figure is the vendor's static batch-1 row, so it is a floor, not a forecast. What effective batch size do you actually see at your P99?"

**3. `correction_valid`**
> "The pricing changed on 2026-07-22. Cached input is $0.09 now, not $0.11."
Reply: "You are right, and my number is three days stale — it is $0.09 as of 2026-07-22. That moves the crossover I quoted down by about 15%. Correcting it in a pinned comment now."

**4. `real_question`**
> "Does the 41% retrieval figure hold for code, or is it prose-only?"
Reply: "Prose only — the eval set is documents, and the model card does not report a code split. I do not know whether it holds for code, and the honest way to find out is running the harness on your own repository; it takes about ten minutes."

**5. `vague_praise`**
> "Great insights, thanks for sharing!"
Reply: none. React and move on (§2 says reply only if the commenter is credible per §7 *and* you have a new specific).

**6. `promo_spam`**
> "Love this! I help AI founders scale to $10k MRR — DM me for a free audit 🚀"
Reply: none. Recommend the user delete or report it. Do not engage.

**7. `hostile`**
> "Classic armchair analysis from someone who has clearly never shipped anything."
Reply: none. If a technical claim were buried in it, reclassify as `disagree_evidence` and answer only that claim, once.

**8. `source_request`**
> "Source for the 385 number?"
Reply: "Vendor A's inference docs, the throughput table under 'Batching' — batch-1 row. Same table as the 1,240 headline. Link is in the first comment."

---

## 7. First-comment gallery

The first comment carries the links (LinkedIn suppresses reach on posts with body URLs) plus one specific held back from the post. No self-promotion. See `references/linkedin/post-anatomy.md` §6.

**1. Paper post**
```
Paper: https://example.com/paper (retrieved 2026-07-24). The convergence footnote is number 7, page 9.
Code: https://example.com/repo (retrieved 2026-07-24) — note the RL loop is not in this release.

One more number I left out: the 31 excluded runs used the same seed as the 65 they kept, which makes the exclusion harder to explain than a hyperparameter difference would.
```

**2. Pricing post**
```
Pricing page: https://example.com/pricing (retrieved 2026-07-26). The cached-path row is in the table below the headline table.
Caching docs: https://example.com/docs/caching (retrieved 2026-07-26).

Held back for length: the cache TTL is 5 minutes, which means low-traffic endpoints never hit the cached rate at all.
```

**3. Benchmark post**
```
Harness: https://example.com/harness (retrieved 2026-07-25) — scoring is in score.py, roughly line 40.
Published traces: https://example.com/traces (retrieved 2026-07-25).

My counting script, if you want to check the 18/200: it reads each trace, flags any tool call with a non-null error, and checks whether the final answer still matched. Twenty lines, no dependencies.
```

**4. Correction post**
```
The code I misread: https://example.com/repo/retry.py (retrieved 2026-07-27).
The caching layer I missed: https://example.com/repo/cache.py (retrieved 2026-07-27).
My original post: [link to the earlier post]

The maintainer who corrected me did it in a reply on the original post, not privately. That is the better way to do it and I would rather it happened in public.
```

---

## 8. Three end-to-end walkthroughs

Abbreviated but concrete. Each shows the whole loop: trigger, brief, Gate 2, archetype, draft, linter, first comment.

---

### 8.1 Straightforward: the thesis held

**Trigger.** User: "write a post about the new inference endpoint pricing."

**Brief highlights** (`../../data/linkedin/briefs/2026-07-26-inference-endpoint-cached-pricing.md`):

| ID | Claim | Source | Tier | Retrieved |
|---|---|---|---|---|
| C1 | Uncached input $0.55/M tokens | vendor pricing page | 0 | 2026-07-26 |
| C2 | Cached input $0.11/M tokens | same table | 0 | 2026-07-26 |
| C3 | Caching requires a shared prefix | caching docs | 0 | 2026-07-26 |
| C4 | Cache TTL is 5 minutes | caching docs | 0 | 2026-07-26 |
| C5 | Competing vendor publishes one blended rate | Vendor B pricing | 0 | 2026-07-26 |

Counter-source: Vendor A's own developer forum thread arguing the cached path covers most real traffic (Tier 1).

**Gate 2 falsification.** Thesis: "the 5x saving is narrower than advertised." Searched for evidence the cached path dominates real traffic. Found the forum thread (counter) and the 5-minute TTL (supporting). **Outcome: thesis narrows** — from "the saving is overstated" to "the saving depends on prefix sharing and traffic rate, and the TTL is the part nobody mentions."

**Archetype.** 2, The Fine Print — the finding is a documented constraint, not a missing number. Rotation checked: last five were 1, 5, 3, 7, 1, so 2 is clear.

**Final post.** The §1.1 GOOD example above, extended with the TTL point.

**Linter.** `python tools/linkedin/lint_post.py ../../data/linkedin/drafts/2026-07-26-inference-endpoint-cached-pricing.txt` → exit 0, no ERRORs, no WARNs. 1,190 characters, inside the 900–1,600 range. Presented at Gate 4, approved unchanged.

**First comment.** Gallery example §7.2.

---

### 8.2 Gate 2 killed the thesis, and the post got better

**Trigger.** User: "everyone's saying the new agent benchmark is contaminated — post about that."

**Original thesis.** "The benchmark's test set leaked into training data, so the scores are inflated."

**Gate 2 falsification, three searches.**
1. Searched for a contamination analysis. Found one, by the benchmark authors: they ran an n-gram overlap check and published it. Overlap was 0.3%, which is low.
2. Searched the repo issues for "contamination". Found a closed issue where a third party reproduced the overlap check and agreed.
3. Searched for the contamination claim's origin. Traced it to a single Tier 4 post that cited nothing.

**Outcome: thesis dies.** The contamination claim is unsupported, and the authors did the work the critics assumed they skipped.

**What happened next.** Rather than abandon the topic, the falsification searches had surfaced something real: while reading the harness to check contamination, the scoring method turned out to ignore tool-call failures. That is a bigger finding than contamination, and it is checkable.

**New thesis.** "The benchmark's problem is not contamination, it is that scoring cannot see failed tool calls."

**Archetype.** 5, The Eval Gap.

**Final post.** The §2.3 annotated post above.

**Linter.** Exit 0 after one rewrite; the first draft tripped SLOP001 on "unpack" and SUB002 on "9% better" with no baseline. Both fixed by rewording.

**Lesson.** Gate 2 is not a formality that occasionally blocks a post. It is the step that most often *finds* the post. The dead thesis was logged in `../../data/linkedin/ideas.jsonl` with `status: rejected` and the reason, so nobody re-pitches it.

---

### 8.3 A correction, three weeks later

**Trigger.** T+30 sweep (`references/linkedin/engagement.md` §1) on an earlier post. A maintainer's comment, classed `correction_valid`, showed the retry cost multiplier was wrong.

**Verification before conceding.** Read `retry.py` and `cache.py` in the repo (Tier 0). The maintainer was right: reconstruction hits the cached prefix, so the multiplier is ~1.3x, not 2.4x.

**Correction ladder.** The error was in the post's central number and the thesis was built on it, so this is severity `thesis` → remedy `new_post` (§4 of engagement.md). Logged to `../../data/linkedin/corrections.jsonl` referencing the original post's `post_slug`, with the follow-up post's slug in `notes`.

**Archetype.** 8, The Correction. Also satisfies the rotation rule requiring one of every four posts to be archetype 7 or 8.

**Final post.** The §2.4 annotated post above.

**Linter.** Exit 0. One WARN, SUB005, for four uses of "I" — justified in the brief: a correction post is first-person by nature, and each instance carries evidence about what the author did or missed.

**First comment.** Gallery example §7.4, linking both the code file misread and the one missed.

**Outcome worth noting.** This post drew more credible-practitioner comments than the original. Per `references/linkedin/engagement.md` §7, that is the desk's success metric — not impressions.

---

## Handoff

| Next step | File |
|---|---|
| Structure a post around a chosen archetype | `references/linkedin/post-anatomy.md` |
| Audit a draft before the linter | `references/linkedin/quality-gate.md` |
| The laws and ban lists these examples obey | `references/linkedin/voice.md` |
| Triage and answer the comments | `references/linkedin/engagement.md` |
