# Engagement — Mode D

Per-post and per-comment procedure: read what came back, triage it, reply in voice, correct errors, log everything.

## When to use

Triggers: "check comments", "check the comments on my last post", "how did it do", "reply to this comment", "any replies?", or any sweep that `state.py due-sweeps` reports as due.

Mode D is **per post and per comment**. Aggregate and periodic work (weekly/monthly retro, voice-drift audit, saturation ledger) is Mode E — see `references/linkedin/review-cadence.md`.

## Preconditions

Check all five before touching a comment. If any fails, fix it first.

| # | Precondition | How |
|---|---|---|
| 1 | State store exists | `python tools/linkedin/state.py init` (idempotent) |
| 2 | Voice profile loaded | Read `../../data/linkedin/voice-profile.md` in full. It sets what the user may credibly claim and their employer limits. If missing, stop and create it per `references/linkedin/templates/voice-profile.md`. |
| 3 | Voice laws loaded | Read `references/linkedin/voice.md` §2 (seven laws) and §4 (ban list). Replies obey both. |
| 4 | The post is logged | The post must have a row in `../../data/linkedin/posts.jsonl` with a slug and `published_at`. If it is not logged, log it before sweeping — otherwise sweep timing cannot be computed. |
| 5 | Browser access confirmed | Reading and posting comments goes through `references/linkedin/browser-ops.md`. If no browser tool is present, you can still triage comment text the user pastes in; you cannot post replies yourself. Say which situation you are in. |

Gate 5 (confidentiality) and Gate 6 (no fake engagement) from `references/linkedin/desk.md` apply to every reply, unchanged.

---

## 1. The sweep schedule

### There is no timer

You cannot wake yourself up. State this to the user once, plainly, and do not pretend otherwise:

> I can't run on a schedule by myself. Either ask me ("check the comments on X") or set a recurring reminder so you remember to ask. If your setup has a recurring-task or cron facility, point it at "run linkedin Mode D sweep" — otherwise a calendar reminder at +90 minutes and +1 day works fine.

Never claim a sweep happened that you did not run. Never fabricate metrics from a window you did not observe.

### Which sweeps are due

```bash
python tools/linkedin/state.py due-sweeps
```

Output: one line per post with a sweep window that has opened and has no logged sweep, ordered oldest first. Optional `--now 2026-07-27T14:00:00Z` to compute against a specific time instead of now.

If `due-sweeps` is unavailable or errors, fall back to arithmetic: read `published_at` from `../../data/linkedin/posts.jsonl`, add each offset below, compare to now.

### Schedule

| Window | Offset from `published_at` | Check | Do |
|---|---|---|---|
| **T+90 minutes** | +1h30m | Did the first comment (source link) post, and is it visible? Any formatting break — collapsed line breaks, literal `**`, broken fold? Any early factual challenge? First comments. | Post the source link if it is missing. Fix formatting only via edit if the break is cosmetic and you disclose per §4. Triage every comment present. Answer at most 5 replies this window, by §2 priority. Snapshot metrics. |
| **T+24 hours** | +24h | Full comment set. Reposts and quote-reposts (a quote-repost often carries the real argument). Who commented, and are they in the target audience. | Full triage, all classes. Reply to everything the priority order says to reply to. Snapshot metrics. Append any comment that is a next-post idea to `../../data/linkedin/ideas.jsonl`. |
| **T+7 days** | +7d | Late second-order comments. Whether a claim in the post got challenged and survived. Final reach numbers. | Final metrics snapshot. Close the thread: last replies, then stop replying unless something substantive arrives. Write `closed` in the `notes` of the `t+7d` engagement record (there is no closed field). Decide whether a follow-up post is warranted and, if yes, pitch it — do not write it in this mode. |
| **T+30 days** | +30d | Durability: has anything published since falsified the post's thesis? Did the number change (new pricing page, new model version, retracted benchmark)? | If the thesis broke, open an archetype 8 (**The Correction**) idea in `../../data/linkedin/ideas.jsonl` and log a correction row. Otherwise write "held" in the `notes` of the `t+30d` record. Feeds the monthly retro in `references/linkedin/review-cadence.md`. |

Rules:
- A missed window is not made up later. Log it with `update-metrics --slug <slug> --stage <stage> --notes skipped` (which also clears that stage from `due-sweeps`) and move to the next.
- Pace like a human (Gate 6). Do not post 12 replies inside two minutes. Space replies out; if the user wants them all now, tell them the pacing risk and let them decide.
- Never reply to a comment older than 30 days unless the user asks. A reply that resurfaces a month-old post reads as reach-hunting.

---

## 2. Comment triage taxonomy

Exactly eight classes. Every comment gets exactly one. The `id` column is the value stored in `../../data/linkedin/engagement.jsonl` field `comment_class` and validated by `tools/linkedin/state.py`; do not invent new ids.

| # | id | How to recognize it | Reply? | Target length | Reply objective |
|---|---|---|---|---|---|
| 1 | `agree_adds` | Agrees or extends, and brings a fact you did not have: a number, a version, a second data point, "we saw the same at N QPS". | Usually | 1–2 sentences | Acknowledge the new fact by name, add one specific back if you have one. Never just "thanks". |
| 2 | `disagree_evidence` | Disagrees and cites something: a benchmark, a doc, their own production experience with detail. | Usually | 2–4 sentences | Concede the part that is right, then hold the part that is defensible, with a reason. The public record is the deliverable, not winning. |
| 3 | `correction_valid` | You check it and the commenter is right; the post is wrong. Includes "your number is stale — they repriced on 2026-07-20". | Always | 1–3 sentences | Concede plainly, thank them without grovelling, state the corrected fact. Then run the correction ladder (§4). |
| 4 | `real_question` | A genuine question you can answer from the sources you already read, or answer honestly with "I don't know". Has a specific object ("does this hold at batch 1?"). | Always | 1–4 sentences | Answer it, or say you don't know and name what would answer it. Do not upsell. |
| 5 | `vague_praise` | "Great post", "so true", "insightful", "well said" — no content. | Sometimes | 0–1 sentence | Usually a reaction and nothing else. Reply only if the commenter is credible per §7 and only with a new specific or a real question back. |
| 6 | `promo_spam` | Pitches a product/newsletter/service, links unrelated content, "DM me", generic AI-generated flattery followed by a link, off-topic. | Never | 0 | No reply. Recommend to the user: ignore, or delete/report if it is spam on their post. Do not engage to "correct" a spammer. |
| 7 | `hostile` | Insults, bad faith, argues about something the post did not say, escalates after being answered, questions motives instead of claims. | Never | 0 | No reply. If it contains a real technical claim buried in the hostility, reclassify as `disagree_evidence` and answer only the claim — once. Otherwise recommend hide/delete and move on. |
| 8 | `source_request` | "Link?", "where's the paper", "source for that number?", "can you share the repo". | Always | 1 sentence | Deliver the exact URL and the location inside it (section, table, line). Cheapest trust you will ever buy. |

### Priority order when there are many

Answer in this order. Stop when you hit the per-window reply cap (5 at T+90m, no cap at T+24h but pace them).

1. `correction_valid` — always first. An uncorrected error compounds by the hour.
2. `disagree_evidence` — an unanswered evidenced disagreement reads as conceded.
3. `real_question` — cheap, high trust.
4. `source_request` — batch these; one line each.
5. `agree_adds` — reply to the ones that brought a fact worth naming.
6. `vague_praise` — only if credible (§7). React otherwise.
7. `hostile` — no reply.
8. `promo_spam` — no reply.

Tie-breakers, applied in order, within a class:
1. Credible practitioner (§7) before non-credible.
2. Comment with a checkable specific before one without.
3. Earliest timestamp.
4. Comment with replies/reactions under it before an isolated one (that thread is where readers are looking).

### Ambiguity rules
- Disagreement **without** evidence, stated civilly → treat as `disagree_evidence` with a one-sentence reply asking what they measured. Do not classify civil disagreement as `hostile`.
- Praise **plus** a specific → `agree_adds`, not `vague_praise`.
- Question **plus** a pitch → `promo_spam`.
- A comment you cannot classify → `real_question` if it ends in a question mark, `vague_praise` otherwise. Note the ambiguity in the log's `notes`.

---

## 3. Reply voice

All seven laws in `references/linkedin/voice.md` §2 apply at reply scale, and the ban list in §4 applies verbatim. A reply is a small post, not a different register.

### Mechanics

| Rule | Detail |
|---|---|
| Length | 1–4 sentences. Hard cap 400 characters. Over that, it should have been a post. |
| Opening | Lead with the concession or the specific. Never with the pleasantry. |
| Never | Restate the post's thesis at the commenter. They read it. |
| Bring | One NEW specific if you have one — a second number, the section reference, what you actually ran. If you have none, say less. |
| Names | Use the commenter's first name only if it reads naturally in the sentence. Never "Great question, Sarah!" |
| Banned in replies | "Great question", "Great point", "Thanks for sharing", "100%", "This.", "Couldn't agree more", "Spot on", emoji, exclamation marks, hashtags, @-mentions for reach. |
| Certainty | Label inference as inference (Law 5). "I haven't tested that" is a complete and strong answer. |
| Two-exchange limit | After two exchanges with the same person on the same point: concede, or say once that you see it differently and leave it, or (only if the user chooses) move to DM. Never a third round in public. |
| No last word | Do not reply to their reply just to close the loop. Silence after a good exchange is fine. |

### Worked pairs

**1. `agree_adds`**

> Comment (infra engineer, headline "Staff Engineer, model serving"): "Matches what we saw. At batch 1 the KV-cache reuse win basically vanished for us — we measured about 4% on unique-prefix traffic vs the 40% they advertise."

Bad reply: "Great point! Thanks for sharing your experience. This is exactly what I was getting at — the hype rarely survives production."
(Repeats the thesis, adds nothing, banned opener, smug close.)

Good reply:
> "4% on unique prefixes is close to what their own appendix C implies once you strip the shared system prompt. Useful data point — what was your P99 under that mix?"

**2. `disagree_evidence`**

> Comment: "This is unfair. The 3x cost figure ignores that they cache tool results by default, which cuts real-world retries a lot. Their docs say cache hit rates over 60% in production."

Bad reply: "Respectfully, I disagree. The point stands. Retries are the dominant cost driver and no amount of caching changes that."
(No concession, no evidence, restates thesis.)

Good reply:
> "Fair — I should have said the 3x assumes cache misses, and the docs do claim 60%+ hit rates. At 60% the multiplier drops to roughly 1.8x by my arithmetic. That's a real difference, and it's still not the 0.3x the launch post implies. The number I'd want is hit rate on their own benchmark's prompt distribution, which isn't published."

**3. `correction_valid` — the commenter is right**

> Comment (maintainer of the project): "The pricing you quoted was replaced on 2026-07-20. Input is $0.18 now, not $0.27. Changelog entry is in the API release notes."

Bad reply: "Ah my bad! Thanks so much for the correction, I really appreciate you taking the time. Always learning! The broader point about input-heavy workloads still stands though."
(Grovelling, then a "but I was still right" move. Both are tells.)

Good reply:
> "You're right, and thanks — input went from $0.27 to $0.18 per million tokens on 2026-07-20. That widens the input gap to 16x, which strengthens the input-heavy argument and weakens the 'not worth switching' line at the end."

Then: run §4 with `severity=number`, `remedy=thread_reply` (this reply, naming the old and the new number, is the remedy), and log it.

**4. `real_question`**

> Comment: "Does the degradation past 8k context show up with the retrieval reranker enabled, or only in the raw setup?"

Bad reply: "Great question! It depends on your setup. There are a lot of variables at play here. Happy to chat more if you want to DM me."
(Non-answer plus a DM funnel.)

Good reply:
> "Only the raw setup is measured — table 3 is reranker-off, and the paper doesn't run the reranker-on ablation. So I don't know, and neither do they, on published evidence. If you have a reranker in front of it, that's the ablation worth running locally before you trust the 32k number."

**5. `source_request`**

> Comment: "Source on the retry median?"

Good reply:
> "Appendix B, table B.2 of the paper — link is in the first comment. Median 3 retries per tool call, n=1,200 tasks."

**6. `vague_praise`**

> Comment from a generic profile ("AI Enthusiast | Growth"): "Insightful post! 🔥"
> Action: react, no reply. Log `vague_praise`, `reply_status=none`. Do not reply to vague praise with vague thanks — it fills the thread with nothing and pushes real comments down.

> Comment from a credible practitioner ("Research Scientist, robotics"): "Well said."
> Good reply (one sentence, brings a new specific, opens a door):
> "Thanks — the part I'm least sure about is whether the same retry pattern shows up in embodied stacks, where a retry costs a physical action. If you've measured that, I'd read it."

### No-reply worked case

> Comment: "Typical armchair take from someone who's never shipped anything. Must be nice to critique from the sidelines."

Action: no reply. Classify `hostile`, `reply_status=none`. Log it. Do not defend the user's credentials in a comment thread — it converts a one-line jab into a visible fight. If the user wants it gone, recommend hide/delete (their post, their call).

If the same comment had said "...never shipped anything — the P99 you quoted is from a single-tenant test, not production", reclassify as `disagree_evidence` and answer only the P99 claim, once.

---

## 4. The correction ladder

Corrections are a trust asset. Archetype 8 (**The Correction**) exists because publicly fixing your own number is the single most credibility-positive thing this desk does. Treat a correction as content, not as a humiliation. Do not delete-and-pretend, do not bury it, do not litigate it.

First, verify the correction yourself against a Tier 0/1 source (`references/linkedin/research-protocol.md`). A confident wrong correction from a commenter is common. If they are wrong, classify `disagree_evidence` instead and answer with the source.

Once verified, pick the rung by severity. The `severity` and `remedy` values below are the exact values stored in `../../data/linkedin/corrections.jsonl`.

| Rung | `severity` | Trigger | `remedy` | Action |
|---|---|---|---|---|
| a | `minor` | Imprecise wording, wrong version label, a date off by days, a name misspelled, an over-broad "always". The conclusion is unaffected. | `thread_reply` | Reply in the thread naming the fix. Do not edit the post. One sentence. |
| b | `number` | A quantitative claim is wrong or stale: price, latency, context length, benchmark score, count. The conclusion may shift in magnitude but not direction. | `thread_reply` | Reply in the thread naming the old and the new number (`state-schema.md` 8a), within 24 h of learning; reply to whoever flagged it in the same thread. Edit the post body only to insert the corrected number, and only with a visible "Correction:" note — never silently (§8). |
| c | `thesis` | The central argument is wrong: the mechanism doesn't work how you said, the alternative doesn't win, the fine print you cited doesn't say that. | `new_post` | Write a new post, archetype 8, that links back to the original and states what changed your mind. Also pin a comment on the original pointing to it. Do not delete the original — the trail is the point. The new post runs the full Gate 1–4 sequence like any other post. |
| d | `harmful` | The error is defamatory, misattributes work to the wrong person or team, exposes something that should not be public, or breaches Gate 5. | `delete` | Ask the user to approve deleting the post at once, in the same message that reports the error and why it is harmful. Deleting cannot be undone, so it is their decision (`state-schema.md` 8a, Gate 4). Delete only after their yes, and log it with `add-correction --remedy delete --approved` (the tool refuses a delete without `--approved`). Then draft the correction post and take it through Gate 4 as normal. |

Escalation and de-escalation rules:
- When two rungs both seem to fit, take the **higher** one.
- Never de-escalate after the fact. If you replied in-thread and then realize it is a `thesis` error, escalate to `new_post`; the earlier reply stays.
- No rung acts before the user approves. `harmful` is the most urgent: ask for the delete approval in the first message, not after drafting the correction.
- A correction to a correction is still logged as a new row.
- If more than one commenter flagged the same error, correct once, publicly, and reply to the first flagger.

Log every correction, including the `minor` ones:

```bash
python tools/linkedin/state.py add-correction \
  --slug 2026-07-24-agent-retry-cost \
  --severity number \
  --remedy thread_reply \
  --wrong "input priced at \$0.27 per million tokens" \
  --correct "input priced at \$0.18 per million tokens as of 2026-07-20" \
  --source-url "https://example.com/api/release-notes#2026-07-20" \
  --raised-by "maintainer, project X" \
  --notes "widens input gap to 16x; weakens the closing 'not worth switching' line"
```

Every `thesis` and `harmful` row must also produce an `../../data/linkedin/ideas.jsonl` entry with `archetype=8` so the correction post cannot be forgotten. The monthly retro (`references/linkedin/review-cadence.md` §3) reads `corrections.jsonl` and reports corrections issued and unclosed.

---

## 5. Approval — Gate 4 applies per reply

**Every outbound reply is shown to the user, verbatim, before it is posted.** A prior approval of the post does not cover its replies. Approval covers one reply, once. An edited reply needs re-approval of the edited text.

Also true for: reactions on other people's comments, hiding or deleting a comment, deleting a post (`harmful` included, §4d), pinning a comment, and any DM.

Present the whole sweep as one batch so the user can approve in a single pass:

```
Sweep: 2026-07-24-agent-retry-cost — T+24h — 9 comments, 4 proposed replies

Metrics: 14,200 impressions / 118 reactions / 9 comments / 6 reposts
Credible-practitioner comments: 4 of 9

[1] correction_valid — Dana R. (Maintainer, project X)
    THEIR COMMENT:
    "The pricing you quoted was replaced on 2026-07-20. Input is $0.18 now."
    VERIFIED: yes — API release notes, 2026-07-20.
    PROPOSED REPLY (223 chars):
    "You're right, and thanks — input went from $0.27 to $0.18 per million
    tokens on 2026-07-20. That widens the input gap to 16x, which strengthens
    the input-heavy argument and weakens the 'not worth switching' line at the end."
    ALSO: this reply is the correction (it names the old and the new number),
    logged as severity=number remedy=thread_reply.

[2] disagree_evidence — Sam O. (Staff Engineer, serving infra)
    THEIR COMMENT: "..."
    PROPOSED REPLY (312 chars): "..."

[3] source_request — Priya N. (ML Engineer)
    THEIR COMMENT: "Source on the retry median?"
    PROPOSED REPLY (96 chars): "..."

[4] agree_adds — Chen W. (SRE)
    THEIR COMMENT: "..."
    PROPOSED REPLY (140 chars): "..."

NO REPLY PROPOSED (5): 2 vague_praise (react only), 1 promo_spam (suggest
delete), 1 hostile (suggest ignore), 1 agree_adds with nothing new to add.

NEW LEAD: Chen's point about cold-start cost on scale-to-zero endpoints is a
post. Queue to ideas.jsonl as archetype 6?

Approve all / approve by number (e.g. "1,3,4") / edit any / skip any?
```

Rules:
- Default to **no** action on anything the user did not name. Silence is not approval.
- If the user edits a reply, post their text exactly. Do not "improve" it.
- Post approved replies in the order approved, paced (Gate 6).
- If a browser tool is unavailable, output the approved reply text in a copy-paste block and log it with `reply_status=drafted` (omit `--reply-approved`).

---

## 6. What to log

Every comment gets a row in `../../data/linkedin/engagement.jsonl`, including the ones you did not reply to. The no-reply rows are what make the monthly hit/miss analysis honest.

Fields:

| Field | Value |
|---|---|
| `post_slug` | Slug from `../../data/linkedin/posts.jsonl`. |
| `sweep_stage` | `t+90m` \| `t+24h` \| `t+7d` \| `t+30d`. |
| `commenter` | Display name as shown. |
| `commenter_context` | Their LinkedIn headline, verbatim — this is how credibility gets judged later. |
| `comment_class` | One of the 8 ids in §2. |
| `comment_text` | Verbatim, trimmed to 500 chars. |
| `credible` | `yes` \| `no` \| `unknown` per §7. Not written by `state.py`: kept in `notes` as `credible=yes\|no\|unknown`. |
| `reply_status` | `none` \| `drafted` \| `sent` (set by `state.py`). |
| `reply_text` | Exact text posted, or empty. |
| `observed_at` | UTC timestamp of the sweep action, e.g. `2026-07-27T21:05:00Z` (`--observed-at`, default now). |
| `lead` | One-line description of a post idea this comment surfaced, or empty. Not written by `state.py`: kept in `notes` as `lead: …`, or logged with `add-idea --via engagement`. |
| `notes` | Classification ambiguity, whether it escalated, anything a future retro needs. |

```bash
python tools/linkedin/state.py add-engagement \
  --slug 2026-07-24-agent-retry-cost \
  --sweep-stage t+24h \
  --commenter "Sam O." \
  --commenter-context "Staff Engineer, model serving" \
  --class disagree_evidence \
  --comment-text "The 3x cost figure ignores tool-result caching; docs claim 60%+ hit rates." \
  --action reply \
  --reply-text "Fair — I should have said the 3x assumes cache misses..." \
  --reply-approved \
  --notes "credible=yes; lead: cache hit rate on the benchmark's own prompt distribution is unpublished; conceded magnitude, held direction; one exchange"
```

`state.py` stores the headline as `commenter_context`, and has no `credible`, `replied` or `lead` fields: put them in `--notes` as shown. Pass `--reply-approved` only once Luis approved that reply and it was posted; without it the reply is stored as `drafted`. Run `python tools/linkedin/state.py validate` after any hand-edit.

### A good comment is the next post

The highest-value output of Mode D is usually not the reply — it is the lead. When a comment contains an unanswered specific question, a contradicting data point, or a production detail you did not have, queue it:

```bash
python tools/linkedin/state.py add-idea \
  --slug 2026-07-25-cache-hit-rate-real-prompts \
  --subject "prompt cache hit rates" \
  --url "https://example.com/docs/caching" \
  --thesis "Vendor cache-hit claims do not hold on real prompt distributions." \
  --archetype 1 \
  --via engagement \
  --notes "surfaced by Sam O. on 2026-07-24 post; vendor claims 60%+, benchmark distribution unpublished" \
  --score-specific 4 --score-freshness 4 --score-authority 3 \
  --score-durability 4 --score-relevance 5 --score-effort 3
```

Set `--via engagement` (stored as `discovered_via`) so the weekly retro can report what fraction of the backlog came from readers. A backlog fed by comments is a beat that is working.

---

## 7. Metrics to capture

Record what LinkedIn actually shows the author. Field names and UI locations change; if a number is not visible, log it as `null`, never estimate one.

| Metric | Where | Note |
|---|---|---|
| Impressions | Post analytics on the post itself | Sometimes labelled "members reached" or shown as both. Log whichever is shown and which label you used. |
| Reactions | Post face | Total; break out only if trivially visible. |
| Comments | Post face | Count top-level plus replies separately if shown. Your own replies do not count. |
| Reposts | Post face | Note quote-reposts separately — a quote-repost carries an argument. |
| Profile views | Creator/analytics dashboard | Attribute loosely; it is a 7-day trailing figure at best. |
| Follower delta | Follower count now minus at publish | Log it as `followers_delta` with `update-metrics --followers-delta`. |
| Top demographics | Post analytics, if present | Job titles / companies / seniority of viewers (no field: put them in the `notes` of the `metrics_observation`). The single most useful quantitative field for this desk, when available. |

Qualitative, and it is the point:

| Metric | How to compute |
|---|---|
| `credible_comment_count` | Comments where `credible=yes`. |
| `credible_ratio` | `credible_comment_count` / total comments. |
| Who commented | The list of `commenter_context` values. Read them; do not just count them. |
| Substantive ratio | Comments in classes 1–4 and 8 as a share of all comments. |

### Credibility test (deterministic)

Set `credible=yes` if **either** holds:
1. The headline or profile shows a role that builds, operates, or researches on this beat — engineer, researcher, maintainer, SRE, technical founder, hardware/robotics practitioner, academic in the field; **or**
2. The comment itself contains a checkable specific: a number with units, a version, a doc/section reference, a repo, or a first-hand production detail.

Set `credible=no` for content-free profiles ("AI Enthusiast", "Growth", "Thought Leader"), recruiters and vendors pitching, and comments with no specifics. Set `unknown` when the headline is genuinely unreadable (non-English, blank, ambiguous consultant title) and the comment has no specific. Do not guess upward.

### The desk success metric

> **Comment quality from credible practitioners beats raw impressions.** Ten thousand impressions with zero substantive comments is a failed post. Nine hundred impressions with three engineers arguing about your number, one of them a maintainer of the thing you wrote about, is the target outcome.

Consequences, applied literally:
- Rank posts in the retro by `credible_comment_count`, then `credible_ratio`, then impressions. In that order.
- Never change the voice to chase impressions. The archetypes and hooks that maximize reach on LinkedIn are the ones on the ban list in `references/linkedin/voice.md` §4.
- Impressions are logged for drift detection only (e.g. "the algorithm stopped showing link-less posts"), never as a target. See `references/linkedin/review-cadence.md` §3 for the explicit over-fitting warning.

---

## 8. Anti-patterns

Each of these is a hard "do not", not a preference.

| Anti-pattern | Why | Instead |
|---|---|---|
| **Reply-farming** — replying to every comment to inflate the count, or splitting one reply into three | Fake engagement (Gate 6). Readers see a thread of filler and stop reading the real exchange. | Reply where §2 says to. Leave the rest. |
| **Vague praise for vague praise** — "Thanks so much!" under "Great post!" | Two content-free comments pushing the substantive ones down. | React. Move on. |
| **Arguing with trolls** | Unwinnable, visible, and it makes the hostile comment the most-read thing on the post. | No reply. Answer a buried technical claim once, if there is one. |
| **DM funnels** — "DM me and I'll send it", "let's take this offline" as a default | Reads as lead-gen; withholds the answer you already have. | Answer in public. DM only if the user chooses it, after two exchanges. |
| **Silently editing a post to hide an error** | Destroys the thing this desk sells. | Run §4. Corrections are disclosed, in-thread or as a pinned comment, and logged. |
| **Third exchange with the same person** | Nobody reads round three; it only signals need-to-win. | Two-exchange limit (§3). |
| **Replying as the user with claims the user cannot make** | Gate 5, and voice-profile limits. | Reply within `../../data/linkedin/voice-profile.md` authority, or say "I haven't run that". |
| **Mass-liking or commenting on strangers' posts to boost your own reach** | Gate 6. | Nothing. |
| **Deleting a critic's correct comment** | It stays screenshotted forever. | Concede (§4). |
| **Manufacturing a "the comments were amazing" follow-up post** | Reach-hunting disguised as gratitude. | A follow-up post needs its own thesis, brief, and gates. |

### What LinkedIn's edit actually does

Behavior as observed and subject to change without notice — verify in the UI before relying on it, and log what you saw:

- An edited post generally **keeps** its reactions, comments, and URL, and shows an "Edited" marker.
- The edit marker does **not** show a diff, and **no** notification goes to people who already engaged. So an edit is invisible in practice to everyone who already read it.
- Edit history is not exposed to readers, which is exactly why a silent number-swap is dishonest even though it is technically permitted.
- Distribution effects of editing are unmeasurable from the author view; do not claim an edit "kills reach" or "doesn't". Treat it as unknown.

Therefore the rule: an edit may **carry** a correction, but it may never **be** the correction. There is always a visible disclosure — a thread reply, a pinned comment, or a new post — per §4.

---

## Handoff

- Aggregate view of everything logged here: `references/linkedin/review-cadence.md` (Mode E).
- Writing the follow-up or correction post: back to Mode B, `references/linkedin/research-protocol.md` then `references/linkedin/post-anatomy.md`.
- Posting replies through the browser: `references/linkedin/browser-ops.md`.
