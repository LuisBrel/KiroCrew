# Mode A — Discovery

Turn zero input into 5–7 scored, sourced post pitches on the AI/ML/agents/inference/robotics/chips beat, then stop and let the user choose.

---

## When to use

Trigger phrases: "what should I post", "anything interesting today", "find me
something", "what's trending on GitHub / Hugging Face / arXiv", "what's the news
on my beat", "give me options for this week".

Also used as the front half of "find something and post it" — in that case you
run Mode A, **stop at the STOP line**, and only enter Mode B after the user picks
a pitch.

## Preconditions — do these four things before any fetch

| # | Action | Command / path |
|---|---|---|
| 1 | Ensure state exists | `python tools/linkedin/state.py init` |
| 2 | Read the user's calibration | `../../data/linkedin/voice-profile.md` — authority, employer constraints, avoided topics. If missing, ask the five questions in `references/linkedin/templates/voice-profile.md` first. Do not sweep without it. |
| 3 | Read the last 10 published posts | `python tools/linkedin/state.py list posts --limit 10` — subjects, companies, archetypes |
| 4 | Read saturation + backlog | `../../data/linkedin/saturation.md`, then `../../data/linkedin/ideas.jsonl` (see §7) |

```bash
python tools/linkedin/state.py init
python tools/linkedin/state.py list posts --limit 10
cat ../../data/linkedin/saturation.md
```

**Hard rules for this mode**

- **Your training data is not a source.** Anything you did not fetch in this
  session does not appear in the output. No remembered version numbers, no
  remembered prices, no remembered leaderboard positions.
- **If a surface fails to load, say so by name** ("GitHub Trending returned 403;
  not swept"). Never backfill a gap from memory.
- **Every pitch carries at least one Tier 0/1 URL plus a retrieval date.** A
  pitch with no fetched artifact is not a pitch, it is a hunch — log it to
  `../../data/linkedin/ideas.jsonl` with `--tag lead` (it stays `status: "pitched"`) and leave it out of the presentation.
- **STOP after presenting.** Do not draft, do not open the browser tool, do not
  fill a brief. The user picks. (references/linkedin/desk.md forbids chaining Discover → Publish.)

### Source tier reminder (authority: `references/linkedin/research-protocol.md`)

| Tier | What it is | Use in Mode A |
|---|---|---|
| 0 | The artifact itself: paper PDF, repo code, model card, license file, commit, release notes, pricing page, filing | Required. A pitch names at least one. |
| 1 | Official secondary from the same party: docs, changelog, status history, blog post, earnings deck, regulator guidance | Counts toward the pitch's sources. |
| 2 | Independent measurement someone published with a reproducible method | Supporting only. |
| 3 | Quality analysis/reporting by a third party | Context only. Never the checkable specific. |
| 4 | Community chatter: HN, Reddit, Lobsters, social threads, maintainer hot takes | **LEADS ONLY.** A Tier 4 item may point you at a Tier 0/1 artifact. The pitch must then cite the artifact, not the thread. If the artifact can't be found, drop the candidate. |

---

## 1. The source map

URLs, status and fetch method for every surface live in
`skills/briefing/config/source-registry.yaml` (owner: briefing). Keep the
"Look for" guidance here; add or change a URL there first.

Sweep by surface, not by topic. Each row: what it is, what to look for, how to
reach it, cadence. `D` = daily sweep, `W` = weekly deep sweep, `E` =
event-driven (only when a launch/paper/filing prompts it).

### 1a. GitHub — what shipped

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Trending, language-filtered | New repo in the top 25 you have never heard of; a 6-month-old repo suddenly trending (means a release landed) | `https://github.com/trending/python?since=daily` · `.../rust?since=weekly` · `.../typescript?since=daily` · `.../cuda?since=weekly` · `https://github.com/trending?since=weekly` | D |
| Topic pages | Cluster of new repos solving the same thing = a real pain point | `https://github.com/topics/llm` · `/topics/llm-inference` · `/topics/llm-serving` · `/topics/agents` · `/topics/mcp` · `/topics/rag` · `/topics/quantization` · `/topics/robotics` · `/topics/embodied-ai` · `/topics/mlops` · `/topics/cuda-kernels` | W |
| Fast-star search | Repos that gained real traction inside 30 days — separates a launch from a fad | `https://github.com/search?q=stars%3A%3E300+created%3A%3E2026-06-27+topic%3Allm&s=stars&o=desc&type=repositories` (replace date with today − 30d) | D |
| Release pages of the load-bearing repos | Breaking changes, default-value flips, deprecations, perf claims in the notes | `https://github.com/<org>/<repo>/releases` for: `vllm-project/vllm`, `sgl-project/sglang`, `ggml-org/llama.cpp`, `huggingface/transformers`, `huggingface/lerobot`, `pytorch/pytorch`, `triton-lang/triton`, `NVIDIA/TensorRT-LLM`, `microsoft/DeepSpeed`, `ray-project/ray`, `ollama/ollama`, `unslothai/unsloth`, `EleutherAI/lm-evaluation-harness`, `modelcontextprotocol/servers`, `langchain-ai/langchain` | D |
| Tag-to-tag diff | The change that was not in the notes | `https://github.com/<org>/<repo>/compare/v0.10.0...v0.11.0` | E |
| Hot issues | The reproducible failure the announcement omitted | `https://github.com/<org>/<repo>/issues?q=is%3Aissue+is%3Aopen+sort%3Areactions-%2B1-desc` | W |
| Merged perf/correctness PRs | A maintainer explaining *why* a mechanism works — best raw material for Law 2 | `https://github.com/<org>/<repo>/pulls?q=is%3Apr+is%3Amerged+sort%3Aupdated-desc+label%3Aperformance` | W |
| Benchmark-file history | Someone quietly changed the harness, the batch size, or the prompt set | `https://github.com/<org>/<repo>/commits/main/benchmarks` · `.../blame/main/<bench file>` | E |

### 1b. Hugging Face — what is being used

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Trending models | Which release actually got adopted vs. announced | `https://huggingface.co/models?sort=trending` | D |
| Newest models | Quiet drops, unlisted checkpoints, sizes that were not in the blog post | `https://huggingface.co/models?sort=createdAt` · add `&pipeline_tag=text-generation` or `&pipeline_tag=robotics` | D |
| Model card + files | Context length, license, "out of scope" section, eval table, `config.json`, `generation_config.json`, tokenizer size | `https://huggingface.co/<org>/<model>` then `/blob/main/README.md`, `/blob/main/config.json` | E |
| Model card history | A card edited after launch — the number that changed is the story (archetype 2 or 8) | `https://huggingface.co/<org>/<model>/commits/main` · `/blame/main/README.md` | E |
| Model discussions | Reproduction failures, license questions, missing weights | `https://huggingface.co/<org>/<model>/discussions` | E |
| Datasets | Dataset size vs. claimed training scale; licensing of the data | `https://huggingface.co/datasets?sort=trending` · `?sort=createdAt` | W |
| Spaces | Working demos you can actually poke; also which demo is rate-limited to hide cost | `https://huggingface.co/spaces?sort=trending` | W |
| Daily papers | The community's paper shortlist, with author comments | `https://huggingface.co/papers` · `https://huggingface.co/papers/date/2026-07-27` | D |
| API (when HTML is heavy) | Machine-readable listings | `https://huggingface.co/api/models?sort=downloads&direction=-1&limit=25&filter=text-generation` | D |

### 1c. arXiv and venues — what is claimed

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Recent listings | Titles claiming a number; new benchmark releases; negative results | `https://arxiv.org/list/cs.LG/recent` · `cs.CL` · `cs.AI` · `cs.CV` · `cs.RO` · `cs.DC` · `cs.AR` | D (2 of them) / W (all) |
| Monthly listing | Backfill after a gap | `https://arxiv.org/list/cs.LG/2607` (YYMM) | W |
| **Limitations-first read** | Open the paper and read, in this order: (1) Limitations / Broader Impact, (2) the main results table's *missing* baselines and its footnotes, (3) the appendix with hyperparameters and compute, (4) only then the abstract. The abstract is marketing; the limitations section is the post. | `https://arxiv.org/abs/<id>` then `https://ar5iv.labs.arxiv.org/html/<id>` for section jumping | E |
| Version diff | v1 → v2 usually means a reviewer forced a number down | `https://arxiv.org/abs/<id>v1` vs `<id>v2` | E |
| OpenReview | Reviews and rebuttals state the weakness the camera-ready hides | `https://openreview.net/group?id=ICLR.cc/2026/Conference` · `https://openreview.net/forum?id=<id>` · `https://openreview.net/search?query=<term>` | W |
| Venue decisions | Accepted/rejected lists, best-paper picks, workshop CFPs signalling where the field thinks it is stuck | NeurIPS 2026 / ICML 2026 / ICLR 2026 / CoRL 2026 proceedings and OpenReview groups | E |

### 1d. Vendor primary sources — what changed under you

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Model docs + changelogs | New limits, changed defaults, silently added params | `platform.openai.com/docs/changelog` · `docs.claude.com/en/release-notes` · `ai.google.dev/gemini-api/docs/changelog` · `docs.mistral.ai` · `docs.cohere.com/changelog` | D |
| Deprecation pages | The clearest, most under-covered artifact on the beat. Dates + migration targets. | `platform.openai.com/docs/deprecations` · `<vendor>/docs/deprecations` · `<cloud>/deprecations` | D |
| Pricing pages | Per-token in/out asymmetry, cache-read price, batch discount, minimum billable units | `openai.com/api/pricing` · `claude.com/pricing` (API tab) · `ai.google.dev/pricing` · `aws.amazon.com/bedrock/pricing/` · `together.ai/pricing` · `fireworks.ai/pricing` · `groq.com/pricing` | W |
| Compute pricing / instances | $/GPU-hour, region availability, commitment terms, what is *not* offered on demand | `aws.amazon.com/ec2/instance-types/` · `aws.amazon.com/ec2/pricing/on-demand/` · `cloud.google.com/compute/gpus-pricing` · `cloud.google.com/tpu/pricing` · `azure.microsoft.com/pricing/details/virtual-machines/` · `lambda.ai/pricing` · `coreweave.com/pricing` | W |
| Status history | Repeated incidents on one endpoint = the deployment-reality story (archetype 6) | `status.openai.com/history` · `status.anthropic.com` · `status.cloud.google.com` · `health.aws.amazon.com/health/status` | W |
| Model / system cards | Eval methodology, refusal rates, safety mitigations, what was not tested | vendor's card PDF or docs page for the release | E |

### 1e. Standards, regulation, licenses, courts

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| EU AI Act text + guidance | Obligation dates, GPAI thresholds, template changes | `https://eur-lex.europa.eu/eli/reg/2024/1689/oj` · `https://digital-strategy.ec.europa.eu/en/policies/ai-act` (AI Office guidance, GPAI code of practice) | W |
| Other frameworks | NIST AI RMF profiles, ISO/IEC 42001 changes, national guidance | `nist.gov/itl/ai-risk-management-framework` | W |
| US regulatory | Notices, RFCs, comment periods | `https://www.federalregister.gov/documents/search?conditions%5Bterm%5D=artificial+intelligence` | W |
| Court filings | Complaints and rulings on training data, licensing, output liability. Read the docket, not the coverage. | `https://www.courtlistener.com/?q=<term>` (RECAP dockets) | W |
| Model license diffs | Weights license changed between versions; acceptable-use clause added; "research only"; user-count thresholds; naming/attribution requirements | `https://huggingface.co/<org>/<model>/blame/main/LICENSE` · `https://github.com/<org>/<repo>/commits/main/LICENSE` · vendor AUP page | E |
| OSS license status | Whether "open source" is accurate (OSI-approved) or is a source-available license | `opensource.org/licenses` · SPDX identifier in the repo | E |

### 1f. Benchmarks and leaderboards

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Leaderboards | What moved, by how much, and **what was withdrawn**. Rank changes under 1 point are noise (§8). | `lmarena.ai/leaderboard` · `livebench.ai` · `swebench.com` · `artificialanalysis.ai` · `epoch.ai/data` · `huggingface.co/spaces/<open-llm-leaderboard>` · MTEB / ARC Prize / OSWorld / GAIA / Terminal-Bench pages | W |
| Quiet withdrawals | A row that existed last month and does not now | `https://web.archive.org/web/2026*/<leaderboard-url>` — compare snapshots | W |
| Harness code | What the score actually measures: prompt template, few-shot count, scoring regex, retries, timeouts, contamination filter | `github.com/EleutherAI/lm-evaluation-harness` · `github.com/openai/simple-evals` · `github.com/SWE-bench/SWE-bench` · the leaderboard's own `eval/` dir | E |
| Submission rules | Self-reported vs. verified runs; who paid for the compute | leaderboard's "about"/"submit" page | E |

### 1g. Robotics and embodied

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Demo video framing | Teleoperation vs. autonomy. Signals: playback labelled 1x/2x, cuts inside a single task, an operator in frame or wearing a tracker, no wide shot, no failure takes, "autonomous" undefined in the caption, success denominator absent. Report exactly which signal you observed. | vendor blog/YouTube page + the caption/footnote text | E |
| Policy/robot code | Action space, control frequency, observation modality, reset assumptions | `github.com/huggingface/lerobot` · `Genesis-Embodied-AI/Genesis` · `google-deepmind/mujoco_menagerie` · Isaac Lab docs | W |
| Sim2real papers | Real-world trial count, success rate with denominator, domain randomization list, human resets per episode | `https://arxiv.org/list/cs.RO/recent` · CoRL/RSS/ICRA proceedings | D (cs.RO) |
| Embodied datasets | Episode counts, task diversity, who collected it | Open-X-Embodiment, DROID, RT-X dataset cards on HF | W |

### 1h. Hardware and chips

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Accelerator datasheets | **Memory bandwidth vs. FLOPs.** Decode is bandwidth-bound; a FLOPs-only claim tells you nothing about tokens/sec. Compute the ratio and the roofline crossover. Also: HBM capacity, sparsity asterisks on FLOPs, numeric format of the quoted number (FP4 vs FP8 vs BF16). | `nvidia.com/en-us/data-center/<product>/` datasheet PDF · `amd.com/en/products/accelerators/instinct` · `cloud.google.com/tpu/docs/system-architecture` · `awsdocs-neuron.readthedocs-hosted.com` | E |
| Interconnect | NVLink/NVSwitch, InfiniBand vs. Ultra Ethernet, UALink, per-GPU bisection bandwidth, scale-up vs. scale-out limits | vendor architecture whitepapers, ROCm/Neuron docs | E |
| Availability | Which regions actually offer the part, on-demand vs. commitment-only, spot price spread | cloud instance/region tables from §1d | W |
| Supply chain | HBM capacity, packaging, lead times — from the responsible party's own filings, not a rumor | TSMC / SK hynix / Micron / NVIDIA IR pages and earnings decks | W |

### 1i. Hiring pages as a leading indicator

| Surface | Look for | URL pattern | Cadence |
|---|---|---|---|
| Job requisitions | A team that did not exist last quarter; a req naming a specific runtime, chip, or protocol; a location opening | `boards.greenhouse.io/<company>` · `jobs.lever.co/<company>` · `<vendor>.com/careers` search | W |

**Constraint:** hiring is Tier 3 and it is *evidence of intent, never a roadmap
fact*. voice.md §4d bans predicting a company's roadmap as fact. Allowed shape:
"They have 14 open reqs naming <runtime> as of 2026-07-27. That is spend, not a
commitment." Not allowed: "They are launching X."

### 1j. Community threads — Tier 4, LEADS ONLY

| Surface | URL pattern | Cadence |
|---|---|---|
| Hacker News | `https://hn.algolia.com/?dateRange=pastWeek&query=inference&sort=byDate` · `https://news.ycombinator.com/newest` | D |
| r/LocalLLaMA | `https://www.reddit.com/r/LocalLLaMA/top/?t=week` | D |
| r/MachineLearning, r/robotics | `https://www.reddit.com/r/MachineLearning/top/?t=week` | W |
| Lobsters | `https://lobste.rs/t/ai` | W |
| Maintainer blogs | follow the repos in §1a to their authors' own sites | W |

**The Tier 4 rule, restated:** a thread is a pointer. Extract the artifact it
points at, fetch the artifact, cite the artifact. If a claim in a thread has no
retrievable artifact behind it, the candidate is rejected with
`reason: "tier4-only, no artifact"`.

---

## 2. Sweep recipe A — the 15-minute daily sweep

Budget is real. Stop fetching at minute 10 even if a surface is unswept; note
which one.

| Time | Step | Action |
|---|---|---|
| 0:00–0:01 | 1 | Preconditions block above. Note the last 5 archetypes and the top 3 saturated subjects. |
| 0:01–0:02 | 2 | Backlog re-check: `python tools/linkedin/state.py list ideas --status pitched` (fallback: read `../../data/linkedin/ideas.jsonl`). Carry forward anything scoring ≥36 that is not expired. Expire anything older than 21 days (§7). |
| 0:02–0:07 | 3 | Fetch these 8 surfaces, in this order. One fetch each, no rabbit holes yet: <br>1. `https://github.com/trending/python?since=daily` <br>2. `https://huggingface.co/models?sort=createdAt` <br>3. `https://huggingface.co/papers/date/2026-07-27` <br>4. `https://arxiv.org/list/cs.LG/recent` <br>5. `https://arxiv.org/list/cs.RO/recent` <br>6. `platform.openai.com/docs/deprecations` + one other vendor changelog from §1d <br>7. release page of one repo from §1a that the user's beat touches most <br>8. `https://www.reddit.com/r/LocalLLaMA/top/?t=week` (leads only) |
| 0:07–0:09 | 4 | Write a raw candidate list: max 12 lines, one line each — `subject / what I saw / which surface`. No scoring yet. Discard anything on the §8 reject list immediately. |
| 0:09–0:13 | 5 | **Verify-one-level-down** on the top 6 only: open the actual artifact (paper's Limitations, the release diff, the pricing row, the model card section) and copy out one exact specific with its location. A candidate that survives this has a Specific-availability ≥3; one that does not is capped at 2. |
| 0:13–0:14 | 6 | Score all candidates (§4). Run `python tools/linkedin/state.py rotation-check` and `saturation-check` (§5). Drop violations. |
| 0:14–0:15 | 7 | Append **all** candidates — kept and rejected, with reasons — to `../../data/linkedin/ideas.jsonl` (§7). Present the survivors in the §6 format. STOP. |

**If fewer than 5 candidates clear 36/60:** do not lower the threshold and do not
pad with weak items. In order: (1) pull qualifying backlog items from
`../../data/linkedin/ideas.jsonl`, (2) run one extra targeted surface from §1d/§1f, (3) present
what you have (minimum 3) and state plainly: "Only N cleared the bar today.
Options: post nothing, or pick one of these N." A no-post day is a valid Mode A
outcome.

---

## 3. Sweep recipe B — the 45-minute weekly deep sweep

Run once a week. Produces 5–7 pitches plus a refreshed `../../data/linkedin/saturation.md`.
This is where archetypes 2, 5, 6, 7 come from — they need reading, not skimming.

| Time | Step | Action |
|---|---|---|
| 0:00–0:03 | 1 | Preconditions + backlog re-check + expiry pass. Compute the archetype debt: how many of the last 3 posts were #7 or #8? If zero, this sweep **must** produce at least two #7/#8 candidates. |
| 0:03–0:10 | 2 | GitHub pass: `trending?since=weekly` (all languages) + 3 topic pages from §1b + fast-star search + release pages for 5 repos + one repo's hot-issues list. |
| 0:10–0:17 | 3 | Hugging Face pass: trending models, newest models, trending datasets, `huggingface.co/papers` for the week. For the two biggest releases of the week, open `/commits/main` on the model card and look for post-launch edits. |
| 0:17–0:25 | 4 | Paper pass: `cs.LG`, `cs.CL`, `cs.RO`, `cs.DC` recent listings. Shortlist 6 titles that claim a number. Open 3. Read Limitations first (§1c). Note the missing baseline in Table 1. Check OpenReview for any that are under review. |
| 0:25–0:32 | 5 | Vendor + money pass: two changelogs, two deprecation pages, one pricing page (compute the in/out asymmetry and the cache-read ratio yourself), one status history. |
| 0:32–0:38 | 6 | Structural pass — pick **two** of: leaderboard diff vs. a Wayback snapshot; one license blame view; one EU AI Act / Federal Register / CourtListener check; one hardware datasheet bandwidth-vs-FLOPs calculation; one hiring-page delta. |
| 0:38–0:42 | 7 | Score everything (§4). Apply anti-saturation (§5). Resolve ties with the §5 tie-breakers. |
| 0:42–0:45 | 8 | Append all candidates to `../../data/linkedin/ideas.jsonl`. Update `../../data/linkedin/saturation.md`. Present 5–7 pitches in the §6 format. STOP. |

---

## 4. Sweep recipe C — targeted: "here is a topic, find the angle"

Preconditions: the user supplied a topic, link, repo, paper, or company. You are
not searching for a story; you are searching for the *second look*.

1. **Fetch the primary artifact first.** Not the coverage. If the user gave a
   news article, find the paper/repo/pricing page/filing it describes and open
   that. If no primary artifact exists, tell the user and stop — a post with no
   Tier 0 source cannot pass Gate 1.
2. **Read in the limitations-first order** from §1c.
3. **Run the archetype probe matrix below.** Run every row. Each row that returns
   a concrete artifact becomes a candidate angle. Expect 2–4 hits out of 8.
4. **Fetch one adversarial search** — the thing that would kill each surviving
   angle (this pre-loads Gate 2): search for `<subject> reproduction`,
   `<subject> benchmark disagree`, `<subject> issue <the flaw>`, plus the
   maintainer's own explanation of the design choice.
5. **Score the surviving angles** (§4 rubric), apply §5, and present 3–5 angles
   on **one** subject, using the §6 pitch format. Say which one you would pick
   and why in one line. STOP.

### The archetype probe matrix

| # | Archetype | Probe question | Where the answer lives |
|---|---|---|---|
| 1 | The Missing Number | What does this cost, or how long does it take, at the scale in the claim? | Pricing page × token counts; batch size and sequence length behind the throughput figure; GPU-hours in the appendix; the number the announcement gave as a ratio instead of an absolute |
| 2 | The Fine Print | What does the license, AUP, DPA, rate-limit table, or footnote restrict? | `LICENSE`, acceptable-use page, docs "limits"/"quotas" page, model card "out of scope uses", data-retention default |
| 3 | The Older Idea | Which 2014–2020 method is this a rediscovery of, and what killed that one? | The paper's own related-work section; the citation it buries; the technique's name in an older survey |
| 4 | The Unbenchmarked Alternative | Which cheap baseline is missing from Table 1? | Absence of BM25, logistic regression, k-NN, a smaller model, a rules layer, "just fine-tune the 7B", or "just cache it" |
| 5 | The Eval Gap | What is not in the benchmark's data distribution, and what does the scorer accept as correct? | Harness code: prompt template, few-shot count, scoring regex, retry/timeout policy, contamination filter; appendix prompt list |
| 6 | The Deployment Reality | What is the P99, the cold start, the failure recovery, the ops surface, the data-movement cost? | Issue tracker, status history, quota page, "production considerations" doc, the retry logic in the SDK |
| 7 | The Quiet Release | What shipped here with no announcement that deserved one? | Release notes body vs. the blog post; commit log; HF `sort=createdAt`; a small repo that solves a real problem |
| 8 | The Correction | Which of my own past posts does this contradict? | `grep <subject> ../../data/linkedin/posts.jsonl`; your own stated predictions with dates |

---

## 5. The scoring rubric

Score every candidate 0–5 on six dimensions. Names match the
`tools/linkedin/state.py` flags exactly.

| Dimension | Flag | Weight | 0 | 3 | 5 |
|---|---|---|---|---|---|
| **Specific-availability** — is there a checkable number/clause/artifact you can actually retrieve? | `--score-specific` | 3 | No artifact; claim is only in coverage | You found a real number or clause, but need one more fetch to pin it | You have the exact figure/clause plus its location (page, line, table, section) in hand |
| **Angle-freshness** — is the second look non-obvious? | `--score-freshness` | 3 | Restates the announcement, or the obvious "it's hyped" take | Adds context most readers lack | Nobody has published this specific; it required reading the source |
| **Authority-fit** — can THIS user credibly say it? (read `../../data/linkedin/voice-profile.md`) | `--score-authority` | 2 | Outside their domain, or Gate 5 risk | Adjacent; needs a stated caveat per voice.md §8 | Directly inside their stated experience |
| **Audience-relevance** — does the beat audience act on it? | `--score-relevance` | 2 | Trivia | Interesting to a subset | Changes a build/buy/config decision for many readers |
| **Durability** — still true and useful in 6 months? | `--score-durability` | 1 | Stale in a week | True for a quarter | Names a durable mechanism or constraint |
| **Effort (inverse)** — how fast can you reach Gate 1? | `--score-effort` | 1 | >3 h, or needs access you lack | ~1 h | <30 min; sources already open |

### Formula

```
total = 3*specific + 3*freshness + 2*authority + 2*relevance + 1*durability + 1*effort
max   = 60
```

There is no separate scoring command: `add-idea` takes the six scores and prints the
weighted total and the verdict as it records the idea:

```bash
python tools/linkedin/state.py add-idea --slug <slug> --subject "<subject>" --url "<source URL>" --thesis "<one sentence>" \
  --score-specific 5 --score-freshness 4 --score-authority 3 \
  --score-durability 4 --score-relevance 4 --score-effort 3
```

To check the arithmetic before logging, compute it by hand from the formula
above. The weights live as a constant block in `tools/linkedin/state.py`; if the script
and this table disagree, the script wins — report the discrepancy to the user.

### Thresholds and kill rules

| Rule | Effect |
|---|---|
| `total >= 36` (60%) | Minimum to pitch |
| `total >= 45` | Lead the presentation with it |
| `specific <= 2` | **Auto-reject** regardless of total. Law 1 cannot be satisfied. |
| `authority <= 1` | **Auto-reject.** Not the user's to say (voice.md §8). |
| Any Gate 5 exposure (non-public employer/customer/colleague info) | **Auto-reject, no override.** Log with `reason: "gate5"`. |
| `freshness <= 1` | Auto-reject. This is announcement-restatement. |

### Tie-breakers, in order

1. Satisfies the current archetype debt (#7 or #8 owed — see §5b).
2. Higher `specific`.
3. Lower effort (higher `--score-effort`).
4. Older `../../data/linkedin/ideas.jsonl` entry (clear the backlog).
5. Different company from the last published post.

### Worked scoring — three candidates

> **These three examples are synthetic illustrations of the scoring mechanics.
> The numbers, versions, and URLs in them are invented. Never copy a figure from
> this file into a post or a brief.**

**Candidate A — release-notes default flip.** Illustrative: an inference-server
release quietly changes the default KV-cache dtype to FP8, and the release notes
put the throughput gain in the headline while the accuracy delta sits in a linked
table.

| Dim | Score | Why |
|---|---|---|
| specific | 5 | Exact default line in the diff, plus the accuracy table with numbers |
| freshness | 5 | Coverage repeated the throughput number; nobody read the accuracy table |
| authority | 4 | User runs inference serving (per voice-profile) |
| relevance | 5 | Anyone upgrading inherits the new default |
| durability | 4 | The bandwidth-vs-precision tradeoff outlives this release |
| effort | 4 | Two artifacts, both already open |
| **Total** | **3(5)+3(5)+2(4)+2(5)+1(4)+1(4) = 15+15+8+10+4+4 = 56/60** | Lead pitch. Archetype 2, The Fine Print. |

**Candidate B — sim2real success-rate denominator.** Illustrative: a robotics
paper reports 82% task success; the appendix reveals 40 trials with human resets
between episodes.

| Dim | Score | Why |
|---|---|---|
| specific | 4 | Trial count and reset protocol are in the appendix; the per-task breakdown needs one more read |
| freshness | 4 | Denominator critiques are common in general; this specific reset protocol is not reported anywhere |
| authority | 2 | User does not work in robotics — needs the outsider caveat (voice.md §8) |
| relevance | 3 | Matters to a subset of the audience |
| durability | 4 | "Check the denominator" is durable |
| effort | 3 | ~1 h; must read the appendix carefully |
| **Total** | **12+12+4+6+4+3 = 41/60** | Pitchable, borderline. Requires the stated caveat. |

**Candidate C — REJECTED: benchmark rank shuffle.** Illustrative: a model moved
from rank 4 to rank 3 on a chat leaderboard, 0.4 points.

| Dim | Score | Why |
|---|---|---|
| specific | 3 | The delta is real and checkable |
| freshness | 1 | The take writes itself; hundreds of posts will say it |
| authority | 4 | In domain |
| relevance | 1 | 0.4 points changes no decision (§8: sub-1-point shuffles) |
| durability | 0 | Reversed by next week's snapshot |
| effort | 5 | Trivial |
| **Total** | **9+3+8+2+0+5 = 27/60 — below 36, and `freshness <= 1` triggers auto-reject.** | Log to `../../data/linkedin/ideas.jsonl` with `status: "rejected"`, `reason: "leaderboard shuffle <1pt; freshness auto-reject"`. Do not present it. |

---

## 5b. Anti-saturation rules

`../../data/linkedin/saturation.md` is the memory that stops the desk from becoming a
one-note account. Format authority: `references/linkedin/state-schema.md`. Operationally
you need three things from it: subjects with their last-posted date, per-company
post counts for the current month, and the archetype sequence of recent posts.

| Rule | Threshold | Action on violation |
|---|---|---|
| Subject cooldown | Same subject (repo, model, paper, product) posted within **14 days** | Reject the candidate. Exception: archetype 8 (The Correction) about your own prior post — always allowed. |
| Company cap | More than **2 posts about the same company in a trailing 30 days** | Reject. Reframe onto a different subject or drop. |
| Archetype run | Same archetype **3 times in a row** | Reject; pick a different archetype for the same candidate if the artifact supports one. |
| Positive-signal debt | At least **1 in every 4** posts must be archetype **7 (The Quiet Release)** or **8 (The Correction)** | If the last 3 posts were none of those, the next post **must** be #7 or #8. Prioritize those candidates in the presentation and say so out loud. |

```bash
python tools/linkedin/state.py rotation-check
python tools/linkedin/state.py saturation-check --subject "<subject-slug>" --company "<company>"
```

Run `rotation-check` **once per sweep** (it reports the last archetypes and any
debt). Run `saturation-check` **once per surviving candidate**, before scoring is
presented. Both are advisory outputs you must act on: a candidate that fails is
dropped from the presentation and logged with `status: "rejected"` and the reason
the script gave.

If either subcommand is missing, do it by hand: `tail -n 20 ../../data/linkedin/posts.jsonl` (skip `"type": "metrics_observation"` lines)
and compare `subject`, `company`, `archetype`, and `published_at`. Do not skip
the check.

---

## 6. The pitch format

Fill every field. Format authority: `references/linkedin/templates/idea-pitch.md` — if that
template lists additional fields, add them; never drop one of these.

| Field | Rule |
|---|---|
| `ID` | The `idea_YYYY-MM-DD_NNNN` id `add-idea` printed; the slug matches the eventual brief/draft filename |
| `Thesis` | One sentence, ≤15 words, states the finding — not the topic |
| `Archetype` | Number + exact name from references/linkedin/desk.md. One only, never blended. |
| `The checkable specific` | The literal number/clause/flag **plus its location** (table, section, line, page) |
| `Sources` | ≥2, at least one Tier 0, each `URL — retrieved 2026-07-27` |
| `Counter-source` | The artifact or search that could kill the thesis; pre-loads Gate 2 |
| `Why now` | The dated event that makes this current |
| `Durability` | One line: what is still true in 6 months |
| `Authority fit` | One line citing `../../data/linkedin/voice-profile.md`; name the caveat if one is needed |
| `Score` | All six sub-scores and the weighted total out of 60 |
| `Effort` | Minutes to Gate 1 |
| `Risk flags` | Gate 5 exposure, saturation status, license/legal sensitivity, or `none` |
| `Kill condition` | The specific fact that, if found during research, ends this pitch |

### Presentation format to the user

```
5 pitches for 2026-07-27. Rotation status: <output of rotation-check>.
Surfaces swept: <list>. Not reached: <list or "none">.

1) [56/60] <Thesis>  — archetype 2 The Fine Print
   Specific: <number + where>
   Source: <url> (retrieved 2026-07-27)
   Risk: none | Effort: 25 min
   Kill condition: <fact>

2) [41/60] ...
...

Recommended: #1 (highest score, clears the archetype-7/8 debt with #3 as backup).
Pick a number and I'll open Mode B (research → brief → Gate 1). I have not
drafted anything yet.
```

Then STOP. No drafting until the user names a number.

### Example pitch 1 — strong

> Synthetic illustration. Invented numbers and URLs.

```
ID: idea_2026-07-27_0001
Thesis: The FP8 KV-cache default ships a 3.1-point accuracy drop the notes don't headline.
Archetype: 2 — The Fine Print
The checkable specific: release diff flips --kv-cache-dtype from auto to fp8_e4m3
  (server/config.py, line 214); linked accuracy table shows 71.4 -> 68.3 on the
  long-context eval, footnote 2.
Sources:
  - https://github.com/<org>/<repo>/compare/v0.10.4...v0.11.0 — retrieved 2026-07-27 (Tier 0)
  - https://github.com/<org>/<repo>/releases/tag/v0.11.0 — retrieved 2026-07-27 (Tier 0)
  - https://github.com/<org>/<repo>/issues/8812 — retrieved 2026-07-27 (Tier 0, user reports)
Counter-source: maintainer PR comment arguing the drop is within run-to-run
  variance — read PR #8790 before drafting.
Why now: v0.11.0 tagged 2026-07-24; upgrade traffic starts this week.
Durability: the precision-vs-bandwidth tradeoff and "read your defaults on
  upgrade" both outlive this version.
Authority fit: voice-profile lists 4 years running inference serving. No caveat needed.
Score: specific 5, freshness 5, authority 4, relevance 5, durability 4, effort 4 = 56/60
Effort: 25 min to Gate 1
Risk flags: none. Subject last posted: never. Company count this month: 0.
Kill condition: if the accuracy table is measured on a different checkpoint than
  the throughput number, the comparison is invalid and the pitch dies.
```

### Example pitch 2 — borderline, presented with its score

> Synthetic illustration. Invented numbers and URLs.

```
ID: idea_2026-07-27_0002
Thesis: An 82% manipulation success rate covers 40 trials with human resets each episode.
Archetype: 5 — The Eval Gap
The checkable specific: appendix C.2 states 40 trials per task and "the operator
  re-positions objects between episodes"; the abstract reports 82% with no denominator.
Sources:
  - https://arxiv.org/abs/2607.XXXXX — retrieved 2026-07-27 (Tier 0, appendix C.2)
  - https://ar5iv.labs.arxiv.org/html/2607.XXXXX — retrieved 2026-07-27 (Tier 0, section jump)
Counter-source: 40 trials may be the field's norm for this task class — check two
  CoRL 2025 papers on the same benchmark before claiming it is low.
Why now: posted to arXiv 2026-07-25, on the Hugging Face daily papers page today.
Durability: "check the denominator and the reset protocol" is durable; the
  specific paper is not.
Authority fit: voice-profile does not list robotics. Requires the outsider caveat
  from voice.md §8 ("I don't run manipulation experiments, so read this as a
  reader of the paper").
Score: specific 4, freshness 4, authority 2, relevance 3, durability 4, effort 3 = 41/60
Effort: ~60 min to Gate 1 (must read appendix + 2 comparison papers)
Risk flags: authority 2 — caveat mandatory. If the two CoRL comparisons show 40
  trials is standard, the thesis weakens to a general point and should be dropped.
Kill condition: 40 trials is standard practice for this benchmark → drop.
```

Why B is borderline and not rejected: it clears 36, `specific` is 4, and the
mechanism (denominator + reset protocol) is durable. What makes it risky is
`authority 2` — it is publishable only with the stated caveat, and it loses to
candidate A on every other dimension.

---

## 7. Idea backlog hygiene

`../../data/linkedin/ideas.jsonl` is append-only, one JSON object per line. Record fields
(authority: `references/linkedin/state-schema.md`):

```json
{"archetype": 2, "archetype_name": "The Fine Print", "auto_reject_reasons": [], "company": "<org>", "company_key": "org", "counter_source": null, "created_at": "2026-07-27T09:00:00Z", "created_date": "2026-07-27", "discovered_via": "github-release", "expires": "2026-08-17", "id": "idea_2026-07-27_0001", "notes": null, "rubric_weights": {"authority": 2, "durability": 1, "effort": 1, "freshness": 3, "relevance": 2, "specific": 3}, "score_verdict": "lead_pitch", "scores": {"authority": 4, "durability": 4, "effort": 4, "freshness": 5, "relevance": 5, "specific": 5}, "slug": "2026-07-27-inference-fp8-default", "source_tier": 0, "status": "pitched", "subject": "<repo> v0.11.0 kv-cache default", "subject_key": "repo-v0-11-0-kv-cache-default", "tags": ["inference", "quantization"], "thesis": "...", "type": "idea", "url": "https://...", "weighted_score": 56}
```

| Rule | Detail |
|---|---|
| Log everything | Every candidate from every sweep, including rejects. A reject with a reason stops you re-litigating it next week. |
| `status` values | `pitched` (what `add-idea` writes) · `chosen` · `posted` · `rejected` · `expired` (the values `state.py set-status` accepts) |
| `reason` required | Mandatory whenever `status` is `rejected` or `expired`. Use the rule that killed it, e.g. `"freshness auto-reject"`, `"gate5"`, `"subject cooldown 14d"`, `"tier4-only, no artifact"`. |
| `expires` | `created_date` + 21 days |
| Re-check before sweeping | Step 2 of every sweep recipe. A carried-forward idea that now has a new artifact gets re-scored, and often scores higher. |
| Expiry pass | Anything past `expires` and still `pitched`: `state.py expire-ideas` appends the `expired` status for you; for one idea use `set-status --status expired --reason "21d no pickup — <what went stale>"`. Do not silently delete. |
| Revival | An expired idea may be revived only with a **new** Tier 0/1 artifact retrieved today. Note the new source and re-score from scratch. |

```bash
python tools/linkedin/state.py set-status --idea <id-or-slug> --status rejected --reason "<the rule that killed it>"
python tools/linkedin/state.py list ideas --status pitched
python tools/linkedin/state.py expire-ideas
```

If any of those subcommands do not exist, run `python tools/linkedin/state.py --help`
and use the equivalent it lists. Last resort: append the single-line JSON object
to `../../data/linkedin/ideas.jsonl` directly. Never leave a sweep without writing the
candidates down.

---

## 8. What is NOT post-worthy

Reject on sight. Do not score these; log them with the reason and move on. The
right column is the *only* thing that turns each into a real candidate.

| Rejected | Why | Only postable if |
|---|---|---|
| Funding rounds, valuations, "raises $X" | No technical content; nothing checkable that changes a reader's decision | The round document itself contains a technical or pricing commitment you can quote |
| Leaderboard shuffles under 1 point | Noise inside run-to-run variance; reversed next snapshot | You read the harness and found the *reason* the score moved (that is archetype 5, and the subject is the harness) |
| Rebrands, renames, new logos, new website | Zero information | The rename accompanies a license or terms change (then the subject is the license diff) |
| "We're hiring" / team announcements / org charts | Not a finding | A req reveals a checkable technical fact, framed per §1i as spend not roadmap |
| Conference recaps with no finding | "Great energy, learned a lot" is not a post | You have one specific number, quote, or admitted limitation from a named talk, with the date |
| Anything needing non-public information | **Gate 5, no override** — employer, customer, colleague, internal system, unreleased product, internal metric, internal wiki/ticket/CR/design doc | A public Tier 0/1 source supports the identical point. If it doesn't, the point is dropped, not softened. |
| Topics outside the user's authority | The stranger test fails; the post reads as borrowed opinion | It is inside their adjacent domain **and** carries the explicit caveat from voice.md §8. `authority <= 1` is still an auto-reject. |
| Roadmap speculation about a named company | voice.md §4d bans predicting a company's roadmap as fact | You report only the dated artifact (a docs move, a req, a deprecation notice) and label the inference as inference per Law 5 |
| Criticism of an individual person | voice.md §4d: criticize work, artifacts, decisions, and companies' public choices — never people | Reframe onto the artifact. If the post only works by naming a person negatively, there is no post. |
| Predictions with no falsifiable content | "AI will change everything in 2027" | The prediction names a date, a metric, and a threshold you would be judged wrong by |
| Reposting someone else's analysis | The value is theirs; this is aggregation | You verified their claim against the primary source yourself, credit them by name, and add a specific they did not have |
| "Thoughts?" polls and open questions with no work behind them | Engagement bait, banned by Law 6 | You did the work, reached a genuinely open question, and state what evidence would resolve it (voice.md §8, "open research question") |

---

## 9. Handling "what's trending?" as a question

When the user asks what is trending rather than for pitches, the output is a
readout, not pitches. Same preconditions, same no-memory rule.

1. Sweep recipe A, steps 1 and 3 only (skip verification).
2. Report 5–10 items in one table: `Item | Surface | What changed | Signal or noise`.
3. Label each item **signal** (an artifact changed: a release, a price, a
   license, a measurement) or **noise** (attention changed but no artifact did).
   Say which is which; that judgment is the value.
4. Name every surface you swept and every surface you could not reach.
5. Close with: "Want pitches from any of these? Say which, and I'll score them."
   Then STOP — a trend readout is not permission to draft.

---

## 10. Mode A exit checklist

Do not present until all nine are true.

- [ ] `../../data/linkedin/voice-profile.md` read this session
- [ ] Last 10 rows of `../../data/linkedin/posts.jsonl` read; `../../data/linkedin/saturation.md` read
- [ ] Backlog re-checked; expiry pass run
- [ ] Every presented pitch has ≥1 Tier 0 source with today's retrieval date
- [ ] Every presented pitch has a checkable specific **with its location**
- [ ] All six sub-scores recorded; every presented total ≥36; no auto-reject rule violated
- [ ] `rotation-check` and `saturation-check` run; archetype debt stated in the presentation
- [ ] All candidates — kept and rejected, with reasons — appended to `../../data/linkedin/ideas.jsonl`
- [ ] Presentation ends with the STOP line and no draft text anywhere in the reply

Next step once the user picks: `references/linkedin/research-protocol.md` (Gate 1, Gate 2),
then `references/linkedin/post-anatomy.md` and `references/linkedin/voice.md` for the draft.
