# The section registry

This file owns Mode B: what a section is, the eleven providers, and the
conversation for adding one. Loaded when the user says "add a section", "change
my brief", "stop showing me X", or on first run. Everything here is enforced by
`scripts/brief.py` — when this file and the script disagree, the script wins and
this file is the bug.

---

## 1. The idea: a brief is data, not code

A brief is a list of **sections** declared in `state/config.json`. Assembly reads
that list. So adding a capability to a brief is a config change, and nothing in
the skill is edited. That is the whole reason this skill scales to whatever the
user wants six months from now.

```
user: "add semiconductor news to my morning brief"
WRONG: write a new provider, add a code path, edit SKILL.md
RIGHT: python scripts/brief.py add-section --id chips --title "Silicon" \
           --provider industry --briefs morning --max-items 2 --weight 4
```
Diagnosis of the wrong one: semiconductor news is `industry` with a topic filter.
A new provider was never needed. Check §5 before you believe you need one.

### The displacement rule

**Every new section displaces an old one.** The word budget is fixed:

| Brief | Word budget | Items the budget fits (`budget // 20`) |
|---|---|---|
| morning | 400 | 20 |
| afternoon | 200 | 10 |
| night | 350 | 17 |

`sum(max_items)` over the enabled sections of a slot must be **≤ budget // 20**.
Over that, `python scripts/brief.py validate` exits **1** with:

```
the afternoon brief allows 13 items but the 200-word budget fits about 10 — lower a max_items or disable a section
```

`add-section` does not refuse the addition — it exits 0 and warns:

```
  afternoon now has 5 sections, up to 13 items, budget 200 words
     that is more items than the word budget fits. Lower a max_items or disable a section.
```

So `add-section` succeeding is not permission to stop. **Run `validate` after
every `add-section` and fix an exit 1 before you tell the user you are done.**

The named failure mode: you add the section the user asked for, report "added",
and leave a registry that fails `validate`. The user's next brief is over budget
and the linter blocks it. Ask question 5 in §7 *before* you run the command.

---

## 2. The section schema

Nine fields. `validate_section()` in `scripts/brief.py` checks seven of them.

| Field | Type | Constraint | Default to offer | Script's message when wrong |
|---|---|---|---|---|
| `id` | string | `^[a-z][a-z0-9-]{0,30}$`, unique in the file | slugify the title | `id 'Big Chips' must be lowercase-with-hyphens` / `id 'chips' already exists` |
| `title` | string | non-empty; sentence case; what the reader sees as the header | the user's own words | `chips: no title` |
| `provider` | string | exactly one of the 11 in §3 | none — ask | `bad: provider 'newsletter' is not one of: research, releases, industry, mail, calendar, tasks, repos, learning, health-habits, custom-prompt, manual` |
| `briefs` | array of string | non-empty; each is `morning`, `afternoon`, or `night` | `["morning"]` | `chips: no briefs listed (one or more of morning, afternoon, night)` / `chips: 'someday' is not a brief slot` |
| `max_items` | int | **1..8** | `2` | `chips: max_items must be 1..8, got 99` |
| `weight` | int | **0..10** | `5` | `chips: weight must be 0..10, got 44` |
| `enabled` | bool | `true` / `false`; missing counts as `true` | `true` | not validated; `disable-section` and `feedback` set it |
| `params` | object | provider-specific, free-form; `custom-prompt` **must** have `question` | `{}` | `chips: a custom-prompt section needs params.question` |

There is no `order` field and no `format` field. Order comes from `weight` (§4).
Format comes from `references/formatting.md`. Adding a key the script does not
know is harmless — it is preserved and ignored — but a provider will not read it,
so it does nothing. Do not invent fields hoping they take effect.

### A complete valid section

```json
{
  "id": "chips",
  "title": "Silicon",
  "provider": "industry",
  "briefs": ["morning"],
  "max_items": 2,
  "weight": 4,
  "enabled": true,
  "params": {
    "topics": ["accelerators", "memory bandwidth", "packaging"],
    "exclude": ["funding under 50M"]
  }
}
```

### Wrong, next to right

```json
WRONG
{"id": "AI News", "title": "", "provider": "newsletter",
 "briefs": "morning", "max_items": 12, "weight": 99, "order": 1}
```
Six failures in one object: `id` has a capital and a space; `title` is empty;
`newsletter` is not a provider; `briefs` is a string where an array is required;
`max_items` is over 8; `weight` is over 10; `order` does nothing. `add-section`
prints one `error:` line per failure and exits **2**.

```json
RIGHT
{"id": "ai-news", "title": "Industry", "provider": "industry",
 "briefs": ["morning"], "max_items": 2, "weight": 5, "enabled": true,
 "params": {}}
```

One more pair, subtler:

```json
WRONG
{"id": "eu-policy", "title": "Rules that affect shipping",
 "provider": "custom-prompt", "briefs": ["morning"], "max_items": 1,
 "weight": 3, "enabled": true, "params": {"topic": "EU AI Act"}}
```
`params.topic` is not `params.question`. Exit **2**:
`eu-policy: a custom-prompt section needs params.question`. A topic is not a
question, and a provider that runs a topic returns a newsletter.

```json
RIGHT
{"id": "eu-policy", "title": "Rules that affect shipping",
 "provider": "custom-prompt", "briefs": ["morning"], "max_items": 1,
 "weight": 3, "enabled": true,
 "params": {"question": "Did any EU AI Act or data-residency rule change that affects shipping an inference product in the EU?",
            "freshness_days": 7, "require_primary_source": true}}
```

---

## 3. The eleven providers

Exactly eleven. `provider` outside this list exits 2. Nothing here installs
anything; if a rung is unreachable, the section degrades per §6.

Every provider returns the same agent schema — `references/sources.md` §5 owns
the contract, `plan` prints it:

```
{"items":[{"title","url","consequence","as_of","signal"}]}
```
`consequence` ≤ 240 chars and names a concrete effect. `signal` is 0–6; anything
under **3** is dropped (Gate 2). Freshness window by slot: morning **24h**,
afternoon **8h**, night **16h**.

`LOCAL_PROVIDERS` = `mail`, `calendar`, `tasks`, `repos`, `health-habits`,
`manual`. Items in those sections are exempt from the linter's `SIG002` source
requirement — an inbox count has no URL and never will. Items in the other five
(`research`, `releases`, `industry`, `learning`, `custom-prompt`) **must** carry a
URL or an `as of <ISO date>` marker or `SIG002` warns.

### 3.1 `research`

Pulls preprints and peer-review venue activity. Needs web access (Rung 3 is
enough). Returns papers with a claim and a limit.

`params`: `topics` (array, required in practice), `venues` (array, default all),
`min_signal` (int, default 3), `max_age_hours` (int, default = slot window).

Degradation: no web access → the gap line in §6, no papers invented.

```json
{"id": "papers", "title": "Research worth your time", "provider": "research",
 "briefs": ["morning"], "max_items": 3, "weight": 7, "enabled": true,
 "params": {"topics": ["inference", "evals"],
            "venues": ["arxiv", "openreview", "hf-papers"],
            "min_signal": 3, "max_age_hours": 24}}
```

### 3.2 `releases`

Pulls repo releases, model cards, and changelogs — things that shipped. Needs web
access. Returns a version number and what it breaks or changes.

`params`: `sources` (array; `github-trending`, `hf-models`, `changelogs`),
`repos` (array of `owner/name` to watch specifically), `languages` (array).

Degradation: gap line. Never report a version number from memory — a stale
version number is the most damaging fabrication this desk can make (Gate 4).

```json
{"id": "releases", "title": "Shipped", "provider": "releases",
 "briefs": ["morning"], "max_items": 3, "weight": 6, "enabled": true,
 "params": {"sources": ["github-trending", "hf-models", "changelogs"],
            "repos": ["vllm-project/vllm"], "languages": ["python"]}}
```

### 3.3 `industry`

Pulls vendor pricing, launches, policy, and funding. Needs web access. Returns
the commercial consequence, not the announcement.

`params`: `topics` (array), `exclude` (array of noise patterns, e.g.
`"funding under 50M"`), `vendors` (array).

Degradation: gap line. This is the provider most likely to produce a headline
with no consequence; `references/sources.md` §3 has the scoring rubric.

```json
{"id": "chips", "title": "Silicon", "provider": "industry",
 "briefs": ["morning"], "max_items": 2, "weight": 4, "enabled": true,
 "params": {"topics": ["accelerators", "memory bandwidth"],
            "exclude": ["funding under 50M"]}}
```

### 3.4 `mail`

Pulls the inbox **delta** — what arrived since the last brief and needs a reply.
Needs a mail adapter (Rung 1) or a browser driving the mail UI (Rung 2). Returns
sender, what they need, and the deadline. Local provider: no URL required.

`params`: `buckets` (array, e.g. `["reply-now"]`), `since` (`"last_brief"` or an
ISO stamp), `exclude_senders` (array of substrings).

Degradation: gap line, always naming the rung. Never state an unread count you
did not read. Gate 5: this section may propose a reply, never send one.

```json
{"id": "inbox", "title": "Needs a reply today", "provider": "mail",
 "briefs": ["morning", "afternoon"], "max_items": 2, "weight": 8,
 "enabled": true,
 "params": {"buckets": ["reply-now"], "since": "last_brief",
            "exclude_senders": ["noreply@"]}}
```

### 3.5 `calendar`

Pulls today's meetings and the prep each one needs. Needs a calendar adapter or a
browser. Returns times in the user's timezone, named once at the top of the
brief. Local provider.

`params`: `include_prep` (bool, default `true`), `window_hours` (int; afternoon
sections usually `6`), `skip_declined` (bool, default `true`).

Degradation: gap line. A calendar item the user already knows is not an item —
the **change** is the item (a moved meeting, a new attendee, a cancellation).
A line starting with a time (`14:00-15:00 release review`) is self-justifying and
exempt from `SIG001`.

```json
{"id": "prep", "title": "Next two meetings", "provider": "calendar",
 "briefs": ["afternoon"], "max_items": 2, "weight": 5, "enabled": true,
 "params": {"include_prep": true, "window_hours": 6, "skip_declined": true}}
```

### 3.6 `tasks`

Pulls the task tracker or local todo files. Needs a tracker adapter or readable
local files; Rung 4 is asking the user what is on their list. Local provider.

`params`: `sources` (array of tracker names and/or file paths),
`due_within_days` (int), `only_assigned_to_me` (bool, default `true`).

Degradation: gap line. Gate 5: never close, reassign, or comment on a task.

```json
{"id": "due", "title": "Due this week", "provider": "tasks",
 "briefs": ["morning"], "max_items": 2, "weight": 6, "enabled": true,
 "params": {"sources": ["state/todo.md"], "due_within_days": 7,
            "only_assigned_to_me": true}}
```

### 3.7 `repos`

Pulls local git activity: today's commits, branches with uncommitted or unpushed
work, open reviews waiting on the user. Needs the local filesystem, so it works
at Rung 4 with no integrations at all. Local provider.

`params`: `paths` (array of directories), `include_commits` (bool),
`stale_days` (int, default 3), `include_open_prs` (bool).

Degradation: gap line — but this is the provider least likely to need it, which
is why the default night brief leads with it.

```json
{"id": "branches", "title": "Waiting on you", "provider": "repos",
 "briefs": ["morning"], "max_items": 2, "weight": 5, "enabled": true,
 "params": {"paths": ["~/src"], "include_commits": false, "stale_days": 3,
            "include_open_prs": true}}
```

### 3.8 `learning`

Pulls one queued item — a paper, talk, or chapter — from a list the user keeps.
Needs a local list file. Returns one item sized to the time available. External
provider: the item needs a URL or an `as of <date>`.

`params`: `queue_file` (path), `max_minutes` (int), `rotate` (bool — do not
suggest the same item two nights running).

Degradation: if the queue file is missing, print the gap line and say which path
was expected, so the user can create it. Do not substitute something you found.

```json
{"id": "reading", "title": "One thing to read", "provider": "learning",
 "briefs": ["night"], "max_items": 1, "weight": 4, "enabled": true,
 "params": {"queue_file": "state/reading-queue.md", "max_minutes": 20,
            "rotate": true}}
```

### 3.9 `health-habits`

Pulls whatever the user tracks — sleep, movement, anything else. Needs a local
file or an adapter. Local provider. Gate P applies with full force: this data
never leaves the machine, never goes into a web search, never into a prompt sent
to a third party.

`params`: `metrics` (array), `source` (path or adapter name), plus one target per
metric (`target_sleep`, `target_steps`).

Degradation: gap line. Never estimate a number the user did not record. Report
the delta against the target, not a judgement about it.

```json
{"id": "body", "title": "Body", "provider": "health-habits",
 "briefs": ["night"], "max_items": 2, "weight": 3, "enabled": true,
 "params": {"metrics": ["sleep_hours", "steps"], "source": "state/habits.md",
            "target_sleep": 7.5}}
```

### 3.10 `custom-prompt` — escape hatch 1

Runs a **user-written question** against the source set. Needs web access and
`params.question` (validated; missing exits 2). External provider: items need a
source. This is the answer to most "can you also watch for…" requests.

`params`: `question` (string, **required**), `freshness_days` (int),
`require_primary_source` (bool), `sources` (array to narrow the search).

Degradation: gap line saying the question was not run. Never answer the question
from model knowledge — that is exactly the Gate 4 violation this desk exists to
prevent.

Write the question so a wrong answer is visible. Good questions name a subject, a
kind of change, and why it matters to this user.

```json
WRONG  {"question": "anything interesting in AI?"}
```
Unbounded and unfalsifiable, so it returns a newsletter. Every item will fail
Gate 2 and the section will be cut anyway.

```json
RIGHT
{"id": "eu-policy", "title": "Rules that affect shipping",
 "provider": "custom-prompt", "briefs": ["morning"], "max_items": 1,
 "weight": 3, "enabled": true,
 "params": {"question": "Did any EU AI Act or data-residency rule change that affects shipping an inference product in the EU?",
            "freshness_days": 7, "require_primary_source": true}}
```

### 3.11 `manual` — escape hatch 2

Holds text the user maintains themselves. Needs nothing, so it cannot fail and
never degrades. Local provider. Use it for a standing reminder, a quarterly goal,
or a list the model has no way to fetch.

`params`: `file` (path to the markdown the user edits). With no `file`, the text
lives in `params.text`.

Degradation: if the file is empty, drop the section (`SEC001` warns on an empty
header left in) and note it in the trailing gap line.

```json
{"id": "standing", "title": "Standing notes", "provider": "manual",
 "briefs": ["morning"], "max_items": 2, "weight": 2, "enabled": true,
 "params": {"file": "state/standing-notes.md"}}
```

---

## 4. Weight and order

`weight` is an int **0..10**. Rendering order is `sort(-weight, id)` — descending
weight, then id alphabetically as the tie-break. Ties are therefore stable and
deterministic, not arbitrary.

| Band | Meaning | Example |
|---|---|---|
| **9–10** | Must-see. The user would be upset to miss it. | `priorities` (10), `calendar` (9) |
| **6–8** | Substantive. Earns its space most days. | `mail` (8), `research` (7), `releases` (6) |
| **3–5** | Useful. First to be cut when over budget. | `industry` (5), `chips` (4) |
| **0–2** | Optional. Reads it if it is already there. | `standing` (2) |

Two rules that matter more than the bands:

**A stable order beats a clever one.** The eye learns where to look. Reordering
by "what is most interesting today" destroys that, and the reader has to scan the
whole brief to find the one section they always read. The linter enforces this:
`SEC003` warns when the rendered order does not match registry order, and prints
`got a > b > c, registry order is a > c > b`.

**Weight is not a signal score.** Weight is how important the *section* is
forever; `signal` (0–6) is how good *one item* is today. Do not raise a weight
because a single item is good — the item's own score handles that.

```
WRONG  "Big model release today, so I'll render Shipped first."
RIGHT  "Shipped stays at weight 6, below mail at 8. The release is the first
        item inside Shipped because its signal is 6/6."
```

Two sections may share a weight. If that bothers you, it should not — `id`
resolves it and the result is identical every day.

---

## 5. Writing a new provider

Almost never necessary. Before starting, check both escape hatches:

- Does the answer come from a question against public sources? → `custom-prompt`.
- Does the user maintain the text themselves? → `manual`.
- Is it an existing provider with a `params` filter? → `industry` + `topics`,
  `releases` + `repos`, `tasks` + `sources`.

Adding a twelfth provider means editing `PROVIDERS` in `scripts/brief.py`, which
means the section is no longer a config change — you have taken on code. Say that
cost out loud to the user before you do it.

If it is genuinely a new source family, the six steps:

1. **Name it** lowercase-with-hyphens, one word where possible. Add it to the
   `PROVIDERS` tuple in `scripts/brief.py`.
2. **Decide local or external.** Does its output ever carry a URL? If no, add it
   to `LOCAL_PROVIDERS` in the same file, or every item warns `SIG002` forever.
3. **Write the adapter ladder**, all four rungs, and make Rung 4 work — the user
   pastes the input or the section prints its gap. A provider with no Rung 4 is a
   provider that breaks the brief on a machine without integrations.
4. **Write the return contract**: max items, max chars per field, JSON only, no
   narration. Add it to `references/sources.md` §5. Cap `consequence` at 240
   characters like every other provider.
5. **Write the gap line** in the exact §6 format and test it: `python
   scripts/brief.py lint <a brief containing only that gap line>` must not add a
   `SIG001` or `STATE001` finding.
6. **Update the self-test.** `there are exactly 11 providers` asserts
   `len(PROVIDERS) == 11` and will fail at 12. Change the count and the assertion
   message, then run `python scripts/brief.py self-test` — 117 cases must pass.

The contract a provider must satisfy, in full:

| Requirement | Why |
|---|---|
| Returns ≤ `max_items` items, each with a consequence | Gate 2 |
| Every item carries a source and an ISO `as_of` (local providers: `as_of` only) | Gate 1 |
| Returns `[]` rather than filler when it finds nothing | Gate 4 |
| Returns `null` only when it could not run at all → gap line | §6 |
| Reads only; proposes writes, never performs them | Gate 5 |
| Return ≤ 4 KB; larger output goes to a file and returns the path | `CONCURRENCY.md` §4 |
| Never sends the user's private data to an external service | Gate C, Gate P |

### Worked `custom-prompt` doing what no built-in can

The user maintains an internal service and wants to know when a dependency they
rely on changes its deprecation schedule. No built-in provider covers "the
intersection of a changelog and my own dependency list".

```json
{
  "id": "deprecations",
  "title": "Deprecations that hit us",
  "provider": "custom-prompt",
  "briefs": ["morning"],
  "max_items": 1,
  "weight": 6,
  "enabled": true,
  "params": {
    "question": "Did any dependency listed in state/deps.md announce a deprecation, breaking change, or end-of-support date? Return only items with a dated announcement and a named version.",
    "freshness_days": 14,
    "require_primary_source": true,
    "sources": ["changelogs", "release-notes"]
  }
}
```

```bash
python scripts/brief.py add-section --id deprecations \
    --title "Deprecations that hit us" --provider custom-prompt \
    --briefs morning --max-items 1 --weight 6 \
    --question "Did any dependency listed in state/deps.md announce a deprecation, breaking change, or end-of-support date? Return only items with a dated announcement and a named version." \
    --params '{"freshness_days":14,"require_primary_source":true}'
```

Note `--question` and `--params` are both accepted; `--question` is merged into
`params` as `question`, so it wins and you do not need to repeat it in the JSON.

Why this needed no new provider: it is a question over public changelogs. It
required a new provider only if the dependency list itself were secret — and then
Gate C forbids putting it in an external prompt at all, so the right answer would
be a `manual` section the user maintains.

---

## 6. Degradation: print the gap, keep the brief

Required behaviour, per section, no exceptions: **the section degrades, the brief
ships.** A brief that fails because one source is down is a brief the user stops
trusting after two failures.

Three cases, three different outputs:

| Case | What to print |
|---|---|
| Provider **could not run** (no adapter, no web, missing file) | The gap line, in the section, in the format below |
| Provider ran and found **nothing** | Drop the section header entirely; name it in the trailing gap line |
| Provider ran and everything scored **under 3/6** | Drop the section header entirely; do not pad |

### The exact gap-line format

Two places accept a gap note, and the linter treats them differently.

**In-section, as the section's only bullet.** Use this when the user expects the
section and its absence is itself news:

```
<provider-name> unavailable this session (Rung <n>), so you <concrete consequence>.
```

Verified clean for all six local providers. Examples that pass `SIG001`:

```
Needs a reply
- mail unavailable this session (Rung 4), so you may have unread replies that
  are not listed here.

Today
- calendar unavailable this session (Rung 4), so you need to check your own
  calendar before 09:00.

First thing today
- tasks unavailable this session (Rung 4), so you need to name today's first
  action yourself.
```

The `so you ...` clause is load-bearing — it is what satisfies `SIG001`. Without
it the line is an event with no consequence and the linter exits 1:

```
WRONG  - no mail access this session (Rung 3)
```
Exit 1: `ERROR SIG001 item states an event with no consequence`. It also tells
the user nothing they can act on.

```
RIGHT  - mail unavailable this session (Rung 4), so you may have unread replies
         that are not listed here.
```

**Important:** for the five external providers (`research`, `releases`,
`industry`, `learning`, `custom-prompt`) an in-section gap bullet also warns
`SIG002` (no source), because those sections require a URL and a gap line has
none. So for external providers **drop the header and use the trailing line
instead** — do not fight the linter.

### The trailing gap line, which `STATE001` looks for

One line, last line of the brief, for every section that was dropped:

```
Gaps: research unavailable this session (Rung 3); industry not reached.
```

`STATE001` fires when a registered, enabled section for this slot is missing from
the rendered brief and the text contains none of these markers. The markers are
matched case-insensitively, anywhere in the brief:

| Marker | Matches |
|---|---|
| `unavailable` | `research unavailable this session` |
| `no mail access` / `no calendar access` / `no task access` / `no repo access` | exactly those four nouns, singular |
| `not reached` | `industry not reached` |
| `nothing from` | `nothing from releases` |
| `skipped` | `mail skipped this session` |
| `no access this session` | any provider |
| `could not reach` | `could not reach the pricing page` |
| `gap` | matches `Gap:` — **does not match `Gaps:`** |

That last row is the trap. `\bgap\b` does not match the plural, so a line whose
only marker is the word `Gaps` fails:

```
WRONG  Gaps: research and releases returned nothing.
```
Exit 1: `WARN STATE001 missing section(s) research, releases with no gap note`.
The word `Gaps` does not match `gap`, and "returned nothing" is not a marker.

```
RIGHT  Gaps: research and releases returned nothing — both unavailable this session (Rung 3).
RIGHT  Gaps: nothing from research or releases.
```
Both contain a real marker (`unavailable`, `nothing from`). Prefer the second
when the provider ran and found nothing; the first when it could not run.

Do not make `Gaps` a section header with bullets under it. That trips `SEC002`
(not in the registry) and `SIG001`. It is a single plain line.

Always name the rung when the cause is a missing adapter. Silent degradation is
how a user ends up believing their inbox was clear (`references/conventions.md` §6).

---

## 7. The add-section conversation

Five questions. Ask them in this order; stop early only when the user has already
answered one. Offer the default so they can say "that's fine".

| # | Question | Default to offer |
|---|---|---|
| 1 | What do you want to see? One sentence, your words. | none — this becomes `title` and picks the provider |
| 2 | Which brief? Morning plans the day, afternoon says what changed, night says what happened. | `morning` |
| 3 | How many items at most? | `2`. 2–3 is usual; over 5 is a newsletter; hard cap 8 |
| 4 | How important — if the brief is over budget, does this survive or get cut? | `weight 5` (useful, cut first). Offer 7 if they say "always show me this" |
| 5 | **What should it displace?** Name the section that gets smaller or turned off. | the lowest-weight enabled section in that slot, from `list-sections --brief <slot>` |

Question 5 is the one that gets skipped and the one that matters. Run
`python scripts/brief.py list-sections --brief morning` first so you can name a
real candidate instead of asking an open question.

### The exact CLI

```bash
python scripts/brief.py add-section --id chips --title "Silicon" \
    --provider industry --briefs morning --max-items 2 --weight 4 \
    --params '{"topics":["accelerators","memory bandwidth"]}'
```

Flags: `--id`, `--title`, `--provider`, `--briefs`, `--max-items`, `--weight` are
all **required**. `--params` (JSON object) and `--question` are optional;
`--question` is required in effect for `custom-prompt`. `--briefs` is
comma-separated with no spaces: `--briefs morning,afternoon`.

Exit **0** on success, **2** on any validation failure, with one `error:` line per
problem. On exit 2, fix and re-run; do not hand-edit `config.json` to route
around the validator.

### The displacement check to report back

`add-section` prints it. Read it back verbatim:

```
added section 'chips' to: morning
  morning now has 7 sections, up to 18 items, budget 400 words
```

Then run `validate` and report its verdict too:

```bash
python scripts/brief.py validate
```

```
WRONG  "Added the Silicon section to your morning brief. Anything else?"
```
Diagnosis: hides the cost. The user cannot tell they are now at 18 of 20 items,
and does not know one more section will break the budget.

```
RIGHT  "Added: Silicon, morning brief, up to 2 items, weight 4 — it renders
        after Industry. Your morning brief is now 7 sections and up to 18
        items against a 400-word ceiling that fits about 20, so there is room
        for one more small section and no more. `validate` passes."
```

If `validate` exits 1, do not stop at reporting it. Offer the concrete fix:
"`research` is at 3 items and you said last week you skip it — drop it to 2, or
turn it off?" Then run the command they choose.

---

## 8. Turning things off

Two commands. Both write `state/config.json` immediately.

```bash
python scripts/brief.py disable-section --id chips           # off
python scripts/brief.py disable-section --id chips --enable   # back on
```

Sets `enabled` and prints `chips is now disabled`. The section stays in the file,
so nothing is lost and re-enabling restores the exact settings. Exit 0; exit 2 for
an unknown id (`error: no section 'ghost'. `list-sections` to see them.`).

`disable-section` is reversible and preserves history. **Never delete a section
from `config.json` by hand** — you lose the weight and params the user tuned, and
there is no undo.

```bash
python scripts/brief.py feedback --section research --signal less --note "too many papers"
```

`--signal` is one of exactly four values; anything else exits 2
(`--signal must be more, less, off, or good`):

| Signal | What it writes to `config.json` | Printed |
|---|---|---|
| `less` | `max_items -= 1` (floor 1), `weight -= 1` (floor 0) | `applied to config.json: max_items=2 weight=6` |
| `more` | `max_items += 1` (ceiling 8), `weight += 1` (ceiling 10) | `applied to config.json: max_items=3 weight=5` |
| `off` | `enabled = false` | `applied to config.json: disabled` |
| `good` | nothing — logged to `feedback.jsonl` only | `recorded: releases -> good` (no "applied" line) |

Every signal appends to `state/feedback.jsonl` so `review` can show the trend.
`--note` is capped at 300 characters. Exit 2 for an unknown `--section`.

**The rule: feedback that lives only in the conversation is feedback that gets
ignored tomorrow.** Tomorrow's brief is assembled from `config.json` by a
different context that never saw what the user said.

```
user: "stop showing me funding rounds"
WRONG: "Got it, I'll leave those out." (nothing written; back tomorrow)
RIGHT: python scripts/brief.py feedback --section industry --signal less \
           --note "no funding rounds"
       then, because a filter is not a cap:
       add "funding rounds" to params.exclude on the industry section
```

`less` narrows the section but does not encode *which* content to exclude. For a
content rule, edit `params.exclude` (or the `noise` list in `state/profile.md` —
see `references/personalization.md`) as well as recording the signal. Doing only
one of the two is how "stop showing me X" comes back in three days.

Use `off` when the user says stop entirely; use `less` twice rather than `off`
when they say "fewer of these". Two `less` signals on a 3-item section leave it at
1 item and weight-2, which is usually what they actually wanted.

---

## 9. A worked evolution — one registry after three months

Starting point: the 12 default sections from `init` (6 morning, 4 afternoon,
4 night). What the user did between 2026-04 and 2026-07:

| When | What happened | Command |
|---|---|---|
| 2026-04 | "I never read the Industry section" — skipped 14 days straight | `feedback --section industry --signal off` |
| 2026-04 | Wanted chip news specifically, not general industry | `add-section --id chips --provider industry --weight 4` |
| 2026-05 | "Too many papers, one good one beats three" | `feedback --section research --signal less` twice → `max_items 3→2`, `weight 7→6` |
| 2026-05 | Kept forgetting stale branches | `add-section --id my-repos --provider repos --weight 7` |
| 2026-06 | Wanted one thing to read at night, not a list | `add-section --id reading --provider learning --max-items 1 --weight 4` |
| 2026-06 | Night brief had a section that never landed | `disable-section --id stop-thinking` |
| 2026-07 | Shipping into the EU, needed policy changes | `add-section --id eu-policy --provider custom-prompt --weight 3` |
| 2026-07 | `releases` was fine but long | `feedback --section releases --signal less` → `3→2 items`, `weight 6→5` |

Resulting morning brief (`list-sections --brief morning`, real output):

```
id               title                        provider       max w  briefs
priorities       First thing today            tasks          3   10 morning
calendar         Today                        calendar       3   9  morning,afternoon
mail             Needs a reply                mail           2   8  morning,afternoon
my-repos         Waiting on you               repos          2   7  morning
research         Research worth your time     research       2   6  morning
industry         Industry                     industry       2   5  morning  DISABLED
releases         Shipped                      releases       2   5  morning
chips            Silicon                      industry       2   4  morning
eu-policy        Rules that affect shipping   custom-prompt  1   3  morning
```

Night:

```
shipped-today    What actually happened       repos          5   9  night
loose-ends       Loose ends                   tasks          3   7  night
tomorrow         Tomorrow's one priority      calendar       2   6  night
reading          One thing to read            learning       1   4  night
stop-thinking    Stop thinking about          custom-prompt  2   3  night  DISABLED
```

`validate` exits 0: `state is valid: 16 sections, 3 slots`. Morning has 8 enabled
sections summing to 17 items against a ceiling of 20. Night has 4 enabled summing
to 11 against 17.

Read the drift, because it is what a healthy registry looks like:

- **16 sections registered, 12 enabled.** Disabled sections outnumber deletions
  because nothing is ever deleted. `industry` and `stop-thinking` are one command
  away from returning.
- **Weights compressed toward the middle.** `research` fell 7→6, `releases` 6→5.
  Nothing the user added started above 7. New things earn their weight; they are
  not granted it.
- **Item counts fell while section count rose.** Morning went from 6 sections /
  16 items to 8 sections / 17 items. More kinds of thing, fewer of each. That is
  the displacement rule working, and it is the shape to aim for.
- **Both escape hatches got used, no new provider was written.** `chips` is
  `industry` with a topic filter; `eu-policy` is a `custom-prompt`. Three months
  of requests, zero code changes.
- **The default outcome of a good monthly review is a smaller brief**
  (`references/review.md`). A section that produced no action in four weeks gets
  disabled, not defended.
