# Post Brief — Gate 1 artifact

Copy this file to `../../data/linkedin/briefs/<slug>.md` and fill every slot before writing one line of post prose.

## When to use

- Start of Mode B (Build), immediately after reading `../../data/linkedin/voice-profile.md` and running `python tools/linkedin/state.py rotation-check`.
- Gate 1 is passed only when **no slot below is empty** and the completeness checklist at the bottom is all `[x]`.
- `TBD`, `?`, and blank cells mean the research is not done. They are not placeholders you may draft around.

```bash
# 1. pick the slug: YYYY-MM-DD-<kebab-subject>, max 61 chars, [a-z0-9-] only
cp references/linkedin/templates/post-brief.md ../../data/linkedin/briefs/2026-07-27-vllm-prefix-cache-math.md
# 2. before filling it in, confirm the idea is not saturated
python tools/linkedin/state.py saturation-check --subject "<subject>" --company "<company>" --hook-pattern <pattern>
```

Delete this header block (everything above the `---` line) from your copy. Keep the HTML comments while filling in; delete them when the brief is complete.

---

<!-- ============================ 1. METADATA ============================ -->
## 1. Metadata

| Field | Value |
|---|---|
| slug | <!-- YYYY-MM-DD-kebab-subject. Must equal the brief filename and the draft filename. Never changes after today, even if publishing slips. --> |
| date_started | <!-- YYYY-MM-DD, today --> |
| archetype_candidate | <!-- integer 1-8 + name, e.g. "1 - The Missing Number". Names and numbers are fixed in references/linkedin/desk.md; never renumber. --> |
| subject | <!-- 2-6 words. This exact string goes into ideas.jsonl, posts.jsonl, and saturation.md. --> |
| company | <!-- lead org, or "none" for community/academic work --> |
| idea_id | <!-- idea_YYYY-MM-DD_NNNN if this came from the backlog, else "direct request" --> |
| hook_pattern | <!-- one value from references/linkedin/state-schema.md section 9b --> |
| rotation_check | <!-- paste the one-line result of `python tools/linkedin/state.py rotation-check` --> |
| saturation_check | <!-- paste the result lines. If any rule is BLOCKED, stop or record the documented override here. --> |

<!-- STOP if saturation-check exited 1 and you have no override allowed by
     references/linkedin/state-schema.md section 9a. Blocked means pick another idea. -->

<!-- ============================ 2. THESIS ============================ -->
## 2. Thesis — one sentence

<!-- One declarative sentence. Contains the specific. No "and" joining two claims -
     one idea per post (voice.md section 3). This exact string goes into
     posts.jsonl as `thesis`.
     Bad:  "Prefix caching is interesting and the docs are confusing."
     Good: "The prefix-cache win is a traffic-shape win, not a throughput win."  -->

>

## 3. Reader takeaway — one sentence

<!-- What the reader knows or does differently after 60 seconds. Written from the
     reader's side, not yours.
     Bad:  "Readers will understand prefix caching better."
     Good: "Before quoting a prefix-cache speedup, check your own prefix-reuse
            rate; below ~30% reuse the feature is a no-op."                     -->

>

## 4. Audience and use

| Field | Value |
|---|---|
| primary_reader | <!-- a specific role, e.g. "platform engineers who own an inference endpoint". Not "tech leaders". Must match `target_audience` in ../../data/linkedin/voice-profile.md. --> |
| what_they_can_do | <!-- the concrete action: a check to run, a config to look at, a number to recompute, a decision to delay --> |
| why_they_cannot_get_this_from_the_announcement | <!-- one clause. If you cannot answer, the post is a restatement. Kill it. --> |

<!-- ========================= 5. CLAIM LEDGER ========================= -->
## 5. Claim ledger

<!-- One row per claim that will appear in the post. EVERY number, price, quote,
     version, date, percentage, and license clause needs a row. Columns are fixed
     by references/linkedin/research-protocol.md - do not add, drop, or reorder them.
     `id` is C1, C2, ... and is referenced from the draft; their URLs go into posts.jsonl
     `sources` (`add-post --source`). Tier definitions are repeated below for convenience only;
     research-protocol.md is authoritative. -->

| id | claim as it will appear in the post | source_url | tier | retrieved | exact support (quote, section, or file:line) | confidence |
|---|---|---|---|---|---|---|
| C1 |  |  |  |  |  |  |
| C2 |  |  |  |  |  |  |
| C3 |  |  |  |  |  |  |
| C4 |  |  |  |  |  |  |
| C5 |  |  |  |  |  |  |

<!-- tier: 0 = primary artifact (paper PDF, official docs, pricing page, LICENSE,
        model card, repo source, changelog, regulatory filing)
      1 = author/maintainer statement, issue or PR thread, conference talk, or
        your own reproduction run
      2 = named-sourced secondary reporting
      3 = newsletter, aggregator, social post - NEVER the support for a number
     retrieved: YYYY-MM-DD you actually opened the URL.
     confidence: high / medium / low. Anything below high must be labelled as
        uncertain in the post text (voice.md Law 5). -->

**Ledger minimums (Gate 1):** at least 5 rows from at least 5 distinct URLs, at least 2 rows at tier 0, zero numbers sourced at tier 3, and at least one counter-source row (section 9).

<!-- ===================== 6. GATE 2 FALSIFICATION ===================== -->
## 6. Gate 2 — falsification record

<!-- One honest attempt to kill your own angle, done BEFORE drafting. Fill all
     four parts. An empty or hand-waved section 6 fails Gate 2. -->

**Thesis under test:** <!-- restate section 2 verbatim -->

**Three counter-arguments, strongest first**

1. <!-- a reason the thesis is wrong, stated as its holder would state it -->
2. <!--  -->
3. <!--  -->

**Three counter-searches actually run**

<!-- Searches designed to FIND the disconfirming evidence, not to confirm you.
     Write the literal query, where you ran it, and what came back - including
     "nothing relevant", which is a real result. -->

| # | query run | where | what came back | changes the thesis? |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |

**Outcome** — pick exactly one:

- [ ] `survives` — thesis holds unchanged. Say which counter-argument came closest and why it fails.
- [ ] `narrowed` — thesis holds only under a stated condition. Write the narrowed thesis below and copy it back into section 2.
- [ ] `dies` — thesis is wrong. **STOP.** Do not draft it. Either draft the corrected thesis (start a new brief, or rewrite sections 2-5 here) or `set-status` the idea to `rejected` with a `reason`. If the dead thesis was already published, open a `corrections.jsonl` record.

**Narrowed / corrected thesis (if applicable):**

>

<!-- ======================== 7. ARITHMETIC ======================== -->
## 7. Arithmetic

<!-- Every computed number in the post gets shown here: inputs (each with a
     ledger id), the operation, the result, and the assumptions. If the post has
     no computed number, write "none" and say which ledger row carries the
     specific instead. Never publish a figure whose arithmetic is not here. -->

| output | formula | inputs (ledger ids) | result | rounding shown in post |
|---|---|---|---|---|
|  |  |  |  |  |

**Assumptions behind those inputs**

1. <!-- e.g. "assumes 1,000-token system prompt, which is the median in their own example" -->
2. <!--  -->

**Sensitivity:** <!-- which single assumption, if wrong, flips the conclusion - and by how much. One sentence. -->

<!-- ======================== 8. STEEL-MAN ======================== -->
## 8. Steel-man, drafted in full

<!-- Write the strongest case for the other side as a full paragraph, well enough
     that its holder would nod (voice.md Law 4). Then your position. The post
     will compress this to 1-3 lines; drafting it long first is what stops it
     from becoming a straw man.
     Bad:  "Some people think it's fine, but they're wrong."
     Good: "The case for shipping the default as-is is real: the failure mode is
            recoverable, the fix is one config flag, and holding the release
            costs a quarter of distribution."                                  -->

**Best case for the other side:**

**My position, and the one thing that would move me:**

<!-- ====================== 9. COUNTER-SOURCE ====================== -->
## 9. Counter-source (at least 1 required)

<!-- A source that argues against the thesis, written by someone who is not you.
     A maintainer explaining the design choice, a reproduction that worked, a
     benchmark that disagrees. "I could not find one" is not acceptable at Gate 1
     - if genuinely nothing exists, that absence is itself a finding and must be
     stated in the post with the searches you ran (section 6). -->

| ledger_id | url | tier | who wrote it | what it argues | why the thesis still holds (or how it narrowed) |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- ==================== 10. OPEN QUESTIONS ==================== -->
## 10. Open questions and what would change my mind

| open question | what evidence would settle it | goes in the post? |
|---|---|---|
|  |  |  |
|  |  |  |

**Explicitly not claimed:** <!-- list what a reader might wrongly infer from the post, that you are NOT asserting. Guards against voice.md section 4d. -->

<!-- ===================== 11. GATE 5 ATTESTATION ===================== -->
## 11. Gate 5 — confidentiality and employer attestation

Check the box only if it is literally true. This gate has no override (references/linkedin/desk.md Gate 5).

- [ ] **Every claim in this brief comes from a public source listed in section 5. This post contains no non-public information about my employer, its customers, its colleagues, its internal systems, unreleased products, or internal metrics, and nothing sourced from an internal network, wiki, ticket, code review, or design doc.**

| Field | Value |
|---|---|
| employer (from voice-profile) | <!-- --> |
| does the post name or implicate the employer? | <!-- yes / no. If yes, state the public source for every employer-related claim. --> |
| any insight that originated in internal work? | <!-- yes / no. If yes: name the public source that independently supports it, or drop the point. Write which you did. --> |
| disclosure line required? | <!-- per `employer_disclosure_rule` in ../../data/linkedin/voice-profile.md. If yes, paste the exact line as it will appear in the post. --> |

<!-- STOP if the box above cannot be checked. Ask the user. Do not draft. -->

<!-- ===================== 12. AUTHORITY CHECK ===================== -->
## 12. Authority check against `../../data/linkedin/voice-profile.md`

| Field | Value |
|---|---|
| authority tier for this subject | <!-- first_hand / adjacent / outsider_read_only, taken from the subject lists in ../../data/linkedin/voice-profile.md --> |
| claim I am entitled to make | <!-- e.g. first_hand: "I ran this"; adjacent: "in systems next to this"; outsider_read_only: "reading the paper only" --> |
| caveat line, if not first_hand | <!-- paste the exact sentence that will appear in the post, e.g. "I don't run training at this scale, so read this as an outsider's read of the paper." Required for outsider_read_only (voice.md section 8). --> |
| subject on the banned list? | <!-- yes/no. If yes, STOP - do not draft. --> |
| tone dials to respect | <!-- bluntness / technical depth / personal, copied from voice-profile --> |

<!-- ===================== 13. FIRST COMMENT ===================== -->
## 13. Planned first comment

<!-- LinkedIn suppresses reach on posts with outbound links (voice.md section 5),
     so the primary source URL goes in the first comment and the post says so.
     Write the exact text here; it is published immediately after the post and is
     covered by the same Gate 4 approval. -->

**In-post pointer line (exact text):** <!-- e.g. "Docs link in the first comment." -->

**First comment (exact text, plain, no markdown):**

```
```

<!-- ===================== 14. HASHTAGS ===================== -->
## 14. Hashtag candidates

<!-- 0-3, specific not generic, at the very end of the post on their own line.
     #LLMInference yes. #AI #Tech #Innovation no (voice.md section 5). -->

| candidate | specific enough? | keep |
|---|---|---|
|  |  |  |

**Final set (0-3):** <!-- goes into posts.jsonl `hashtags` -->

<!-- ===================== 15. GATE 1 CHECKLIST ===================== -->
## 15. Completeness checklist — Gate 1

Every line must be `[x]` before drafting. Do not draft with an unchecked box; go back and do the research.

- [ ] Slug set, and it matches the intended `../../data/linkedin/drafts/<slug>.txt` filename
- [ ] `rotation-check` run and pasted; chosen archetype is not blocked
- [ ] `saturation-check` run and pasted; no blocked rule, or a documented override
- [ ] Thesis is one sentence, one idea, and contains the specific
- [ ] Reader takeaway is one sentence, written from the reader's side
- [ ] **Claim ledger has at least 5 rows**
- [ ] **At least 5 distinct source URLs**
- [ ] **At least 2 ledger rows at tier 0**
- [ ] **Every number, price, date, version, percentage, and quote in the planned post has its own ledger row**
- [ ] No number is supported only by a tier 3 source
- [ ] Every ledger row has a `retrieved` date
- [ ] Gate 2 recorded: 3 counter-arguments, 3 counter-searches with results, one outcome selected
- [ ] Outcome is `survives` or `narrowed` (if `dies`, this brief is closed, not drafted)
- [ ] Arithmetic table filled, or "none" written with the carrying ledger row named
- [ ] Sensitivity sentence written
- [ ] Steel-man drafted as a full paragraph, and it is not a straw man
- [ ] **At least 1 counter-source row**
- [ ] Open questions listed with what would settle them
- [ ] Gate 5 attestation box checked
- [ ] Authority tier recorded; caveat line written if not first_hand
- [ ] First comment text written verbatim, with the in-post pointer line
- [ ] Hashtags decided (0-3)

**Next step after all boxes are checked:** load `references/linkedin/post-anatomy.md` and `references/linkedin/voice.md`, then write the source `../../data/linkedin/drafts/<slug>.md` and format it to `<slug>.txt` with `tools/linkedin/format_post.py` (see `references/linkedin/formatting.md` §1 and `references/linkedin/templates/post-draft.md`).

---

## Worked example of the two hardest sections

Copy the shape, not the content.

**Section 5, one filled ledger row**

| id | claim as it will appear in the post | source_url | tier | retrieved | exact support (quote, section, or file:line) | confidence |
|---|---|---|---|---|---|---|
| C1 | "their own docs describe the benefit as applying to shared-prefix traffic" | `https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html` | 0 | 2026-07-27 | "APC ... when a new query shares the same prefix" — Introduction, para 1 | high |
| C2 | "batch-1 single-tenant traffic sees near-zero reuse" | `https://github.com/vllm-project/vllm/issues/4412` | 1 | 2026-07-27 | maintainer comment 2026-06-30: "with no shared prefix there is nothing to hit" | high |

**Section 6, one filled counter-search row**

| # | query run | where | what came back | changes the thesis? |
|---|---|---|---|---|
| 1 | `prefix caching benefit unique prompts benchmark` | web search | Two blog posts reporting gains at batch 1 — both used a fixed 900-token system prompt, i.e. a shared prefix after all | No. Narrows it: the claim is about prefix reuse, not batch size. Thesis reworded. |

**Section 8, bad vs good steel-man**

- Bad: "Some people say the feature is still useful, but they haven't measured it."
- Good: "The case for enabling it by default is strong: almost every production deployment does have a fixed system prompt, the memory cost is bounded by a configurable block budget, and a feature that helps 80% of deployments and no-ops for the rest is a reasonable default. My objection is narrower — the published speedup figure is measured on the favourable traffic shape and is quoted as if it were universal."
