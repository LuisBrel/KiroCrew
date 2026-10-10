# Quality Gate — the self-audit a draft must survive

The human-judgment audit that runs between "a draft exists" and "a human sees it": seven blocking law checks, a 30-point scorecard, an AI-tell sweep, hard fails, and the exact packet to show the user at Gate 4.

## Preconditions

Do not start this file until all of these are true:

| Precondition | Where it lives |
|---|---|
| A complete brief with a claim ledger exists | `../../data/linkedin/briefs/<slug>.md` (Gate 1) |
| The falsification attempt is recorded in the brief | Gate 2, `references/linkedin/research-protocol.md` |
| A full draft exists as plain text | `../../data/linkedin/drafts/<slug>.txt` |
| One archetype was chosen deliberately, and written at the top of the brief | references/linkedin/desk.md archetypes 1–8 |
| `../../data/linkedin/voice-profile.md` has been read this session | employer limits, claimable authority |

If any row is false, stop and go back. This audit cannot repair missing research. Scoring a draft built on three secondary sources produces a low number and no fix.

## Order of operations — do not reorder

```
1. Draft exists                        ../../data/linkedin/drafts/<slug>.txt
2. THIS FILE: 7-law checklist          any NO = blocking
3. THIS FILE: 30-point scorecard       threshold 24, no criterion at 0
4. THIS FILE: AI-tell audit            18 manual tells
5. THIS FILE: hard-fail check          delete-and-restart, not edit
6. Rewrite once, addressing every failure at once
7. Re-run steps 2-5 on the rewrite
8. python tools/linkedin/lint_post.py ../../data/linkedin/drafts/<slug>.txt     ← Gate 3, exit 0
9. Present the packet (§7 below)                            ← Gate 4/5, STOP
```

**This file is the judgment audit. `tools/linkedin/lint_post.py` is the mechanical audit. Both are required. Neither substitutes for the other.** The linter catches markdown, the banned openers and clichés of `references/linkedin/voice.md` §4a, the hype vocabulary of §4b, the structural patterns of §4c, the unsourced-authority claim shapes of §4d, emoji, hashtag counts, blank-line runs, length bounds, and the formatting mechanics of §5. It cannot tell whether a steel-man is generous, whether a mechanism is actually named, whether a number is true, or whether the post says anything. That is this file's job. Run this audit first so the linter sees the rewritten text, not the first draft.

---

## 1. The seven-law checklist (blocking)

Source of truth: `references/linkedin/voice.md` §2. Every row must be YES. One NO blocks the draft. Do not average, do not trade one law off against another.

For each law: point at literal text in the draft. "Pointing at" means quoting the exact substring that satisfies it. If you cannot quote it, the answer is NO.

### Law 1 — One checkable specific, minimum

| Field | Content |
|---|---|
| Pass question | Can I quote one substring containing a number, price, quote, flag name, license clause, benchmark row, latency figure, or file/section reference that a reader could verify in under 2 minutes? |
| How to verify | Copy the substring. Open the source URL from the claim ledger. Confirm the substring appears there or is derivable from it by stated arithmetic. |
| Fails when | The only specifics are the product name and the date. Adjectives like "significant" are not specifics. "10x" with no baseline is not a specific (voice.md §4d). |
| Fix | Return to the brief's claim ledger. Take the row a reader could not have known without opening the artifact. Put it in the first three lines. |

### Law 2 — A named mechanism

| Field | Content |
|---|---|
| Pass question | Does the draft say *how the thing works* in a way that explains the result, AND name a condition under which the mechanism stops working? |
| How to verify | Quote the mechanism clause. Then quote the stop condition separately. Two distinct quotes required. |
| Fails when | The "mechanism" is a category label ("better caching", "a new architecture", "improved training"). A label is not a mechanism. |
| Fix | Rewrite as: `<result> comes from <specific operation on specific data structure>, so it shows up on <traffic shape> and disappears when <condition>`. |

### Law 3 — A tradeoff with an owner

| Field | Content |
|---|---|
| Pass question | Does one sentence name who this helps and who it costs, in terms of a team's situation rather than a sentiment? |
| How to verify | Quote it. It must contain a condition about the reader ("if you already run X", "if you're a two-person team"), not just "it depends". |
| Fails when | The post presents a costless win, or hedges with "your mileage may vary". |
| Fix | Use the shape from voice.md §2 Law 3: `worth it if you <precondition>; if you <other situation>, <the cost> exceeds <the gain>`. |

### Law 4 — A steel-man before the disagreement

| Field | Content |
|---|---|
| Pass question | Is there a full sentence stating the strongest version of the opposing view, written so its holder would nod, placed *before* the disagreement? |
| How to verify | Quote it. Then apply this test: would the person who shipped the thing accept this sentence as a fair summary of their reasoning? Generic credit ("the team deserves credit", "it's still impressive") is not a steel-man; it is politeness. |
| Fails when | The concession is a subordinate clause ("while it's useful, ..."), or it concedes something nobody disputes. |
| Fix | Write the rebuttal to your own post first (voice.md §7, the reverse test). Take its best sentence. Put it in the draft. Then state your position and why it survives. |

### Law 5 — Labelled uncertainty

| Field | Content |
|---|---|
| Pass question | Is every inference marked as inference, every time-sensitive claim dated absolutely, and is there no sentence implying access the user does not have? |
| How to verify | List every claim in the draft that is not directly in a source. Each must carry "I think", "my read", "probably", "as far as I can tell", or similar. Search for relative time words: "recently", "last week", "just", "now". Each must be replaced by a date like 2026-07-27. |
| Fails when | Roadmap prediction stated as fact; "sources say"; a confident number that the ledger marks as estimated. |
| Fix | Add the label. Add the date. If a claim cannot be labelled honestly because its basis is internal, delete it (Gate 5). |

### Law 6 — A usable close

| Field | Content |
|---|---|
| Pass question | Does the last paragraph give the reader something to do, test, watch for, or discount — specific enough to act on today? |
| How to verify | Quote the close. Ask: could a reader execute this in under 30 minutes, or know exactly what to look for? "Run your own numbers" fails; "their harness takes a --prefix-share flag; set it to your measured overlap" passes. |
| Fails when | The close is a question, an aphorism, or a restatement of the hook. |
| Fix | Name the artifact and the action: which file, which flag, which table, which date to watch, which number to distrust. |

### Law 7 — Zero slop

| Field | Content |
|---|---|
| Pass question | Is the draft free of every construction in voice.md §4a (openers), §4b (words), §4c (structures), §4d (claim shapes)? |
| How to verify | The linter checks the string-matchable subset. You check the pattern subset by hand: §4c triple-negation, "not just X, it's Y", multiple em-dash reveals, staircase formatting, fake dialogue, lists over 5 items. Then run §2 of this file (the AI-tell audit). |
| Fails when | Any single banned item is present. There is no budget. |
| Fix | Delete the construction. Do not soften it. Most banned phrases are load-bearing for nothing and the sentence reads better without them. |

### Checklist block (copy into the brief and fill)

```
LAW CHECK — <slug> — <date>
L1 checkable specific  [ ] quote: "..."
L2 named mechanism     [ ] mechanism: "..."  stop condition: "..."
L3 tradeoff w/ owner   [ ] quote: "..."
L4 steel-man           [ ] quote: "..."  would-they-nod: yes/no
L5 uncertainty labeled [ ] unlabelled inferences found: 0
L6 usable close        [ ] quote: "..."  executable in <30 min: yes/no
L7 zero slop           [ ] manual §4c patterns found: 0
BLOCKING NOs: <count>
```

---

## 2. The scoring rubric

Ten criteria, 0–3 each, total 0–30.

**Rules:**
- **Publish threshold: 24.**
- **No criterion may score 0.** A single 0 blocks regardless of total.
- Score the draft as written, not as intended. If a point only exists in your head, it scores 0.
- Score before you fix anything. The scorecard is a diagnosis, not a to-do list you edit into existence.
- Write the scorecard into `../../data/linkedin/briefs/<slug>.md`. A retro (`references/linkedin/review-cadence.md`) reads these.

### Anchors

**C1 — Hook strength above the fold**
| 0 | No hook: the first 200 characters are setup, context, or a meta-observation about the discourse. |
|---|---|
| 1 | Topic is identified but nothing is claimed or quantified above the fold. |
| 2 | One concrete fact or number lands above the fold, but there is no tension: nothing makes the reader need line 4. |
| 3 | A specific fact plus the thing it contradicts, both fully above the fold, no wind-up. |

**C2 — Specificity and verifiability**
| 0 | No checkable specific anywhere (also a Law 1 block and a hard fail). |
|---|---|
| 1 | One number, no baseline, no pointer to where it lives. |
| 2 | Two or more specifics with baselines; a reader could find them with effort. |
| 3 | Specifics carry their address (table, appendix, section, line, flag, clause) so verification takes under 2 minutes. |

**C3 — Mechanism clarity**
| 0 | No causal explanation. Result asserted only. |
|---|---|
| 1 | A category label stands in for a mechanism ("better caching", "new architecture"). |
| 2 | The mechanism is named correctly and explains the result. |
| 3 | Mechanism named, plus the boundary condition where it stops paying, phrased so the reader can check their own workload against it. |

**C4 — Tradeoff ownership**
| 0 | Costless win, or no tradeoff mentioned. |
|---|---|
| 1 | "It depends" / "your mileage may vary" with no conditions named. |
| 2 | Who benefits and who pays are both named. |
| 3 | Both named with the precondition that decides which reader is which, and the cost is quantified or made concrete. |

**C5 — Steel-man quality**
| 0 | No concession. Or a straw version of the other side. |
|---|---|
| 1 | Generic credit ("still impressive", "the team deserves credit") standing in for an argument. |
| 2 | A real counter-argument stated fairly in a full sentence, before the disagreement. |
| 3 | The counter-argument is the strongest available one, its holder would nod at it, and the post says specifically why it still loses (or concedes that it wins on some axis). |

**C6 — Uncertainty calibration**
| 0 | False certainty, implied insider access, or an undated time-sensitive claim presented as durable. |
|---|---|
| 1 | Hedging applied uniformly, so nothing is claimed and nothing is uncertain (this is its own failure — see AI-tell 12). |
| 2 | Inferences are labelled; time-sensitive claims are dated. |
| 3 | Confidence is graded per claim: what is measured, what is inferred, and what would change the author's mind are distinguishable. |

**C7 — Close usefulness**
| 0 | Engagement bait, a question, or nothing. |
|---|---|
| 1 | A generic instruction ("test it yourself", "watch this space"). |
| 2 | A specific action or specific thing to watch for. |
| 3 | The action names the artifact and the parameter, is executable in under 30 minutes, and includes a reason to distrust the post's own number. |

**C8 — Voice authenticity (does a person appear)**
| 0 | Could have been produced from the press release alone. No evidence anyone read anything. |
|---|---|
| 1 | Human-sounding phrases but no human judgment: nothing is chosen, risked, or owned. |
| 2 | Clear point of view, varied rhythm, at least one sentence only this author would write. |
| 3 | Reads as a colleague reporting from inside the work: a specific thing they did or noticed, a position they can be held to, no performance. |

**C9 — Formatting compliance**
| 0 | Markdown in the body, emoji bullets, hashtag wall, staircase (one sentence per line throughout), or over 3,000 characters. |
|---|---|
| 1 | Within the letter of voice.md §5 but breaching a bound: under 900 or over 1,600 characters, paragraphs over 4 lines, 2+ consecutive blank lines, link in body without asking. |
| 2 | Fully compliant with voice.md §5. |
| 3 | Compliant, and the formatting is doing work: paragraph breaks fall at the argument's joints, the short sentence lands where the emphasis belongs. |

**C10 — Originality of angle**
| 0 | Restates the announcement, or restates the crowd's take on it. |
|---|---|
| 1 | The most obvious available caveat (a batch-size caveat, "benchmarks aren't reality", "but at what cost"). |
| 2 | An angle that required reading the primary source. |
| 3 | An angle that required reading the primary source *and* one more thing (a second paper, the issue tracker, a price sheet, a five-year-old ancestor), and connecting them. |

### Bands

| Total | Action |
|---|---|
| 27–30 | Publish-ready. Go to Gate 3 (linter). |
| 24–26 | Threshold met. Fix any criterion scoring 1 if the fix is one sentence, then Gate 3. |
| 18–23 | One rewrite pass. Target only the criteria at 0–1. Do not touch the rest. |
| 10–17 | **The research is thin, not the prose.** Rewriting words will not move this. Return to `references/linkedin/research-protocol.md`, add sources, re-run Gate 1 and Gate 2. |
| 0–9 | Discard the draft. Re-pick the archetype or the topic. |
| Any 0 | Blocking regardless of total. Fix the 0 or discard. |

### Filled example scorecard — a mediocre draft

Draft under audit (`../../data/linkedin/drafts/2026-07-27-runtime-batch32.txt`, 544 characters, 93 words):

```
The new inference runtime's 2.4x decode speedup is measured at batch size 32.

Most teams don't run at batch 32. Interactive traffic tends to run much lower, which means the real-world gain will be smaller. The speedup comes from better caching, so it depends on how much your requests have in common.

This is still a meaningful improvement, and the team deserves credit for shipping it. But the headline number is doing a lot of work.

Benchmarks are a starting point, not an answer. Run your own numbers before you commit.

#LLMInference #AI
```

| # | Criterion | Score | Why that score |
|---|---|---|---|
| C1 | Hook above fold | 2 | A number lands in line 1, but nothing contradicts it above the fold. No reason to read on. |
| C2 | Specificity | 1 | "2.4x" and "batch size 32" are real, but there is no baseline number, no batch-1 figure, and no address (which table, which appendix). |
| C3 | Mechanism | 1 | "better caching" is a category label. Which cache, of what, reused how, is absent. No stop condition. |
| C4 | Tradeoff | 1 | "it depends on how much your requests have in common" names no owner and no precondition. |
| C5 | Steel-man | 1 | "the team deserves credit for shipping it" is politeness, not the strongest counter-argument. The real counter (batched RAG behind a fixed system prompt is a common shape and does see most of the gain) is missing. |
| C6 | Uncertainty | 1 | Uniform hedging: "tends to", "much lower", "will be smaller", "doing a lot of work". Nothing is claimed, nothing is dated. |
| C7 | Close | 1 | "Run your own numbers" — generic. No artifact, no parameter. |
| C8 | Voice authenticity | 1 | No evidence anyone opened the source. Reconstructible from the headline alone. |
| C9 | Formatting | 2 | No markdown, no emoji, 2 hashtags, real paragraphs. Breaches the 900-character floor, which is a symptom not a cause. |
| C10 | Originality | 1 | The batch-size caveat is the first objection any reader would raise unaided. |
| | **Total** | **12/30** | |

**Diagnosis.** No 0s and no banned phrases: this draft would pass the linter. It still fails, and the pattern says why. Every criterion that requires a fact from the primary source scores 1; the only 2s are the ones you can earn without reading anything. Total 12 sits in the 10–17 band, so the instruction is explicit: **do not rewrite the prose.** Go back to `references/linkedin/research-protocol.md`, open the appendix, find the batch-1 row, find the prefix-length figure, check whether the two comparable projects publish the same row. Then draft again.

After re-research, the same story scored 26/30 at 1,070 characters: hook carries both the 2.4x and the 1.1x with its address (appendix A, row 4), mechanism is prefix-cache KV reuse with a named stop condition (unique prefixes), steel-man is the batched-RAG case stated as a real shape, close names the `--prefix-share` flag. It is the same topic. The difference is entirely in what was read. That full text is used as the packet example in §7.

---

## 3. The AI-tell audit

A regex cannot see any of these. Run all 18 by hand against the draft. Any YES is a rewrite, not a note.

| # | Tell | Detection question (do this literally) | Fix |
|---|---|---|---|
| 1 | Metronome sentences | Count words per sentence. Are 3+ consecutive sentences within 2 words of each other? Is the whole draft's range narrower than 6–30 words? | Cut one sentence to under 8 words. Merge two others. Emphasis on LinkedIn comes only from rhythm (voice.md §3). |
| 2 | Symmetrical paragraphs | Count characters per paragraph. Are they all within 20% of each other? | Make the second-look block the longest by a clear margin and the close the shortest. The shape should match the skeleton in voice.md §5. |
| 3 | The tricolon habit | Count three-item lists, including in-sentence ("faster, cheaper, simpler"). More than one in the post? | Keep the best one. Convert the others to two items or one, or to a sentence with a because-clause. |
| 4 | Pronoun paragraph openers | Read the first word of every paragraph. Do 2+ start with "This", "That", "It", "These", "There"? | Open each paragraph on a concrete noun: the artifact, the number, the actor. |
| 5 | Obvious-first preamble | Delete the first sentence. Then the second. Does the post get better each time (voice.md §7, delete-the-first-line test)? | Delete every sentence a reader on this beat already knows. Start at the finding. |
| 6 | Both-sides mush | Underline the sentence stating the author's position. Is there one? Could the post be quoted by both sides of the argument as support? | Add one sentence beginning "I'd still" or "My read is" that a reader could disagree with. A post with no position has no thesis. |
| 7 | Abstract nouns doing the work | Search for: solution, solutions, approach, approaches, capability, capabilities, offering, framework (when not the actual product), space, landscape, ecosystem. Any hit outside a proper name? | Replace with the concrete noun: the retry loop, the tokenizer, the eval harness, the price per million tokens. |
| 8 | Over-signposting | Search for: "First,", "Second,", "Let's look at", "Now,", "To be clear,", "The key point is", "What this means is". Any hit? | Delete. In a 1,200-character post the reader can see the structure. Signposting is padding.
| 9 | Unearned first person | List every "I". For each, ask: did the author actually do this thing? Is the sentence load-bearing without it? | Keep "I ran it", "I was wrong", "my read is". Delete "I'm excited to share", "I've been thinking about", "I wanted to flag". |
| 10 | Circular conclusion | Read the first paragraph, then the last. Does the last add a fact or an action, or does it restate? | Replace the close with a Law 6 close: artifact plus parameter plus action. |
| 11 | Adjectives instead of measurements | Circle every evaluative adjective (large, significant, impressive, notable, meaningful, substantial, modest). Does each have a number within one sentence? | Delete the adjective, keep the number. If there is no number, get one or drop the claim. |
| 12 | Universal hedging | Count hedges (may, might, could, tends to, generally, often, somewhat, relatively, arguably). More than 3 per 1,000 characters, or is every claim hedged? | Hedge the inferences (Law 5). State the measured facts flatly. Uniform hedging reads as evasion, not calibration. |
| 13 | Structure-announcing transitions | Search for: Furthermore, Moreover, Additionally, In conclusion, Ultimately, That said (as paragraph opener), Overall. Any hit? | Delete the word and start the sentence at its subject. If the logical link disappears, the paragraph order was wrong. |
| 14 | The aphorism close | Does any sentence have the shape "X is not Y, it's Z" / "X is a starting point, not an answer" / "the real Y is Z"? (Also voice.md §4c.) | Delete. Aphorisms are the sound of having nothing left to report. |
| 15 | Vague attribution | Search for: "the team", "researchers", "practitioners", "many teams", "the industry", "people". Is any claim attributed to one of these instead of a named artifact? | Name the artifact: the model card, the DPA, issue #412, the pricing page, the appendix. |
| 16 | Repeated em-dash reveal | Count em-dashes used as a drumroll before a payoff. More than one in the post? | One maximum (voice.md §4c). Convert the rest to periods or colons. |
| 17 | Parallel-perfect list items | If there is a list, do all items share the same grammatical shape and near-identical length? | Vary item length. A list where every item is 7 words was generated, not observed. |
| 18 | Zero named entities | Count proper nouns, version numbers, file names, flags, section references. Fewer than 3 in the whole post? | The post is about a category, not a thing. Go back to the artifact and name it. |

### Worked fixes

**Tell 3 + Tell 11 (tricolon, adjectives for measurements)**

- Bad: "The result is a faster, cheaper, more scalable runtime with impressive gains across the board."
- Good: "Decode throughput goes from 41 to 98 tokens per second on the same A100, at the same batch size. Cost per million output tokens is unchanged."

**Tell 6 (both-sides mush)**

- Bad: "There are good arguments on both sides, and the right answer probably depends on your use case."
- Good: "The case for shipping it as-is is real: the failure mode is recoverable and the fix is one config line. I'd still change the default, because most users never touch a default."

**Tell 13 + Tell 8 (transitions, signposting)**

- Bad: "First, let's look at the benchmark. Furthermore, it's worth noting that the harness matters. In conclusion, context is key."
- Good: "The benchmark runs at batch 32. Their harness sets the prefix share to 1.0, which is the best case for this design and nothing like interactive traffic."

---

## 4. Hard fails — delete and restart, do not edit

If any of these is true, the draft is not fixable by rewriting sentences. Discard the text. The listed remedy is the only path.

| Hard fail | How to detect | Remedy |
|---|---|---|
| **No checkable specific anywhere** | Law 1 returned NO, or C2 scored 0. | Return to research. There is no post yet, only an opinion. |
| **A number with no ledger row** | Every number in the draft must appear as a row in the claim ledger in `../../data/linkedin/briefs/<slug>.md` with a source URL and retrieval date. Diff them. | Delete the number, or find its source and add the row. A number you cannot re-open is a fabrication risk. Never "recall" a figure. |
| **Any Gate 5 confidentiality issue** | The insight, number, or example came from the user's employer, a customer, a colleague, an internal wiki, ticket, code review, design doc, or any internal network. | Discard. Then either find a public source that supports the same point, or drop the point. No override exists (references/linkedin/desk.md Gate 5). |
| **A claim sourced only to Tier 4** | The load-bearing claim's only support is a social post, an aggregator comment, a newsletter summary, or an unattributed screenshot. | Discard the claim. Find Tier 0/1 (`references/linkedin/research-protocol.md`). If the story only exists at Tier 4, it is not a story yet. |
| **An individual named negatively** | Any named person appears as the target of criticism (voice.md §4d). | Discard and re-aim at the artifact: the paper, the license, the default config, the company's public choice. |
| **Engagement bait** | "Thoughts?", "Agree?", "comment X for the guide", "repost if", "tag someone", "P.S. follow me", or a closing question whose function is comments. | Discard the close and write a Law 6 close. If bait was the whole post, discard the post. |
| **The post is actually two posts** | Try to state the thesis in one sentence with no "and" joining two independent claims. If you cannot, it is two posts. | Split. Ship the stronger one now, queue the other in `../../data/linkedin/ideas.jsonl`. A post that says two things says nothing (voice.md §3). |
| **A citation nobody opened** | Any URL in the ledger that was not actually retrieved this session, or a section/appendix reference that was not read. | Open it, or delete every claim resting on it. Guessing that appendix C contains the prompt distribution is fabrication. |

---

## 5. The rewrite loop

Bounded, and it terminates. Do not iterate silently.

```
ATTEMPT 1
  1. Run §1 (laws), §2 (score), §3 (tells), §4 (hard fails).
  2. Hard fail present?  -> apply its remedy. Do not continue the loop on this text.
  3. Write ONE consolidated failure list: every blocking NO, every criterion
     scoring 0-1, every YES tell. Number them.
  4. Rewrite the draft ONCE, addressing all numbered items in a single pass.
     Do not fix one item, re-read, fix the next. Batch the edits.
  5. Re-run §1-§4 on the rewrite.

ATTEMPT 2 (only if still failing)
  6. Same procedure, one consolidated pass.
  7. If it still fails after this rewrite, the problem is not the prose:
       - score 18-23  -> the archetype is wrong. Re-pick from references/linkedin/desk.md 1-8 and
                         restructure per references/linkedin/post-anatomy.md. This counts
                         as attempt 3.
       - score 10-17  -> return to references/linkedin/research-protocol.md. Add sources.
                         Re-run Gate 1 and Gate 2. The loop restarts at 0 attempts
                         once new research exists.
       - score 0-9    -> discard the topic.

ATTEMPT 3 (cap)
  8. After the third rewrite, STOP. Do not ship a draft under 24.
     Escalate to the user with the diagnosis block below.
```

**Cap: 3 rewrites.** A fourth is the model persuading itself, not improving the text.

### Escalation block (use verbatim at the cap)

```
Stopping at the rewrite cap on <slug>. I do not think this is publishable yet.

Score: <N>/30 after 3 rewrites. Blocking laws: <list or none>.
Persistent low criteria: <C#: score, why it will not move>
Root cause: <research gap | wrong archetype | topic has no finding | authority gap per voice-profile>

Three options:
1. <specific additional source or experiment that would raise it, and to what>
2. Re-aim as archetype #<n> <name>, which needs <what>
3. Drop it and take the next idea from ../../data/linkedin/ideas.jsonl: <top candidate>

Which do you want?
```

Escalating with a diagnosis is a success. Shipping a 19 is not.

---

## 6. Reading level and length sanity

Target: **a technical reader who already follows this beat skims it in 45 seconds and comes away with one checkable thing.** That is roughly 180 words / 1,100 characters.

| Guide | Value | Enforcement |
|---|---|---|
| Average sentence length | under 22 words | linter WARN |
| Longest sentence | 40 words maximum | linter WARN |
| Longest paragraph | 4 lines | linter WARN (voice.md §5) |
| Total length | 900–1,600 characters, hard cap 3,000 | linter ERROR outside the cap, WARN outside the range |
| Words | 140–260 | guide only |
| Shortest sentence | at least one under 8 words | guide only (rhythm, voice.md §3) |
| Syllable-heavy words | no sentence where 3+ words are 4+ syllables | guide only |

These are guides, not laws. The linter warns; a WARN needs one line of justification in the brief or a fix (references/linkedin/desk.md Gate 3). A 34-word sentence that is doing real arithmetic is fine. Four of them in a row is not.

Optional pre-check before running the linter (no install required):

```bash
python -c "import re,sys;t=open(sys.argv[1],encoding='utf-8').read().rstrip();s=[x for x in re.split(r'(?<=[.!?])\s+',t) if x.strip()];w=[len(x.split()) for x in s];print('chars',len(t),'words',len(t.split()),'sents',len(w),'avg',round(sum(w)/len(w),1),'max',max(w),'min',min(w));print('fold200:',repr(t[:200]))" ../../data/linkedin/drafts/<slug>.txt
```

`tools/linkedin/lint_post.py` is authoritative. This is only for a fast read while rewriting.

---

## 7. The pre-human presentation packet (Gate 4/5)

The last step in this file. Print exactly these 11 fields, in this order, once. Then **STOP and wait for the user.** Do not open a browser, do not draft a second version, do not ask a follow-up question in the same turn.

| # | Field | Rule |
|---|---|---|
| 1 | Final text, verbatim | In a plain fenced block, exactly as it will be pasted. No commentary inside the block. If the block does not match `../../data/linkedin/drafts/<slug>.txt` byte for byte, you presented the wrong thing. |
| 2 | Fold preview | First ~200 characters, quoted, with `[FOLD]` marked at the cut. Say whether the hook lands fully above it. |
| 3 | Character count | Integer, plus whether it is inside 900–1,600. |
| 4 | Word count | Integer, plus estimated skim time at 4 words/second. |
| 5 | Hashtags | List them, or "none". 0–3 (voice.md §5). |
| 6 | First comment text | The exact text, including the source URL. Or "none planned" with a reason. |
| 7 | Archetype | Number and exact name from references/linkedin/desk.md, plus the last 3 archetypes from `../../data/linkedin/posts.jsonl` and a rotation-rule check. |
| 8 | Top 3 claims with source URLs | Claim, URL, retrieval date, tier. From the ledger. |
| 9 | Linter WARN items and justification | Each WARN, one line of justification each, or "none". ERRORs must be zero by now. |
| 10 | What would make the user wrong | One sentence naming the specific evidence that would falsify the post's thesis. From the Gate 2 record. |
| 11 | Gate 5 attestation and the ask | One line confirming no non-public employer/customer/colleague information. Then: "Approve, edit, or kill?" |

### Filled example packet

```
POST PACKET — 2026-07-27-runtime-batch32 — 2026-07-27

1. FINAL TEXT (verbatim, ../../data/linkedin/drafts/2026-07-27-runtime-batch32.txt)
-----------------------------------------------------------
The 2.4x decode speedup in the new runtime's announcement is measured at batch
size 32 with a shared 2,100-token system prompt. At batch 1 with unique
prefixes, their own table (appendix A, row 4) shows 1.1x.

The gain is prefix-cache reuse, not a faster kernel. When requests in a batch
share a long prefix, the runtime skips recomputing those KV entries, so the win
scales with how much of the batch is identical. Interactive traffic, where every
user carries their own context, is where it mostly goes away.

Credit where it's due: they published the batch-1 row instead of burying it. The
two comparable projects don't publish one at all.

The case for the headline number is fair — batched RAG behind a fixed system
prompt is a real and common shape, and teams running that will see most of the
2.4x. I'd still size capacity from the batch-1 row, because that's the number
P99 lives on.

If you're evaluating it: the harness takes a --prefix-share flag. Set it to your
measured prefix overlap before trusting any published figure, including this one.

#LLMInference
-----------------------------------------------------------

2. FOLD PREVIEW (first 200 chars)
"The 2.4x decode speedup in the new runtime's announcement is measured at batch
size 32 with a shared 2,100-token system prompt. At batch 1 with unique
prefixes, their own table (appendix A, row 4) sho[FOLD]"
Hook lands above the fold: yes. Both numbers (2.4x, batch 32) and the
contradiction setup are visible; the payoff "1.1x" sits 4 characters past the
cut, which is the intended reason to expand.

3. CHARACTERS: 1,070 — inside the 900–1,600 range.

4. WORDS: 183 — about 46 seconds to skim.

5. HASHTAGS: #LLMInference (1 of 3 allowed).

6. FIRST COMMENT:
"Runtime release notes and the full benchmark table (appendix A is the one with
the batch-1 row): <URL>"

7. ARCHETYPE: #1 The Missing Number.
   Last 3 in ../../data/linkedin/posts.jsonl: #2 Fine Print, #6 Deployment Reality, #1 Missing
   Number. Rotation rule check: not 3x in a row (pass). Next post owes a #7 or
   #8 — 3 of the last 4 have been fault-finding.

8. TOP 3 CLAIMS
   a) 2.4x decode speedup at batch 32, 2,100-token shared prefix
      <URL> retrieved 2026-07-27 — Tier 0 (vendor release notes)
   b) 1.1x at batch 1, unique prefixes — appendix A, row 4
      <URL> retrieved 2026-07-27 — Tier 0 (same benchmark table)
   c) The two comparable projects publish no batch-1 row
      <URL>, <URL> retrieved 2026-07-27 — Tier 0 (their published tables)

9. LINTER
   ERRORs: 0.
   WARN: one em-dash used as a reveal (line 12). Justified: voice.md §4c allows
   one per post; this is the only one, and it carries the steel-man turn.
   WARN: sentence of 32 words (line 12). Justified: it states the full
   counter-argument in one breath, which Law 4 wants.

10. WHAT WOULD MAKE ME WRONG
    If most production deployments of this runtime sit behind a fixed system
    prompt at batch 16+, the headline number is the relevant one and my
    "size from batch 1" advice costs the reader money. I have no deployment
    survey; that is the weak point.

11. GATE 5: No non-public employer, customer, or colleague information. Every
    claim above is from a public URL retrieved 2026-07-27.

    Approve, edit, or kill?
```

### After the user responds

| Response | Action |
|---|---|
| "Approve" / "post it" | Go to `references/linkedin/browser-ops.md`. Approval covers **that exact text, once** (references/linkedin/desk.md Gate 4). |
| An edit | Apply it. Re-run §1–§4 of this file and the linter. Present the packet again. Edits do not inherit approval. |
| "Kill" | Log the reason to `../../data/linkedin/ideas.jsonl` and stop. Do not argue for the draft. |
| Silence or ambiguity | Treat as not approved. Ask once, then stop. |
