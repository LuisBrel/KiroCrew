# State Schema

Canonical record formats, id conventions, and query commands for everything the desk remembers between sessions.

## When to use

Read this file when you need to write to, read from, or repair `../../data/linkedin/`. Every mode touches state:

| Mode | Reads | Writes |
|---|---|---|
| A. Discover | `voice-profile.md`, `posts.jsonl`, `saturation.md`, `ideas.jsonl` | `ideas.jsonl` |
| B. Build | `voice-profile.md`, `ideas.jsonl`, `posts.jsonl` | `briefs/<slug>.md`, `drafts/<slug>.md`, `drafts/<slug>.txt` |
| C. Publish | `drafts/<slug>.txt`, `briefs/<slug>.md` | `posts.jsonl`, `saturation.md` |
| D. Engage | `posts.jsonl`, `voice-profile.md` | `engagement.jsonl`, `corrections.jsonl`, `ideas.jsonl` |
| E. Review | all | `voice-profile.md`, `saturation.md` |

**Preconditions**

1. You are at the skill root (the ego-browser folder, which holds `SKILL.md`). All commands in this file are relative to it.
2. `python` resolves to Python 3.9+. No third-party packages are needed.
3. The state root exists (`python tools/linkedin/state.py where`). If it does not, run the init command in section 2 before anything else.

---

## 1. Directory tree

The state root is the Personal Crew app's `data/linkedin/` by default (`../../data/linkedin/` from the skill root), the one folder a KiroCrew app update keeps. If the user names another path, pass it as `--root` or set `LINKEDIN_DESK_STATE`, use it everywhere, and record the override in its `voice-profile.md`.

```
../../data/linkedin/
├── ideas.jsonl          idea backlog: pitched, chosen, rejected, expired, posted
├── posts.jsonl          published posts + metrics
├── engagement.jsonl     comments observed and replies sent
├── corrections.jsonl    things the desk got wrong, and the remedy
├── briefs/
│   └── <slug>.md        Gate 1 artifact, one per post (references/linkedin/templates/post-brief.md)
├── drafts/
│   └── <slug>.txt       plain text only, exactly what gets pasted into LinkedIn
├── voice-profile.md     user calibration: authority, employer limits, banned subjects
├── saturation.md        subject / company / hook-pattern cooldown tables
└── .gitignore           written by `state.py init`; ignores the whole directory
```

Nothing else belongs in `../../data/linkedin/`. No screenshots, no cookies, no session tokens, no exported CSVs.

---

## 2. Initialization

```bash
python tools/linkedin/state.py init
```

Creates, idempotently (existing files are never truncated):

| Path | Created as |
|---|---|
| `../../data/linkedin/` | directory |
| `../../data/linkedin/briefs/` | directory |
| `../../data/linkedin/drafts/` | directory |
| `../../data/linkedin/ideas.jsonl` | empty file (0 bytes) |
| `../../data/linkedin/posts.jsonl` | empty file |
| `../../data/linkedin/engagement.jsonl` | empty file |
| `../../data/linkedin/corrections.jsonl` | empty file |
| `../../data/linkedin/saturation.md` | seeded with the three empty tables from section 9 |
| `../../data/linkedin/.gitignore` | contains a bare `*` line under a comment header (see section 11) |

`../../data/linkedin/voice-profile.md` is created by `init` as an unfilled copy of `references/linkedin/templates/voice-profile.md`, and `init` never overwrites it. It is filled in after the user answers the five questions in that template. An unfilled profile is the signal that calibration has not happened, and calibration is a precondition for writing anything in the user's name.

To use a different location: `python tools/linkedin/state.py init --root <path>`. Every subsequent command accepts the same `--root` flag, or set `LINKEDIN_DESK_STATE` once.

---

## 3. Format rules (apply to all four `.jsonl` files)

`tools/linkedin/state.py` is the **canonical writer**. Prefer it. Hand-editing is allowed for typo fixes and for adding a record when the script is unavailable, but the invariants below are not optional — `python tools/linkedin/state.py validate` enforces them.

| # | Rule |
|---|---|
| 1 | **One JSON object per line.** No arrays at top level, no pretty-printing, no line continuations, no blank lines, no comments. A record must never span two lines. |
| 2 | **UTF-8, LF line endings, one trailing newline** at end of file. On Windows do not let an editor rewrite to CRLF. |
| 3 | **snake_case keys.** No spaces, no camelCase, no dots. |
| 4 | **Dates** are `YYYY-MM-DD`. **Timestamps** are `YYYY-MM-DDTHH:MM:SSZ` (UTC, seconds precision, literal `Z`). Never a local-time or offset form. |
| 5 | **Append-only.** New information is a new line at the end of the file. Never edit or delete a historical line, never reorder, never rewrite the file. |
| 6 | **Every record has `id`.** Ids are stable and never reused. Format in section 4. |
| 7 | **Update by new record.** A change is a new record with its own `id`: `set-status` appends an `idea_status_change`, `update-metrics` a `metrics_observation`. Never re-append an existing `id`: `validate` reports it as a duplicate. An idea's effective status is the last `idea_status_change` appended for it (file order). |
| 8 | **Corrections are records, not edits.** A factual error in a published post produces a new line in `corrections.jsonl` that references the original `post_slug`. The original `posts.jsonl` line stays exactly as it was. |
| 9 | **Unknown values are omitted, not guessed.** Omit the key, or use `null`. Never `""`, `0`, `"N/A"`, or `"TBD"` as a placeholder for a number. |
| 10 | **Optional keys may be added** by a future version; readers must ignore keys they do not recognize rather than failing. |

### Appending with the script

There is no generic `append` command. Each record type has its own subcommand,
which validates the fields before it writes:

```bash
python tools/linkedin/state.py add-idea --help        # ideas.jsonl
python tools/linkedin/state.py add-post --help        # posts.jsonl (refuses without --approved)
python tools/linkedin/state.py add-engagement --help  # engagement.jsonl
python tools/linkedin/state.py add-correction --help  # corrections.jsonl
python tools/linkedin/state.py set-status --help      # an idea's status change
python tools/linkedin/state.py update-metrics --help  # a post's numbers at a sweep stage
```

Each `add-*` subcommand fills `id` and `created_at` (or `published_at`/`observed_at`/`detected_at` as appropriate) if you omit them, validates required fields, refuses the write with exit code 2, and prints `ADDED <type> <id>`. Records are written with sorted keys. Never `>>` into a `.jsonl` file if the script is available.

---

## 4. Id and slug conventions

| Kind | Format | Example |
|---|---|---|
| Idea id | `idea_YYYY-MM-DD_NNNN` | `idea_2026-07-27_0003` |
| Idea status change id | `ideachg_YYYY-MM-DD_NNNN` | `ideachg_2026-07-27_0001` |
| Post id | `post_<slug>` | `post_2026-07-27-vllm-prefix-cache-math` |
| Metrics observation id | `metrics_<slug>_NNN` | `metrics_2026-07-27-vllm-prefix-cache-math_001` |
| Engagement id | `eng_YYYY-MM-DD_NNNN` | `eng_2026-07-27_0011` |
| Correction id | `corr_YYYY-MM-DD_NNNN` | `corr_2026-07-29_0001` |
| Claim ledger id | `C<n>`, scoped to one brief | `C4` |
| Slug | `YYYY-MM-DD-<kebab-subject>` | `2026-07-27-vllm-prefix-cache-math` |

- `NNNN` is a zero-padded counter that restarts at `0001` each day, per id prefix (`metrics_` ids use a 3-digit counter per slug).
- Slug charset is `[a-z0-9-]` only, 2–61 characters, not starting with a hyphen. The date in the slug is the date the brief was started, and it never changes afterward — not even if publishing slips a week.
- One slug maps to exactly one brief, one draft, and one `posts.jsonl` record. `slug` is the join key used by `engagement.jsonl` and `corrections.jsonl` (as `post_slug`).

---

## 5. `ideas.jsonl`

One record per idea pitched in Mode A (or volunteered by the user). The backlog.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| `id` | string | yes | `idea_YYYY-MM-DD_NNNN` | `"idea_2026-07-27_0003"` |
| `type` | string | yes | Always `"idea"` | `"idea"` |
| `slug` | string | yes | Section 4 slug the brief and draft will use | `"2026-07-27-vllm-prefix-cache-math"` |
| `created_date` | date | no | Date the idea was pitched (`created_at` holds the timestamp) | `"2026-07-27"` |
| `created_at` | timestamp | yes | When `add-idea` wrote it | `"2026-07-27T09:00:00Z"` |
| `discovered_via` | string | no | Where it was found (`--via`); suggested values below | `"vendor_docs"` |
| `url` | string | yes | The single best primary URL. Must be openable; no search-result pages | `"https://docs.example.com/inference/pricing"` |
| `source_tier` | integer 0–3 | no | Tier of that source (`--source-tier`) | `0` |
| `subject` | string | yes | The thing itself, 2–6 words, reused verbatim in `saturation.md` | `"vLLM prefix caching"` |
| `subject_key`, `company_key` | string | no | The normalized keys the saturation checks match on | `"vllm-prefix-caching"` |
| `company` | string | no | Lead org, or `null` for community/academic work | `"Red Hat"` |
| `thesis` | string | yes | The post's finding in one sentence, under 200 chars, contains the specific | `"Prefix-cache hit rate in their own benchmark is 0.71; at batch 1 it is 0.12."` |
| `archetype` | integer 1–8 | no | references/linkedin/desk.md archetype number (`archetype_name` beside it) | `1` |
| `scores` | object | yes | The 6 rubric dimensions, each integer 0–5. Keys exactly: `specific`, `freshness`, `authority`, `durability`, `relevance`, `effort` | `{"specific":5,...}` |
| `weighted_score` | integer | yes | Computed per section 5b; 0–60 | `48` |
| `score_verdict` | enum | yes | `lead_pitch` / `pitchable` / `do_not_pitch` / `auto_reject`; `auto_reject_reasons` lists why | `"lead_pitch"` |
| `rubric_weights` | object | yes | The weights the score used | `{"specific":3,...}` |
| `status` | enum | yes | Always `pitched` on the idea line; later statuses (`chosen` / `rejected` / `expired` / `posted`) are `idea_status_change` records | `"pitched"` |
| `reason` | string | on status change | On the `idea_status_change` record, from `set-status --reason`; required for every change | `"authority: user has never served this at scale"` |
| `expires` | date | yes | After this date the idea is stale; see 5c | `"2026-08-10"` |
| `counter_source`, `tags` | string, array | no | The best counter-source; free tags | `["inference"]` |
| `notes` | string | no | Anything a future session needs: dead ends, better angle, who asked | `"Counter-source: maintainer issue #4412"` |

The link from an idea to its post is the post's `idea_id`, plus the `posted` status change whose `reason` reads `published as post_<slug>`.

### 5a. Suggested `discovered_via` values (`state.py` does not validate them)

`arxiv` · `hf_papers` · `hf_model_card` · `github_trending` · `github_release` · `github_issue` · `vendor_blog` · `vendor_docs` · `pricing_page` · `changelog` · `license_file` · `benchmark_leaderboard` · `standards_body` · `sec_filing` · `conference_proceedings` · `user_request` · `reader_comment` · `other`

> Cross-file assumption: `references/linkedin/discovery.md` owns this list. If it differs, discovery.md wins and this table gets updated.

### 5b. Scoring and the weighted total

Each dimension is an integer 0–5. `effort` is scored **inverse** — cheap is high.

| Dimension | 0 means | 5 means | Weight |
|---|---|---|---|
| `specific` | no checkable number/quote/clause exists | multiple verifiable numbers in a Tier 0 source | 3 |
| `freshness` | over a year old, already chewed over | published or changed in the last 7 days | 3 |
| `authority` | outside the user's stated authority entirely | first-hand tier in `voice-profile.md` | 2 |
| `durability` | meaningless in 3 months | still true and useful in a year | 1 |
| `relevance` | off-beat for this desk | dead centre of the beat and the target audience | 2 |
| `effort` | over 4 hours of research | under 30 minutes | 1 |

```
weighted_score = 3*specific + 3*freshness + 2*authority + 2*relevance + 1*durability + 1*effort
```

Range 0–60. Decision thresholds:

| Weighted score | Action |
|---|---|
| 45–60 | Pitch it; lead the ranked list |
| 36–44 | Pitch it below the leaders |
| 0–35 | Do not pitch; `set-status` it to `rejected` with a `reason` |

Hard overrides, applied before the thresholds:

- `specific <= 2` → reject regardless of total (violates voice.md Law 1).
- `authority <= 1` → reject regardless of total (voice.md section 8).
- `freshness <= 1` → reject regardless of total (announcement-restatement).
- Fails a `saturation-check` cooldown (section 9a) → reject with a `reason` naming the cooldown.

> Cross-file assumption: `references/linkedin/discovery.md` owns the weights and thresholds above.

### 5c. `expires` default

`expires = created_date + 21 days` (the backlog expiry in `references/linkedin/discovery.md`; `IDEA_TTL_DAYS` in `tools/linkedin/state.py`) for every archetype. On expiry, `expire-ideas` appends an `idea_status_change` with `status: "expired"`.

Do not confuse this with the 14-day **subject cooldown** in section 9a. Idea expiry retires a stale pitch from the backlog; the subject cooldown stops you posting about the same thing twice in a fortnight.

### 5d. Complete example lines

```json
{"archetype": 1, "archetype_name": "The Missing Number", "auto_reject_reasons": [], "company": null, "company_key": null, "counter_source": null, "created_at": "2026-07-27T09:00:00Z", "created_date": "2026-07-27", "discovered_via": "vendor_docs", "expires": "2026-08-17", "id": "idea_2026-07-27_0003", "notes": "Counter-source candidate: issue #4412, maintainer explains the batch-1 case is intentional.", "rubric_weights": {"authority": 2, "durability": 1, "effort": 1, "freshness": 3, "relevance": 2, "specific": 3}, "score_verdict": "lead_pitch", "scores": {"authority": 5, "durability": 4, "effort": 4, "freshness": 4, "relevance": 5, "specific": 5}, "slug": "2026-07-27-vllm-prefix-cache-math", "source_tier": 0, "status": "pitched", "subject": "vLLM prefix caching", "subject_key": "vllm-prefix-caching", "thesis": "Their own docs put the cache hit benefit at shared-prefix traffic only; single-tenant batch-1 traffic sees near zero.", "type": "idea", "url": "https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html", "weighted_score": 55}
{"created_at": "2026-07-27T14:02:00Z", "id": "ideachg_2026-07-27_0001", "idea_id": "idea_2026-07-27_0003", "previous_status": "pitched", "reason": "user picked it", "slug": "2026-07-27-vllm-prefix-cache-math", "status": "chosen", "type": "idea_status_change"}
{"created_at": "2026-07-27T18:40:00Z", "id": "ideachg_2026-07-27_0002", "idea_id": "idea_2026-07-27_0003", "reason": "published as post_2026-07-27-vllm-prefix-cache-math", "status": "posted", "type": "idea_status_change"}
```

The idea's effective status is the last `idea_status_change` appended for its id (`posted`); the idea line itself never changes.

---

## 6. `posts.jsonl`

One record per **published** post. Nothing is written here without Gate 4 approval (`add-post` refuses without `--approved`). Log it after publishing so `post_url` is known. Drafts that die live only as a brief plus a `rejected`/`expired` idea.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| `id` | string | yes | `post_<slug>` | `"post_2026-07-27-vllm-prefix-cache-math"` |
| `type` | string | yes | Always `"post"` | `"post"` |
| `slug` | string | yes | Section 4 slug; the join key | `"2026-07-27-vllm-prefix-cache-math"` |
| `idea_id` | string | no | Originating idea, if any | `"idea_2026-07-27_0003"` |
| `url` | string | yes | The primary source the post is about | `"https://docs.vllm.ai/..."` |
| `status` | enum | no | `published` / `scheduled` / `deleted` | `"published"` |
| `published_at` | timestamp | yes | When it went live (`--published-at`, default now) | `"2026-07-27T18:32:00Z"` |
| `created_at` | timestamp | yes | When `add-post` wrote it | `"2026-07-27T18:35:00Z"` |
| `post_url` | string | no | Permalink to the post | `"https://www.linkedin.com/feed/update/urn:li:activity:7350000000000000000/"` |
| `archetype` | integer 1–8 | yes | The archetype actually used, not the candidate (`archetype_name` beside it) | `1` |
| `subject` | string | yes | Matches the `ideas.jsonl` subject verbatim | `"vLLM prefix caching"` |
| `company` | string | no | Lead org or `null` (`subject_key` and `company_key` beside them) | `null` |
| `thesis` | string | yes | The one-sentence thesis from the brief, verbatim | `"The prefix-cache win is a traffic-shape win, not a throughput win."` |
| `char_count` | integer | no | `len()` of the draft text `add-post` read (`--draft`, default `drafts/<slug>.txt`), else `--char-count` | `1284` |
| `hook`, `line_count` | string, integer | no | The draft's first non-blank line and its line count | `14` |
| `hashtags` | array of strings | yes | 0–3, with the `#` | `["#LLMInference","#vLLM"]` |
| `first_comment` | string | no | The first-comment text or plan (`--first-comment`) | `"Source: https://docs.vllm.ai/... (retrieved 2026-07-27)"` |
| `brief_path` | string | no | Absolute path under the state root, or null | `"<state root>/briefs/2026-07-27-vllm-prefix-cache-math.md"` |
| `draft_path` | string | no | Absolute path of the draft `add-post` read, or null | `"<state root>/drafts/2026-07-27-vllm-prefix-cache-math.txt"` |
| `linter_exit_code` | integer | no | `lint_post.py` exit code; must be `0` (`add-post` refuses any other value) — Gate 3 forbids publishing otherwise | `0` |
| `approved` | boolean | yes | Gate 4. Always `true`; `add-post` refuses without `--approved`. `approved_by` and `approved_at` sit beside it. Never set without an actual user approval in the transcript | `true` |
| `sources` | array of strings | no | Source URLs used in the brief (`--source`, repeatable) | see example |
| `hook_pattern` | enum | yes | Controlled vocabulary in section 9b; drives hook rotation | `"arithmetic_result"` |
| `notes` | string | no | Publish-time oddities, fold behaviour, edits the user made at Gate 4 | `"User cut the last line; kept the number."` |

Metrics are separate `metrics_observation` lines in `posts.jsonl` (`update-metrics`): `post_slug`, `stage`, `observed_at`, `impressions`, `reactions`, `comments`, `reposts`, `profile_views`, `followers_delta`, `link_clicks`, `notes`, `created_at`.

### 6a. Complete example lines

```json
{"approved": true, "approved_at": "2026-07-27T18:35:00Z", "approved_by": "user", "archetype": 1, "archetype_name": "The Missing Number", "brief_path": "<state root>/briefs/2026-07-27-vllm-prefix-cache-math.md", "char_count": 1284, "company": null, "company_key": null, "created_at": "2026-07-27T18:35:00Z", "draft_path": "<state root>/drafts/2026-07-27-vllm-prefix-cache-math.txt", "first_comment": "Source: https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html (retrieved 2026-07-27)", "hashtags": ["#LLMInference", "#vLLM"], "hook": "<first non-blank line of the draft>", "hook_pattern": "arithmetic_result", "id": "post_2026-07-27-vllm-prefix-cache-math", "idea_id": "idea_2026-07-27_0003", "line_count": 14, "linter_exit_code": 0, "notes": "User cut the closing question, kept the arithmetic.", "post_url": "https://www.linkedin.com/feed/update/urn:li:activity:7350000000000000000/", "published_at": "2026-07-27T18:32:00Z", "slug": "2026-07-27-vllm-prefix-cache-math", "sources": ["https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html", "https://github.com/vllm-project/vllm/issues/4412"], "status": "published", "subject": "vLLM prefix caching", "subject_key": "vllm-prefix-caching", "thesis": "The prefix-cache win is a traffic-shape win, not a throughput win.", "type": "post", "url": "https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html"}
{"comments": 19, "created_at": "2026-07-28T18:41:00Z", "followers_delta": null, "id": "metrics_2026-07-27-vllm-prefix-cache-math_001", "impressions": 4120, "link_clicks": null, "notes": null, "observed_at": "2026-07-28T18:40:00Z", "post_slug": "2026-07-27-vllm-prefix-cache-math", "profile_views": null, "reactions": 88, "reposts": 4, "stage": "t+24h", "type": "metrics_observation"}
```

Each sweep appends a new `metrics_observation`; nothing is replaced, and readers take the newest observation (or the max, for cumulative counters). Omit a counter you could not read. History is preserved by the earlier lines.

---

## 7. `engagement.jsonl`

One record per comment observed. If you reply, the reply goes on the comment's record (`--reply-text`). Recording it as sent after approval is a new `add-engagement` record with `--reply-approved`.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| `id` | string | yes | `eng_YYYY-MM-DD_NNNN` | `"eng_2026-07-27_0004"` |
| `type` | string | yes | Always `"engagement"` | `"engagement"` |
| `post_slug` | string | yes | Which post; joins to `posts.jsonl.slug` | `"2026-07-27-vllm-prefix-cache-math"` |
| `created_at` | timestamp | yes | When `add-engagement` wrote it | `"2026-07-27T20:05:00Z"` |
| `comment_url` | string | no | Permalink if available, else the LinkedIn comment urn, else `"<slug>#<n>"` as a last resort | `"urn:li:comment:(activity:735...,4)"` |
| `commenter` | string | no | As displayed. See the privacy note in section 11 | `"Dana Okafor"` |
| `commenter_context` | string | no | As displayed; used only to judge whether the comment is a lead | `"Platform eng, inference @ midsize SaaS"` |
| `comment_text` | string | yes | Verbatim, no paraphrase, no truncation under 500 chars | `"We saw 0.4 hit rate with per-user prefixes."` |
| `comment_class` | enum | yes | Exactly one of the 8 class ids in 7a (`comment_class_desc` and `comment_class_as_given` beside it) | `"agree_adds"` |
| `action` | enum | no | `reply` / `like` / `like_and_reply` / `ignore` / `hide` / `report` / `escalate`; default `reply` with a reply text, else `ignore` | `"reply"` |
| `reply_status` | enum | yes | `none` / `drafted` / `sent`; `sent` only with `--reply-approved` (`replied_at` set then) | `"sent"` |
| `reply_text` | string | if replied | Verbatim text posted | `"That's a useful data point..."` |
| `reply_approved` | boolean | if replied | Gate 4 applies to replies too, individually. Must be `true` before posting | `true` |
| `observed_at` | timestamp | yes | When the desk read it, not when it was written | `"2026-07-27T20:05:00Z"` |
| `sweep_stage` | enum | yes | `t+90m` / `t+24h` / `t+7d` / `t+30d` | `"t+90m"` |
| `raised_correction` | boolean | no | `true` when the comment surfaced a factual error (`--raised-correction`); the correction record carries `engagement_id` | `false` |
| `notes` | string | no | Why no reply, tone judgement, escalation; `credible=yes\|no\|unknown` and `lead: …` go here (not written by `state.py`) | `"No reply: hostile, ignored per engagement.md."` |

A follow-up idea from a comment carries `discovered_via: engagement`; there is no field on the engagement record for it.

### 7a. `comment_class` values (snake_case, exactly 8)

| Class id | Means |
|---|---|
| `agree_adds` | Agrees and adds evidence, a number, or an extension |
| `disagree_evidence` | Disagrees on substance, with a reason or a source |
| `correction_valid` | Points out a factual error in the post — always triage first |
| `real_question` | Asks for clarification, method, or how to apply it |
| `source_request` | "Link?", "source for that number?" — deliver the URL and the location in it |
| `vague_praise` | "Great post", emoji only, generic agreement |
| `promo_spam` | Pitch, link drop, DM bait, bot, engagement pod |
| `hostile` | Personal attack or bad faith |

> Cross-file assumption: `references/linkedin/engagement.md` owns these 8 class ids, the reply-or-ignore rules per class, and the sweep schedule. If it differs, engagement.md wins.

### 7b. Complete example lines

```json
{"action": "ignore", "comment_class": "agree_adds", "comment_class_as_given": null, "comment_class_desc": "Agrees or extends AND brings a fact you did not have.", "comment_text": "We measured 0.4 hit rate with per-user prefixes, not 0.12. Depends heavily on prompt template reuse.", "comment_url": "urn:li:comment:(activity:7350000000000000000,4)", "commenter": "Dana Okafor", "commenter_context": "Platform engineer, inference", "created_at": "2026-07-27T20:05:00Z", "id": "eng_2026-07-27_0004", "notes": "credible=yes", "observed_at": "2026-07-27T20:05:00Z", "post_slug": "2026-07-27-vllm-prefix-cache-math", "raised_correction": false, "replied_at": null, "reply_approved": false, "reply_status": "none", "reply_text": null, "sweep_stage": "t+90m", "type": "engagement"}
{"action": "reply", "comment_class": "agree_adds", "comment_class_as_given": null, "comment_class_desc": "Agrees or extends AND brings a fact you did not have.", "comment_text": "We measured 0.4 hit rate with per-user prefixes, not 0.12. Depends heavily on prompt template reuse.", "comment_url": "urn:li:comment:(activity:7350000000000000000,4)", "commenter": "Dana Okafor", "commenter_context": "Platform engineer, inference", "created_at": "2026-07-27T20:31:00Z", "id": "eng_2026-07-27_0005", "notes": "credible=yes; lead: per-user prefix reuse rate", "observed_at": "2026-07-27T20:31:00Z", "post_slug": "2026-07-27-vllm-prefix-cache-math", "raised_correction": false, "replied_at": "2026-07-27T20:31:00Z", "reply_approved": true, "reply_status": "sent", "reply_text": "0.4 with per-user prefixes is a useful data point - my 0.12 came from their batch-1 microbenchmark, which has no template reuse at all. If your templates are shared across users, your number is the one that matters.", "sweep_stage": "t+90m", "type": "engagement"}
```

---

## 8. `corrections.jsonl`

One record per factual error in a published post. This file is the reason archetype 8 (The Correction) has material. Write the record **before** posting the remedy, so the remedy text and the record cannot drift.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| `id` | string | yes | `corr_YYYY-MM-DD_NNNN` | `"corr_2026-07-28_0001"` |
| `type` | string | yes | Always `"correction"` | `"correction"` |
| `created_at` | timestamp | yes | When `add-correction` wrote it | `"2026-07-28T09:00:00Z"` |
| `post_slug` | string | no | The post that was wrong (omit for a correction not about a logged post) | `"2026-07-27-vllm-prefix-cache-math"` |
| `severity` | enum | yes | `minor` / `number` / `thesis` / `harmful` — see 8a | `"number"` |
| `what_was_wrong` | string | yes | Quote the wrong text, then state the error | `"Post said hit rate 0.12; the 0.12 figure is v0.4.2, not current."` |
| `correct_version` | string | yes | The corrected statement, publishable as written | `"On v0.9 the batch-1 hit rate is 0.18 (docs, retrieved 2026-07-28)."` |
| `remedy` | enum | yes | `thread_reply` / `first_comment` / `new_post` / `delete` — see 8a | `"thread_reply"` |
| `approved` | boolean | no | `true` when the user approved the remedy (`--approved`); `add-correction --remedy delete` refuses without it | `false` |
| `approved_by` | string | no | Who approved (`--approved-by`) | `"user"` |
| `raised_by` | string | no | Who caught it (`--raised-by`); an `eng_…` id goes in `engagement_id` | `"self"` |
| `engagement_id` | string | no | The comment that raised it | `"eng_2026-07-27_0004"` |
| `detected_at` | timestamp | no | When it was found (`--detected-at`, default now) | `"2026-07-28T09:00:00Z"` |
| `remedied_at` | timestamp | no | When the remedy was posted (`--remedied-at`) | `"2026-07-28T09:12:00Z"` |
| `source_url`, `remedy_text` | string | no | The source that shows the right figure; the remedy as posted | `"https://docs.vllm.ai/..."` |
| `notes` | string | no | What process failure let it through; feeds Mode E. The follow-up post's slug and the remedy permalink go here (not written by `state.py`) | `"Ledger row C1 had no version pin. Add version to every doc citation."` |

### 8a. Severity → remedy

| `severity` | Definition | Required `remedy` | Deadline |
|---|---|---|---|
| `minor` | Typo, wrong date format, broken link. Thesis and numbers unaffected | `thread_reply` or `first_comment` | Next sweep |
| `number` | A published figure is wrong but the thesis survives | `thread_reply` naming the old and new number | Within 24h of learning |
| `thesis` | The central claim is wrong | `new_post` using archetype 8, plus a `thread_reply` pointing to it | Within 72h |
| `harmful` | Wrong in a way that could cost a reader money, security, or legal exposure; or it names a person unfairly | `delete`, then `new_post` | Immediately |

`delete` requires explicit user approval (Gate 4 covers publishing; deletion is also a user decision), at every severity including `harmful`: ask at once, delete only after the yes, and record it with `add-correction --remedy delete --approved` (the tool refuses a delete without `--approved`). Never silently edit a published post to hide an error — LinkedIn shows an edit marker and the quiet fix costs more trust than the correction.

---

## 9. `saturation.md`

Human-readable, three tables, seeded by `state.py init`, then maintained by hand (`posts.jsonl` is authoritative; the checks read it, not this file). It exists so the desk does not post about the same company four times in a fortnight with the same hook.

Exact format — `state.py init` seeds this file with these headers and no rows:

```markdown
# Saturation log

## 1. Subjects (14-day cooldown per subject)

| subject_key | last posted | post slug | cooldown clear on |
|---|---|---|---|

## 2. Companies (2 or more posts in a trailing 30 days = blocked)

| company_key | posts in last 30 days | most recent | slugs |
|---|---|---|---|

## 3. Hook patterns (last 5 posts)

| hook_pattern | count in last 5 | most recent slug |
|---|---|---|
```

The file has no `Last updated:` line. Rows are kept by hand, newest first, one per distinct value; match on `subject_key`/`company_key` (the normalized key `state.py` prints), not the raw string. A company's share of the last 8 posts is `saturation-check`'s `company concentration: N of the last 8 posts` line; it is not stored.

### 9a. Cooldown rules

Checked in Mode A before pitching and again in Mode B before drafting.

| Rule | Threshold | Override |
|---|---|---|
| Subject cooldown | Same `subject` within **14 days** → blocked | Allowed only for archetype 8 (`saturation-check --archetype 8`). Note the override in the brief. |
| Company cooldown | Same `company` within **14 days** → blocked | Allowed for archetype 8; if the company is incidental, run the check without `--company`. |
| Company 30-day count | **2 or more** posts on the same `company` in the trailing **30 days** → blocked | None. |
| Company concentration | More than **2** of the last **8** posts on one company → blocked | None. Find another company. |
| Hook pattern | Same `hook_pattern` in the last **5** posts → blocked | None. Rewrite the hook. |
| Archetype run | Same archetype 3 times in a row → blocked (references/linkedin/desk.md rotation rule) | None. |
| Archetype balance | None of archetype 7 or 8 in the last 3 posts → the next post must be 7 or 8 | None. |

Tie-breaker when two candidate ideas both pass: take the higher `weighted_score`; if equal, take the one whose `company` has the lower concentration in the last 8 posts; if still equal, take the lower `effort` (i.e. higher `effort` score).

### 9b. `hook_pattern` values (controlled vocabulary)

`number_first` · `arithmetic_result` · `price_comparison` · `quote_from_source` · `line_reference` · `license_clause` · `spec_contradiction` · `date_anchored_claim` · `personal_run_result` · `correction_admission` · `config_default`

Pick the single dominant pattern of the first two lines. `config_default` is the post-anatomy.md H4 opener (a shipped default setting); `state.py` never guesses it, so pass `--hook-pattern config_default`. If the hook fits none of these, add the value here **and** to `HOOK_PATTERNS` in `tools/linkedin/state.py` (`add-post` refuses anything else), and say so in the brief.

> Cross-file assumption: `references/linkedin/post-anatomy.md` and `references/linkedin/discovery.md` should reference this same list rather than inventing hook labels.

---

## 10. Common queries

Every check that another file in this skill requires has a command. Run them; do not eyeball the JSONL.

| Need | Command | Prints |
|---|---|---|
| Archetype rotation before choosing (references/linkedin/desk.md rotation rules) | `python tools/linkedin/state.py rotation-check` | Last 5 posts oldest-first, a `[PASS]`/`[FAIL]`/`[SKIP]` line per rule, a recommended next archetype, and `RESULT:`; exit 1 on FAIL |
| Subject / company / hook cooldown (section 9a) | `python tools/linkedin/state.py saturation-check --subject "vLLM prefix caching" --company "Red Hat" --hook-pattern arithmetic_result` | One `[PASS]`/`[FAIL]` line per rule (plus `[WARN]` lines) and `RESULT: PASS` or `RESULT: FAIL (<rules>)`; exit 1 on any FAIL |
| Posts needing an engagement sweep (Mode D) | `python tools/linkedin/state.py due-sweeps` | Rows of `slug, published_at, stage, window_opened, overdue_by, arch` for every opened stage with no engagement record and no metrics observation at that stage |
| Idea backlog (Mode A, Mode B) | `python tools/linkedin/state.py list ideas --status pitched --limit 20` | Table, oldest first: `id, status, score, slug, subject, expires` |
| One record | `python tools/linkedin/state.py list posts --slug 2026-07-27-vllm-prefix-cache-math --format json` | The matching records as JSON (there is no `get`; add `--metrics` for that post's `metrics_observation` records) |
| Retro numbers (Mode E) | `python tools/linkedin/state.py stats` (this month and all time; `stats` takes no date filter, use `list ... --since` for a window) | Posts this month and total, archetype distribution, top subjects and companies, ideas by status and mean `weighted_score`, corrections by severity, engagement records logged, average comments per post, comment-class counts |
| Integrity check (before any retro, after any hand-edit) | `python tools/linkedin/state.py validate` | Record count per type and every problem as `<file>:<line>: <message>`; exit 0 only if all four files are clean |
| Record metrics after a sweep | `python tools/linkedin/state.py update-metrics --slug <slug> --impressions 9640 --reactions 151 --comments 31 --reposts 9` | `ADDED metrics_observation <id>` and the post's observation history (`observed_at` defaults to now) |

Defaults worth knowing: `list` shows the newest last; `--limit` defaults to 20 (`0` = all); add `--format json` to `list` for machine-readable output; add `--root <path>` if the store is not at the app's `data/linkedin/`.

If a command exits non-zero, stop and fix the store before continuing the mode. A blocked `saturation-check` is a real answer, not an obstacle to route around.

---

## 11. Privacy and handling

- `../../data/linkedin/engagement.jsonl` contains **third-party personal data** — names, headlines, and comment text of people who commented on the user's posts. Treat the whole directory as private.
- `state.py init` writes `../../data/linkedin/.gitignore` containing `*` so the store is never committed. Do not remove it, do not add exceptions, do not commit `../../data/linkedin/` to any repo, public or private, without the user asking for exactly that.
- Store **no credentials, ever**: no LinkedIn password, no cookies, no session tokens, no API keys, no 2FA codes, no browser profile paths that contain them. If a browser harness needs auth, the user provides it interactively at the time of use (`references/linkedin/browser-ops.md`).
- Store **no employer-internal information** in briefs or notes. Gate 5 applies to `../../data/linkedin/` exactly as it applies to a published post: if a note would leak non-public employer, customer, or colleague information, do not write the note.
- Do not collect comment data at volume or from posts that are not the user's own (references/linkedin/desk.md Gate 6). Records exist to reply well and to run the retro, not to build a dataset about people.
- Keep only what a sweep needs: no profile URLs, no email addresses, no connection graphs, no scraped follower lists.
- If the user asks to reset, `python tools/linkedin/state.py validate` first, then let the user delete the directory themselves. Do not delete `../../data/linkedin/` on your own initiative.
