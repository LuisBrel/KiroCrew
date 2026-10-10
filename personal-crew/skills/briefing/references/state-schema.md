# The state store

This file owns every byte under `briefing/state/`: what each file is, the exact
record shape, the key convention that makes deduplication work across runs, and
the exit code of every `scripts/brief.py` subcommand. Load it when you are about
to write to state, when a command exits non-zero and you need to know why, or when
`validate` reports a problem. Composition lives in `references/registry.md`; item
scoring and the namespace list live in `references/sources.md`.

**Everything here is transcribed from `scripts/brief.py`. When this file and the
script disagree, the script is what runs — but SKILL.md outranks both.**

---

## 1. Layout

`python scripts/brief.py init` creates all six paths. Run it from the skill
directory, because `--root` defaults to the relative path `state`.

```
briefing/state/
├── config.json                    the composition: word budgets + the section registry
├── profile.md                     who the brief is for; hand-edited markdown, never machine-written after init
├── seen.jsonl                     every item already shown, so yesterday's news is not today's brief
├── feedback.jsonl                 audit trail of "more / less / off / good" per section
├── runs.jsonl                     one line per brief produced: when, which slot, how long, what was missing
└── briefs/<date>-<slot>.md        the rendered briefs, e.g. briefs/2026-07-28-morning.md
```

| Path | Written by | Read by |
|---|---|---|
| `config.json` | `init`, `add-section`, `disable-section`, `feedback`, or the user's editor | every command, and you at the start of every brief |
| `profile.md` | `init` writes a stub with `<slots>`; after that only the user or you-with-permission | you, at the start of every brief |
| `seen.jsonl` | `mark-seen` only | `seen-check`, `lint`, `review`, `validate` |
| `feedback.jsonl` | `feedback` only | `review`, `validate` |
| `runs.jsonl` | **no subcommand** — you append the line yourself (§5) | `review`, `validate` |
| `briefs/*.md` | you, with the Write tool | `lint`, `references/review.md` |

`init` is idempotent: it creates only what is missing and prints
`created: (nothing new)` on a second run, exit 0. It never overwrites a filled
`profile.md` or an edited `config.json`.

---

## 2. `config.json` — the composition

Four top-level keys. Exactly four; nothing else is read.

| Key | Type | Value | Checked by `validate`? |
|---|---|---|---|
| `version` | int | `1` | yes — anything else is a problem, exit 1 |
| `created_at` | string | ISO local timestamp, set once at `init` | no |
| `word_budget` | object | `{"morning": 400, "afternoon": 200, "night": 350}` | presence of all three slots only, **not the values** |
| `sections` | array | the registry; field-by-field rules in `references/registry.md` §2 | yes, every field of every section |

**`word_budget` is not yours to change.** `lint` reads the budget from this file
and falls back to the constants only when there is no config, so lowering a number
here silently tightens `LEN001` and raising one silently defeats SKILL.md's hard
budget. `validate` will not catch it. The three values stay 400 / 200 / 350.

### The rule that matters

**`config.json` *is* the brief.** There is no other list of sections, no
hard-coded composition, no ordering table. Adding a section adds a capability;
setting `enabled: false` removes it from every slot; changing `weight` changes
the order the reader sees. So: never describe a change to the brief in prose you
do not also write into this file. If the user says "drop the industry section" and
you only say "got it", tomorrow's run reads the file and prints industry again.

### A complete valid file

Trimmed to three sections so it fits; a real one has twelve after `init`. The
script writes it with `indent=2`, `sort_keys=True`, LF endings, and a trailing
newline — match that if you edit it by hand.

```json
{
  "created_at": "2026-07-28T07:04:11",
  "sections": [
    {
      "briefs": ["morning"],
      "enabled": true,
      "id": "priorities",
      "max_items": 3,
      "params": {},
      "provider": "tasks",
      "title": "First thing today",
      "weight": 10
    },
    {
      "briefs": ["morning", "afternoon"],
      "enabled": true,
      "id": "calendar",
      "max_items": 3,
      "params": {"include_prep": true},
      "provider": "calendar",
      "title": "Today",
      "weight": 9
    },
    {
      "briefs": ["morning"],
      "enabled": true,
      "id": "research",
      "max_items": 3,
      "params": {
        "min_signal": 3,
        "topics": ["inference", "agents", "evals", "robotics"]
      },
      "provider": "research",
      "title": "Research worth your time",
      "weight": 7
    }
  ],
  "version": 1,
  "word_budget": {"afternoon": 200, "morning": 400, "night": 350}
}
```

Three constraints `validate` enforces that are easy to break by hand-editing:

1. Every slot needs at least one enabled section, or exit 1 with
   `the <slot> brief has no enabled sections`.
2. The sum of `max_items` across a slot's enabled sections must be
   ≤ `word_budget[slot] // 20` — **morning 20, afternoon 10, night 17**. Over that
   and exit 1 says `allows N items but the M-word budget fits about K`.
3. `max_items` is 1..8; `weight` is 0..10; `id` matches `^[a-z][a-z0-9-]{0,30}$`.
   `repo_activity` fails — underscores are not allowed. Use `repo-activity`.

Unknown keys are preserved and ignored. That is not a feature: a provider will
never read `"order": 1` or `"format": "compact"`, so adding one does nothing.

---

## 3. `seen.jsonl` — what has already been shown

The single most valuable file here. A brief that repeats yesterday loses the
user's trust in one day and does not get it back.

### 3.1 The record

`mark-seen` writes exactly these six keys, alphabetically ordered on disk, one
JSON object per line, append-only:

```json
{"at": "2026-07-28T07:11:42", "brief": "morning", "date": "2026-07-28", "key": "arxiv:2607.11111", "section": "research", "title": "Speculative decoding with a 1B drafter"}
```

| Field | Required | Rule | If omitted |
|---|---|---|---|
| `key` | **yes** (`--key`) | the stable key, §3.2 | argparse error, exit 2 |
| `date` | no (`--date`) | ISO date; must match `^\d{4}-\d{2}-\d{2}$` | defaults to today |
| `brief` | no (`--brief`) | `morning`, `afternoon`, or `night` | written as `""`; `seen-check` then prints `?` |
| `section` | no (`--section`) | a section `id` from `config.json` | written as `""`; `review` counts it under `(unset)` |
| `title` | no (`--title`) | truncated to 200 characters | written as `""` |
| `at` | never passed | set by the script to the run timestamp | n/a |

**Always write through `mark-seen`.** A hand-appended line missing `date` makes
`seen-check` raise `KeyError: 'date'` and die with a traceback instead of
answering the question. `validate` will flag a malformed `date` or `at`, but only
after the damage.

Pass `--section` and `--brief` every time. They cost nothing and they are the only
thing that makes `review --days 7` able to say which section produced anything.

### 3.2 The stable key — one convention per provider family

The test for a good key: **two different runs looking at the same artifact must
produce the same string.** If the key encodes your reading of the item — a slug
you invented, today's date on an external artifact, a word from your own summary —
dedup silently fails and the user sees the item twice.

Format: `<namespace>:<stable-id>`, lowercase, ASCII, no spaces, ≤ 60 characters.
`references/sources.md` §9.2 owns the full namespace table; this is the
family-by-family rule for choosing one.

| Provider family | Key form | Example | Note |
|---|---|---|---|
| `research` | `arxiv:<id>` / `openreview:<forum-id>` / `doi:<doi>` | `arxiv:2607.11111` | v1 and v2 of a preprint share one key |
| `releases` | `gh:<owner>/<repo>@<tag>` / `hfmodel:<org>/<name>` / `pypi:<pkg>@<version>` | `gh:vllm-project/vllm@v0.9.4` | a new tag is a **new** key, deliberately |
| `industry` | `price:<vendor>/<sku>` / `doc:<vendor>/<page-slug>` / `policy:<body>/<slug>` / `hw:<vendor>/<part>` | `price:acmecloud/long-context-input` | the SKU, not the article about the SKU |
| `learning` | whichever of the above fits the artifact | `doi:10.1145/3712345.3712399` | never `learning:paper-i-queued` |
| `custom-prompt` | the key of the artifact the answer rests on | `blog:acme-eng/kv-cache-blocks` | if the answer rests on nothing citable, it is not an item (Gate 4) |
| `mail`, `calendar`, `tasks`, `repos`, `health-habits`, `manual` | `<family>:<opaque-id>@<ISO date>` | `mail:t-8814ab3@2026-07-28` | the `@date` suffix is required here and forbidden above — see below |

**Why local families get a date suffix and external ones must not.** An unanswered
email must reappear tomorrow; a preprint must not. Suffixing the local key with
the brief's date means the same thread is suppressed across the morning and
afternoon brief of one day (which `references/compositions.md` §1 requires) and
resurfaces the next day on its own. An external key has no suffix, so the 30-day
window in §3.3 does the suppression.

**Two key mistakes with concrete consequences.**

WRONG
```
--key "price"
```
Diagnosis: `lint` matches seen keys as a case-insensitive **substring** of item
text. The key `price` fires `DUP001` (ERROR) on any future item containing the
word "price", including unrelated ones. Keys shorter than 8 characters or equal to
an English word poison the linter. Always namespace-prefix.

RIGHT
```
--key "price:acmecloud/long-context-input"
```

WRONG
```
--key "spec-decoding-paper-i-read-tuesday"
```
Diagnosis: nobody else produces that string, so the next run mints a second key
for the same paper and shows it again. It also breaks the 60-character budget
class of keys that stay readable in `review` output. Use the identifier the source
itself publishes; use `title:<first-6-words-hyphenated>` only when the artifact
has no identifier at all.

**One free win.** Citing a preprint in the brief as `(arxiv:2607.11111, as of
2026-07-27)` rather than as a full URL satisfies `SIG002` *and* puts the key
verbatim in the item text, which is the only way `DUP001` can see it. A body
containing `arxiv.org/abs/2607.11111` does **not** match the key
`arxiv:2607.11111` — the colon form is required.

### 3.3 The 30-day window

`SEEN_WINDOW_DAYS = 30`. Two places use it, and they differ:

| Consumer | Behaviour |
|---|---|
| `seen-check` | reads **all** records for the key, takes the one with the latest `date`, computes age. Age ≤ 30 → exit 1. Age > 30 → prints `outside the 30-day window` and exits **0** |
| `lint` | loads only records whose `date` is within 30 days into the `DUP001` set; older records are ignored entirely |

Records are never deleted. The file grows by a handful of lines a day, which is
correct: `review` and `references/review.md` read the history beyond 30 days.

### 3.4 The two commands, and using `seen-check` as a gate

```bash
python scripts/brief.py mark-seen --key "arxiv:2607.11111" \
    --title "Speculative decoding with a 1B drafter" \
    --brief morning --section research --date 2026-07-28
```

Exit 0 and prints `marked seen: <key>`. Exit 2 on a `--brief` outside the three
slots or a `--date` that is not ISO. It does not check whether the key already
exists — marking twice is harmless, since `seen-check` takes the latest `date`.

```bash
python scripts/brief.py seen-check --key "arxiv:2607.11111"
```

| Exit | Meaning | What you do |
|---|---|---|
| **0** | not in the file at all, or last shown more than 30 days ago | use the item |
| **1** | shown within the last 30 days | drop it, unless `references/sources.md` §9.3 says the fact changed — then re-show and lead with the delta |
| **2** | no state store at `--root` (run `init`) | fix the invocation, do not proceed |

**Exit 1 is not an error. It is the answer "yes".** The command is built to be a
gate, so it can be used directly in a shell condition:

```bash
python scripts/brief.py seen-check --key "gh:vllm-project/vllm@v0.9.4" \
  && echo "NEW - candidate for the brief" \
  || echo "SEEN - drop unless the fact changed"
```

Named failure mode you are about to hit: seeing exit 1, deciding the tool is
broken or the store is corrupt, and shipping the item anyway. Exit 1 means the
user already read it. One call per candidate, before you write the brief file.

Order of operations, and it is not negotiable: `seen-check` every candidate →
score and cut → write `briefs/<date>-<slot>.md` → `lint` → **then** `mark-seen`
each item that actually shipped. Marking before the cut records items the user
never saw, which suppresses them for 30 days for no reason.

---

## 4. `feedback.jsonl` — and what each signal does to the config

Four keys, append-only:

```json
{"at": "2026-07-28T18:22:03", "note": "too many papers", "section": "research", "signal": "less"}
```

`--section` must be an existing section `id` (exit 2 with the list of known ids
otherwise). `--signal` must be one of exactly four strings; anything else exits 2
with `--signal must be more, less, off, or good`. `--note` is truncated to 300
characters.

The command writes the log line **and** edits `config.json` in the same call:

| `--signal` | Effect on the section in `config.json` | Printed |
|---|---|---|
| `off` | `enabled: false` | `applied to config.json: disabled` |
| `less` | `max_items` −1 (floor **1**), `weight` −1 (floor **0**) | `applied to config.json: max_items=2 weight=6` |
| `more` | `max_items` +1 (ceiling **8**), `weight` +1 (ceiling **10**) | `applied to config.json: max_items=4 weight=8` |
| `good` | **nothing.** The registry is untouched | no `applied` line |

Two things to say out loud, because both are guessed wrong:

- **`good` is not a promotion.** It records approval for the monthly review only.
  If the user wants more of a section, the signal is `more`.
- **`less` shrinks a section; it cannot exclude a topic.** There is no topic
  filter in the script. A category exclusion is always two actions: this command,
  *and* a new line in the `## Noise` block of `state/profile.md`, which is the
  filter you actually apply at scoring time. `references/personalization.md` §5
  owns that pairing.

WRONG

> **Them:** stop showing me funding rounds
> **You:** Noted, I will leave funding news out from now on.

Diagnosis: nothing reached disk. Tomorrow's run reads `config.json` and
`profile.md`, not this conversation, so funding rounds return and the user has to
say it twice.

RIGHT

> **Them:** stop showing me funding rounds
> **You:** *(runs `feedback --section industry --signal less --note "no funding
> rounds"`, then adds `- funding rounds, valuations, acquisition rumours` to the
> `## Noise` block of `state/profile.md`)*
> Done: industry is now `max_items=1`, `weight=4`, and funding rounds are on the
> noise list. If industry has nothing but funding next week the section prints
> empty — say `off` and I will disable it.

Diagnosis of why this is right: it states the exact new values and names the next
decision instead of waiting to be asked.

---

## 5. `runs.jsonl` — one line per brief produced

**No subcommand writes this file.** `init` creates it empty; `review` counts its
lines and prints `briefs produced: N`; `validate` checks that each line is JSON
and that `at` and `date`, where present, are ISO. You append the line yourself
after `lint` exits 0.

Use this shape. Only `at` and `date` are format-checked, so the rest is
convention — follow it anyway, or `review` has nothing to report.

```json
{"at": "2026-07-28T07:14:52", "brief": "morning", "date": "2026-07-28", "path": "state/briefs/2026-07-28-morning.md", "words": 382, "sections_rendered": 5, "sections_expected": 6, "items": 9, "gaps": ["mail"], "agents": 4, "lint": "pass"}
```

| Field | Why it is worth a line |
|---|---|
| `words` / `sections_rendered` | trend: a brief drifting toward the budget ceiling every day means the registry is over-stuffed, not that the news got heavier |
| `sections_expected` minus `sections_rendered` | how often a provider produces nothing — the evidence for turning a section off |
| `gaps` | which adapter is chronically unreachable, so you propose a lower rung instead of failing silently again |
| `agents` | the fan-out actually used against the peak of 5 in `CONCURRENCY.md` §7 |
| `lint` | proof Gate 3 ran; a run with no `lint` field is a run that skipped the gate |

What it is for: `references/review.md` answers "did this desk earn its slot" from
`runs.jsonl` plus `seen.jsonl`, and neither question is answerable from the brief
files alone. Do not put item text or third-party names in here — that belongs in
`seen.jsonl` and the brief itself.

---

## 6. Date and time rules

ISO-8601, always, in state and in every brief. `references/formatting.md` rule
`FMT004` enforces it in the output; `validate` enforces it in the logs.

| Thing | Exact format | Regex the script applies | Example |
|---|---|---|---|
| A date field (`date`) | `YYYY-MM-DD` | `^\d{4}-\d{2}-\d{2}$` | `2026-07-28` |
| A timestamp field (`at`, `created_at`) | `YYYY-MM-DDTHH:MM:SS` | `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$` | `2026-07-28T07:14:52` |
| A brief filename | `<YYYY-MM-DD>-<slot>.md` | slot read from the basename | `2026-07-28-morning.md` |
| A time inside a brief | 24-hour `HH:MM`, zone named once at the top | — | `14:00-15:00` |

Rejected, with the consequence:

| Wrong | Why it breaks |
|---|---|
| `2026-07-28T07:14:52Z` or `+01:00` | fails `ISO_STAMP`; `validate` exits 1. Timestamps here are **local, naive** — the timezone lives in `profile.md` |
| `2026-07-28 07:14:52` (space) | fails `ISO_STAMP`. The `T` is required |
| `2026-07-28T07:14:52.318` | fails `ISO_STAMP`. Seconds precision, no microseconds |
| `28/07/2026` | `mark-seen --date` exits 2: `must be an ISO date like 2026-07-28` |
| `07/28` or `28 July` inside a brief | `FMT004` warns; `lint` exits 1 |
| `tomorrow`, `this week`, `recently` | `SIG003` warns. A brief is read again from `briefs/` next month |
| `brief-2026-07-28.md` | the slot is still found (`morning` is absent, so no slot at all) → `LEN002` fires with `cannot tell which brief this is`. Name the file `<date>-<slot>.md` |

---

## 7. Subcommand reference

Global flag: `--root <dir>`, default `state` **relative to the current
directory**. Run every command from the skill directory or pass an absolute
`--root`. `explain`, `list-rules`, and `self-test` do not need a store; every
other command exits 2 with `no state store at <path>` if `config.json` is absent.

| Command | Required flags | Optional | Writes | Exit codes |
|---|---|---|---|---|
| `init` | — | — | `config.json`, `profile.md`, three `.jsonl`, `briefs/` | `0` always |
| `list-sections` | — | `--brief <slot>` | nothing | `0`; `2` bad slot or no store |
| `add-section` | `--id --title --provider --briefs --max-items --weight` | `--params <json>` `--question <text>` | `config.json` | `0`; `2` any validation problem (one `error:` line each), bad JSON in `--params`, or no store |
| `disable-section` | `--id` | `--enable` (turns it back on) | `config.json` | `0`; `2` unknown id or no store |
| `plan` | `--brief <slot>` | — | nothing | `0`; `2` bad slot or no store |
| `lint` | `<path>` | `--warn-ok` `--no-config` `--no-seen` | nothing | `0` clean; `1` any ERROR, **or** any WARN without `--warn-ok`; `2` file not found |
| `mark-seen` | `--key` | `--title --brief --section --date` | appends `seen.jsonl` | `0`; `2` bad slot, non-ISO date, or no store |
| `seen-check` | `--key` | — | nothing | `0` unseen or older than 30 days; `1` seen inside 30 days; `2` no store |
| `feedback` | `--section --signal` | `--note` | appends `feedback.jsonl` **and** edits `config.json` | `0`; `2` unknown section, signal outside the four, or no store |
| `review` | — | `--days N` (default `7`) | nothing | `0`; `2` no store |
| `validate` | — | — | nothing | `0` valid; `1` one or more problems listed; `2` no store |
| `list-rules` | — | — | nothing | `0` |
| `explain` | `<RULE_ID>` | — | nothing | `0`; `2` unknown rule id |
| `self-test` | — | — | a temp dir it deletes | `0` all pass; `1` any failure |
| *(no subcommand)* | — | — | nothing | `2`, prints help |

Two exit codes people misread:

- **`lint` exits 1 on warnings alone.** Gate 3 requires exit 0, so a brief with
  three WARNs is not shippable. Fix the brief. `--warn-ok` exists for triage
  while drafting, not for the final gate.
- **`seen-check` exit 1 is a successful answer**, not a failure. §3.4.

`validate` also prints a `NOTE:` when `profile.md` still contains `<slots>`. That
is a note, not a problem — a fresh store still exits 0. Act on it anyway: an
unfilled profile means the brief is tuned to nobody.

---

## 8. Common queries, as commands

**Has this been shown already?** One call per candidate, before ranking.

```bash
python scripts/brief.py seen-check --key "gh:vllm-project/vllm@v0.9.4"
# exit 0 -> usable; exit 1 -> drop unless the fact changed (sources.md §9.3)
```

**What did I show last week, and which section carried it?**

```bash
python scripts/brief.py review --days 7
# prints "items shown: N", a per-section count, the last 8 feedback lines,
# and "briefs produced: N" from runs.jsonl
```

**Which sections are enabled for the night brief, in reading order?**

```bash
python scripts/brief.py list-sections --brief night
# note: this lists sections assigned to the slot INCLUDING disabled ones,
# which are marked DISABLED at the end of the row
python scripts/brief.py plan --brief night
# enabled only, ordered by weight, with the caps, the provider families,
# the agent count, the return schema, and the 16h freshness window
```

Use `plan` when you are about to assemble; use `list-sections` when you are about
to reconfigure.

**Is the registry valid?**

```bash
python scripts/brief.py validate
# exit 0 -> "state is valid: 12 sections, 3 slots"
# exit 1 -> one line per problem: bad provider, over-stuffed slot,
#           corrupt JSONL line, non-ISO date or timestamp
```

**Is the script itself intact after an edit?**

```bash
python scripts/brief.py self-test
# 117 cases, 117 passed, 0 failed / RESULT: PASS
```

**Why did the linter say that?**

```bash
python scripts/brief.py explain DUP001
python scripts/brief.py list-rules      # all 21
```

---

## 9. Schema evolution

Additive only. Three rules, and they exist because the store outlives every
version of this skill.

1. **Add keys; never rename or remove one.** A record written six months ago must
   still load. `store.read()` parses each line independently, so a new key on new
   lines is invisible to old readers.
2. **A missing key is unset, never an error.** Every consumer in the script uses
   `rec.get(...)` with a default: a `seen.jsonl` line with no `section` counts as
   `(unset)` in `review`; a section with no `enabled` counts as enabled. Write new
   code the same way. The one exception is a hand-written `seen.jsonl` line with no
   `date`, which crashes `seen-check` — so §3.1's rule stands: write through
   `mark-seen`.
3. **Bump `version` only when a reader must change.** `validate` requires
   `version == 1`. Changing it to `2` makes every existing store fail validation,
   so it is a migration, not an edit.

A corrupt line does not take the file down. `store.read()` turns an unparseable
line into `{"_corrupt": true, "_line": N, "_raw": "..."}`; `review` and `lint`
skip those, and `validate` reports `seen.jsonl line 4 is not valid JSON: {not json`
and exits 1. Fix the line, do not truncate the file.

Deliberately **not** in the schema, so do not add them: an `order` field on a
section (order is `weight`), a `format` field (that is
`references/formatting.md`), a topic denylist in `config.json` (that is the
`## Noise` block of `profile.md`), or a "read" flag on a brief file.

Known drift from `references/conventions.md` §5, stated so you do not "fix" it into
incompatibility: records here carry `at`, not `created_at`, and carry no `id` or
`source` field. `key` plus `at` is the identity. Leave it.

---

## 10. Privacy, and why `state/` is not committed

Gate P, from `references/conventions.md` §3. `state/` is gitignored in every desk, and
this desk is one of the two with the strongest reason.

What actually accumulates in these files:

| File | What ends up in it |
|---|---|
| `seen.jsonl` | `title` strings copied from mail subjects and calendar events — which means colleagues' and customers' names, meeting topics, and sometimes a deal or an incident name |
| `briefs/*.md` | third-party names in the mail and calendar sections ("Dana is blocked on the deploy window"), internal repo and branch names, task ids |
| `profile.md` | the user's role, projects, working hours, and interests |
| `feedback.jsonl` / `runs.jsonl` | section ids and counts only — the two files safe to show someone |

Rules that follow:

1. **Never commit `state/`, never paste a brief into a web search, never send a
   `seen.jsonl` title to an external service.** If a source-family agent needs
   context, pass the ranked interests, the project names with their news
   criteria, and the noise list — not the file, and not the role line if it
   contains employer detail (`references/personalization.md` §10).
2. **Keep third-party identity out of keys.** `mail:t-8814ab3@2026-07-28` is
   right; `mail:dana-lopez-deploy-window@2026-07-28` is wrong, because keys are
   printed by `seen-check` and `review` and get quoted into shell commands and
   transcripts. Prefer the adapter's opaque id; fall back to a slug of the
   subject; never the person's name or address.
3. **Keep the `title` field short and factual.** It is truncated at 200
   characters and never printed by `seen-check`, but it is stored forever. A
   subject line is acceptable. A quoted sentence from someone's private message
   is not.
4. **No third-party profiles.** Do not add sections or profile lines that
   accumulate what a specific colleague, customer, or family member is doing.
   Track artifacts, not people.
5. **`briefs/` is the user's archive, not a shared one.** If they ask for a brief
   somewhere else, hand them the text and let them move it. Gate 5: this desk
   sends nothing.
