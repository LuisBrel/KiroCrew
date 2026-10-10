# Idea Pitch — Mode A output format

The exact shape of one idea pitch and of the ranked slate the user chooses from.

## When to use

- Mode A (Discover), after sourcing candidates per `references/linkedin/discovery.md`.
- Preconditions: `../../data/linkedin/voice-profile.md` exists and has been read; `python tools/linkedin/state.py init` has been run; `python tools/linkedin/state.py rotation-check` and `python tools/linkedin/state.py saturation-check --subject "<subject>"` have been run for each surviving candidate.
- Every pitch is also appended to `../../data/linkedin/ideas.jsonl`. Field names here match `references/linkedin/state-schema.md` section 5 one-for-one — do not rename them in either direction.

---

## 1. Single pitch format

Reproduce these 11 lines exactly, in this order, for every candidate.

```
### <id> — <subject>

- **Pitch:** <thesis: the finding in one sentence, under 200 chars, contains the specific>
- **The specific:** <the checkable thing — number, price, clause, quote, line ref> — <url> (tier <0-3>, retrieved <YYYY-MM-DD>)
- **Archetype:** <n> <name> — <why this archetype and not the neighbouring one, one clause>
- **Second-look angle:** <one sentence: what the announcement left out>
- **Scores:** specific <0-5> · freshness <0-5> · authority <0-5> · durability <0-5> · relevance <0-5> · effort <0-5> → **weighted <0-60>**
- **Effort:** <N> min <what the remaining research is>
- **Saturation:** <paste the saturation-check verdict, e.g. "OK (subject unused; company 0/8 in last 8)">
- **Authority fit:** <first_hand | adjacent | outsider_read_only> — <the claim the user is entitled to make; the caveat line if not first_hand>
- **Counter-source in hand:** <url + what it argues, or "none yet — must be found in Mode B">
- **Reject if:** <the single finding that would kill this idea>
```

Rules for the hardest fields:

| Field | Rule |
|---|---|
| `id` | `idea_YYYY-MM-DD_NNNN`, assigned by `python tools/linkedin/state.py add-idea`. Use the id the script printed, not one you made up. |
| `The specific` | Must be a thing a reader could open and verify in under two minutes (voice.md Law 1). "Interesting architecture" is not a specific. If you cannot fill this line from a tier 0 or 1 source, the idea is not pitchable. |
| `Archetype` | Integer 1-8 with the references/linkedin/desk.md name. Never invent a ninth, never rename. The "why not the neighbour" clause forces a real choice — 1 vs 5 and 2 vs 6 are the usual confusions. |
| `Scores` | Integers 0-5 per `references/linkedin/state-schema.md` section 5b. `effort` is inverse: 5 = under 30 minutes. Weighted total = `3*specific + 3*freshness + 2*authority + 2*relevance + 1*durability + 1*effort` (max 60; the weights `state.py add-idea` uses and prints). Show the arithmetic result, not an impression. |
| `Effort` | Minutes of remaining research, and what it is. Must be consistent with the `effort` score: 5 → <30 min, 4 → 30-90, 3 → 91-150, 2 → 151-240, 1 → >240. |
| `Saturation` | Verbatim verdict from the script. If BLOCKED, do not pitch — log it with `add-idea`, then `set-status --status rejected --reason "<rule name>"`. |
| `Authority fit` | Read from the subject lists in `../../data/linkedin/voice-profile.md`. `outsider_read_only` requires the caveat line written out here, ready to paste into the post. |
| `Reject if` | One falsifiable condition, pre-registered before research starts. It becomes counter-search #1 at Gate 2. Not "if it turns out to be boring". |

Do not pitch an idea whose weighted score is below 36, whose `specific` is ≤2, whose `authority` is 1 without an allowed caveat, or that a cooldown blocks. Append those to `../../data/linkedin/ideas.jsonl` with `status: "rejected"` so the desk stops rediscovering them.

## 2. Filled example

```
### idea_2026-07-27_0003 — vLLM prefix caching

- **Pitch:** Their own docs scope the prefix-cache win to queries sharing a prefix; the 2-4x figure everyone quotes is measured on a 1,000-token shared system prompt.
- **The specific:** docs define the trigger as "when a new query shares the same prefix"; maintainer on issue 4412: "with no shared prefix there is nothing to hit" — https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html (tier 0, retrieved 2026-07-27)
- **Archetype:** 1 The Missing Number — the reuse-rate arithmetic is absent from the discourse; not 2 The Fine Print because nothing is hidden in a license or footnote, the docs say it plainly and are simply skipped.
- **Second-look angle:** The speedup is a property of your traffic shape, not of the feature, and nobody publishes the reuse rate that makes it true.
- **Scores:** specific 5 · freshness 4 · authority 5 · durability 4 · relevance 5 · effort 4 → **weighted 55**
- **Effort:** 60 min — recompute the prefill-coverage arithmetic for three prompt shapes, read issue 4412 in full, find one deployment report with a measured reuse rate.
- **Saturation:** OK (subject unused; company none; hook_pattern arithmetic_result last used 2026-07-06, 5 posts since, so outside the last 5)
- **Authority fit:** first_hand — user operates a vLLM endpoint in production and can say "I measured this on our traffic". No caveat needed.
- **Counter-source in hand:** https://github.com/vllm-project/vllm/issues/4412 — maintainer argues the batch-1 no-op is intended behaviour and the default is still correct.
- **Reject if:** a tier 0 source shows the published 2-4x figure was measured without a shared system prompt, which would mean the gain is not traffic-shape dependent.
```

## 3. Multi-pitch presentation (what the user sees)

Present 3-5 pitches. Fewer than 3 means discovery was not thorough; more than 5 makes the choice a chore. Order: ranked table first, then the detail blocks in the same order, then the STOP prompt.

### 3a. Ranked table

```
| # | id | subject | archetype | weighted | effort | authority | saturation |
|---|---|---|---|---|---|---|---|
| 1 | idea_2026-07-27_0003 | vLLM prefix caching | 1 Missing Number | 55 | 60m | first_hand | OK |
| 2 | idea_2026-07-27_0001 | Open-weights license change | 2 Fine Print | 47 | 90m | adjacent | OK |
| 3 | idea_2026-07-27_0004 | Small-model router repo | 7 Quiet Release | 44 | 45m | adjacent | OK |
| 4 | idea_2026-07-27_0002 | Robotics sim-to-real paper | 5 Eval Gap | 39 | 150m | outsider_read_only | OK |
```

Then one line of desk read, stating the rotation constraint that is actually in force:

```
Rotation: last five archetypes were 1, 6, 2, 1, 6 (newest first). Nothing blocked.
No archetype 7 or 8 in the last three posts, so #3 satisfies the balance rule that
the next post must be 7 or 8. Desk recommendation: #3, with #1 held for next week
(expires 2026-08-10, so it keeps).
```

Recommendation rule, applied in this order:

1. If the archetype-balance rule is in force (none of archetype 7 or 8 in the last 3 posts), recommend the highest-weighted candidate that is archetype 7 or 8. If none exists, say so and go back to discovery for one.
2. Otherwise recommend the highest weighted score that is not blocked by any cooldown.
3. Tie on weighted score → lower concentration in the last 8 posts for that company (`saturation-check` prints it) → then higher `effort` score (cheaper).
4. Never recommend an idea whose `authority` is 1.

### 3b. Detail blocks

The full 11-line block from section 1 for each row, in table order, under a heading matching the table's `#`.

### 3c. STOP prompt — copy verbatim

```
STOP - your choice. Reply with one of:

  "1" / "2" / "3" / "4"   -> I start Mode B on that idea (brief first, no prose yet)
  "none"                  -> I discard all four and run discovery again on a
                             different surface
  "more"                  -> I keep these in the backlog and pitch 3 more
  a topic of your own     -> I skip discovery and build a brief on that instead

I will not start researching or drafting until you pick. Nothing is published
without your approval of the exact text later (Gate 4).
```

Do not proceed on silence, on "sounds good", or on "whichever you think". If the user says "you pick", restate the recommendation and ask for a yes.

## 4. Logging

On pitch, before showing anything to the user:

```bash
python tools/linkedin/state.py add-idea --slug 2026-07-27-vllm-prefix-cache-scope --subject "vLLM prefix caching" \
  --url "https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html" \
  --thesis "Their own docs scope the prefix-cache win to shared-prefix queries; the 2-4x figure is measured on a 1,000-token shared system prompt." \
  --archetype 1 --source-tier 0 --via vendor_docs --notes "Counter-source: issue 4412." \
  --score-specific 5 --score-freshness 4 --score-authority 5 \
  --score-durability 4 --score-relevance 5 --score-effort 4
```

`expires` is `created_date + 21 days` for every archetype (`references/linkedin/state-schema.md` section 5c). This is idea-backlog expiry, not the 14-day subject cooldown.

On the user's choice:

```bash
# chosen
python tools/linkedin/state.py set-status --idea idea_2026-07-27_0004 --status chosen --reason "Luis picked it"
# not chosen this round: leave as "pitched" (they stay in the backlog until `expires`)
# explicitly discarded by the user ("none")
python tools/linkedin/state.py set-status --idea idea_2026-07-27_0002 --status rejected --reason "user discarded: outside audience interest"
```

Then move to Mode B: copy `references/linkedin/templates/post-brief.md` to `../../data/linkedin/briefs/<slug>.md` and fill it. No prose until Gate 1 is complete.
