# Voice Profile — user calibration

The record of what the user can credibly claim, what they must never publish, and how blunt they want to sound.

## When to use

- **Read `../../data/linkedin/voice-profile.md` at the start of every mode (A, B, C, D, E).** It is not optional context; Gate 5 and the authority check in the brief both depend on it.
- If `../../data/linkedin/voice-profile.md` does not exist, ask the five questions in section 1 and create it **before writing anything in the user's name**. Do not draft, do not pitch with authority scores, do not publish.
- If it exists but is over 90 days old (`last_reviewed`), ask question 3 and question 4 again and update the revision log. Employers and off-limits topics change.

```bash
# does it exist?
ls ../../data/linkedin/voice-profile.md
# create it (after the user answers)
cp references/linkedin/templates/voice-profile.md ../../data/linkedin/voice-profile.md   # then replace every <...> slot
```

Delete this header block from the copy. Keep the section structure.

---

## 1. The five questions — ask verbatim

Ask all five in one message. Number them. Do not paraphrase, do not add a sixth, do not answer them yourself from context. If the user answers only some, ask the missing ones again before proceeding — a partial profile fails Gate 5.

```
Before I write anything under your name, five questions. Your answers become
../../data/linkedin/voice-profile.md and I read it at the start of every session.

1. What is your role, and what do you actually build or operate day to day?

2. What can you credibly claim first-hand ("I ran this", "I operate this"),
   versus what you only read about? Name a few subjects on each side.

3. Who is your employer, and what is off-limits? I will never publish non-public
   information about your employer, its customers, your colleagues, internal
   systems, unreleased products, or internal metrics - I want to know the
   boundary in your words, plus whether your posts need a "views my own" note.

4. Are there subjects, companies, or people you will not comment on publicly,
   and why? (Competitors, former employers, customers, anything legal.)

5. Who are you writing for, and what do you want them to think of you in a year?
```

Turn the answers into the fields below. Where an answer is vague ("I'm technical"), ask one follow-up rather than guessing — a wrong authority tier produces a post that gets the user challenged in public.

---

## 2. Identity

| Field | Value |
|---|---|
| name | <!-- as it appears on LinkedIn --> |
| role | <!-- from Q1 --> |
| what_they_build | <!-- from Q1, concrete: systems, stack, scale --> |
| years_in_field | <!-- optional, informs how much hedging reads as honest vs junior --> |
| linkedin_url | <!-- profile URL, used by browser-ops to confirm the right account is logged in --> |
| created | <!-- YYYY-MM-DD --> |
| last_reviewed | <!-- YYYY-MM-DD --> |

## 3. Authority tiers

From Q2. Every subject the desk posts about must land in one of these three lists. This is the lookup used by `post-brief.md` section 12 and by the `authority` score in `references/linkedin/state-schema.md` section 5b.

| Tier | Meaning | `authority` score | Claim allowed | Caveat required |
|---|---|---|---|---|
| `first_hand` | Operates or builds it; has run it in anger | 5 | "I ran this", "we measured", "in production we saw" | none |
| `adjacent` | Works one layer away; reads the code and the incidents but does not own it | 3-4 | "in systems next to this", "from the outside of the training loop" | one clause, optional |
| `outsider_read_only` | Has only read about it | 1-2 | "reading the paper only" | **yes, one explicit sentence in the post** (voice.md section 8) |

**first_hand subjects**
- <!-- e.g. LLM inference serving (vLLM, TGI), GPU capacity planning, RAG retrieval quality -->

**adjacent subjects**
- <!-- e.g. fine-tuning pipelines, agent frameworks, vector databases -->

**outsider_read_only subjects**
- <!-- e.g. frontier pretraining, robotics hardware, chip fabrication, AI policy -->

**Standard caveat line for `outsider_read_only`** (paste verbatim into the post; edit the subject noun only):

> <!-- e.g. "I don't run training jobs at this scale, so read this as an outsider's read of the paper, not operator experience." -->

Anything not on any list defaults to `outsider_read_only` until the user says otherwise. Do not promote a subject a tier because the research went well.

## 4. Employer and Gate 5 scope

From Q3. Gate 5 has no override (references/linkedin/desk.md).

| Field | Value |
|---|---|
| employer | <!-- --> |
| employer_public_name_ok | <!-- yes / no — may the post name the employer at all? --> |
| employer_disclosure_rule | <!-- one of: never_mention / mention_ok_no_disclaimer / mention_requires_disclaimer / disclaimer_on_every_post --> |
| disclosure_line | <!-- exact text if required, e.g. "Views my own." Placed on its own line before the hashtags. --> |
| off_limits_in_user_words | <!-- quote Q3's answer; it is the boundary the desk enforces --> |
| customers_nameable | <!-- yes / no / named-only-with-written-permission --> |
| colleagues_nameable | <!-- yes / no. Default no. --> |
| internal_sources_ban | Never source a claim from an internal network, wiki, ticket, code review, design doc, dashboard, or private channel. If the insight came from internal work, find a public source for the same point or drop the point. |
| pre_publication_review_required | <!-- yes / no — does the employer require comms/legal review before posting on this beat? If yes, the desk stops at Gate 4 and tells the user to route it. --> |

## 5. Banned and preferred subjects

From Q4 and Q5.

**Banned subjects and companies** — never pitched, never drafted, no exceptions without the user changing this file.

| subject or company | reason |
|---|---|
|  |  |

**Named individuals:** never a negative example, for anyone, regardless of this table (voice.md section 4d). Criticize work, artifacts, decisions, and companies' public choices.

**Preferred subjects** — bias discovery toward these.

| subject | why it fits |
|---|---|
|  |  |

**Handle-with-care** — allowed, but requires an explicit note in the brief before drafting.

| subject | required care |
|---|---|
|  |  |

## 6. Tone dials

1-5 each. These modulate voice.md; they never override it. No dial setting permits a banned word, an unsourced number, hype, or a missing steel-man.

| Dial | 1 | 5 | Setting | What the setting means for the draft |
|---|---|---|---|---|
| bluntness | states the finding and stops | names the decision as wrong in plain words | <!-- --> | <!-- --> |
| technical_depth | no code, no config names, mechanism in plain language | flags, file paths, line references, benchmark rows | <!-- --> | <!-- --> |
| personal | zero first person | "I ran it and got X" in most posts | <!-- --> | <!-- --> |

Mapping table the drafter applies:

| Dial | 1-2 | 3 | 4-5 |
|---|---|---|---|
| bluntness | Report the gap, let the number speak. No verdict sentence. | One verdict sentence, hedged ("I think the default is wrong"). | Verdict unhedged, still specific and never a dunk (the screenshot test in voice.md section 7 still applies). |
| technical_depth | Name the mechanism in prose only. No identifiers. | One config flag or version number per post. | Flags, file:line, appendix references, raw benchmark rows. |
| personal | Third person and the artifact only. | One first-person sentence, tied to a result. | First-person framing of the finding, plus "I was wrong" posts. |

## 7. Practicalities

| Field | Value |
|---|---|
| language | <!-- e.g. en-US. Posts are written in this locale's spelling. --> |
| second_language_posts | <!-- none / also posts in <lang>. If both, one language per post, never bilingual in one post. --> |
| cadence_target | <!-- e.g. 2 posts per week. Used by review-cadence.md; also the denominator for the archetype balance rule. --> |
| posting_days_times | <!-- e.g. Tue/Thu 08:00-10:00 local. Advisory only; the user still approves each publish. --> |
| hashtag_preference | <!-- one of: none / 1-2 specific / up to 3 specific. Hard cap 3 (voice.md section 5). --> |
| standing_hashtags | <!-- 0-2 tags reused across posts, e.g. #LLMInference. Still counts against the cap. --> |
| first_comment_link_policy | <!-- default: source URL in first comment, pointer line in the post. Alternative: in-body link, accepting the reach hit. --> |
| emoji | <!-- default: zero. Absolute max 1, inline, never in the hook. --> |
| target_audience | <!-- from Q5, a specific role. Copied into post-brief.md section 4 as primary_reader. --> |
| reputation_goal | <!-- from Q5, one sentence. The tie-breaker when two drafts are both defensible. --> |
| state_dir_override | <!-- path, if the state root is not the app's data/linkedin/. Otherwise "none". --> |

## 8. Revision log

Append a row on every change. Never rewrite a row.

| date | field changed | old → new | why |
|---|---|---|---|
|  |  |  |  |

---

## Filled example

A plausible profile. Use it as a shape reference; never copy its values into a real user's file.

### Identity

| Field | Value |
|---|---|
| name | Priya Raman |
| role | Staff platform engineer, inference platform team |
| what_they_build | Runs a self-hosted LLM serving tier: vLLM on ~40 A100s and H100s behind an internal gateway, ~90M tokens/day, plus the eval harness the product teams gate releases on |
| years_in_field | 9 (4 in ML infrastructure) |
| linkedin_url | https://www.linkedin.com/in/priya-raman-example/ |
| created | 2026-07-27 |
| last_reviewed | 2026-07-27 |

### Authority tiers

**first_hand:** LLM inference serving (vLLM, TGI, SGLang), KV-cache and batching behaviour, GPU capacity planning and utilization, eval harness construction, RAG retrieval quality, cost-per-token accounting

**adjacent:** fine-tuning and LoRA pipelines, agent frameworks and tool-calling, vector databases, Kubernetes GPU scheduling, quantization

**outsider_read_only:** frontier pretraining, chip fabrication and packaging, robotics hardware, AI policy and regulation, model interpretability research

**Standard caveat line:** "I don't train models at this scale, so read this as an operator's read of the paper rather than experience."

### Employer and Gate 5 scope

| Field | Value |
|---|---|
| employer | Northbridge Health (health-tech SaaS) |
| employer_public_name_ok | yes, as employer only |
| employer_disclosure_rule | disclaimer_on_every_post |
| disclosure_line | Views my own. |
| off_limits_in_user_words | "Nothing about our own latency, cost, or volume numbers, no customer names ever, nothing about the roadmap, and nothing that identifies which vendors we buy from. Public projects and public papers are fair game." |
| customers_nameable | no |
| colleagues_nameable | no |
| internal_sources_ban | Never source a claim from an internal network, wiki, ticket, code review, design doc, dashboard, or private channel. |
| pre_publication_review_required | no, unless the post names Northbridge in the body beyond the disclosure line |

Practical consequence: "we serve 90M tokens/day" is internal and cannot be published. "I've run vLLM in production" is a capability claim with no internal figure and is fine. A latency number must come from a public benchmark or a reproduction the user is willing to describe without employer context.

### Banned and preferred subjects

| banned | reason |
|---|---|
| Cortexa Systems | direct competitor; anything read as commentary creates legal exposure |
| clinical accuracy of medical LLMs | patient-safety adjacent; employer's regulated domain, will not opine publicly |
| former employer's internal tooling | NDA still active |

| preferred | why it fits |
|---|---|
| inference cost arithmetic | first-hand, the audience owns the bill, and nobody publishes the math |
| eval harness design | first-hand, and the eval gap is chronically under-covered |
| open-weights licenses and model cards | fine print is checkable, durable for a year, no authority problem |

| handle-with-care | required care |
|---|---|
| GPU vendor comparisons | benchmark provenance must be tier 0 and stated; note in brief which vendor published it |
| open-source project criticism | screenshot test explicitly, and check the maintainer has publicly discussed the issue first |

### Tone dials

| Dial | Setting | Meaning |
|---|---|---|
| bluntness | 4 | Verdict stated plainly, one sentence, always attached to a number. Never a dunk. |
| technical_depth | 4 | Config flags, version pins, appendix references allowed and encouraged. Assume the reader knows what a KV cache is. |
| personal | 3 | One first-person sentence per post, and only when tied to something actually run. |

### Practicalities

| Field | Value |
|---|---|
| language | en-US |
| second_language_posts | none |
| cadence_target | 2 per week |
| posting_days_times | Tue/Thu 08:00-09:30 local |
| hashtag_preference | 1-2 specific |
| standing_hashtags | #LLMInference |
| first_comment_link_policy | source URL in the first comment, pointer line in the post |
| emoji | zero |
| target_audience | Platform and infra engineers who own an LLM serving tier or its budget; secondarily the eng managers who approve that budget |
| reputation_goal | "The person whose posts you check before you quote a vendor's benchmark number." |
| state_dir_override | none |

### Revision log

| date | field changed | old → new | why |
|---|---|---|---|
| 2026-07-27 | created | — | initial calibration, five questions answered |
