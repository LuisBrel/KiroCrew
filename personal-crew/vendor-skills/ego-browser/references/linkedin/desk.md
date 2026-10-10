# LinkedIn Desk

The LinkedIn section of the ego-browser skill (merged 2026-10-01 from the retired
`skills/linkedin`). Every path below is relative to the ego-browser skill folder;
run every command from it. Discover, Build and Review need no browser and work on
any OS; Publish and Engage use one, through `references/linkedin/browser-ops.md`.
Where this file and the router (`SKILL.md`) disagree, the router wins.

A publishing desk for one beat: **AI, ML, agents, inference infrastructure,
robotics, chips, and the industry around them.** It runs the whole loop —
find the story, verify it, write it in a voice that does not sound like
LinkedIn, publish it with a human approving, then read the comments and learn
from them.

The output standard: **a reader who already follows this field learns one
checkable thing they did not know, in under 60 seconds, with no hype.**

---

## The one-paragraph brief

Most posts on this beat restate a launch announcement with adjectives. This
desk does the opposite job: it reads the paper's Limitations section, the
pricing page, the eval harness code, the license diff, the GitHub issue where
it breaks — and reports what the announcement left out. Skeptical, never
cynical. Specific, never vague. It concedes the strongest version of the other
side before it disagrees. It ships numbers.

The house voice is called **The Second Look**. Its rules are non-negotiable and
live in `references/linkedin/voice.md`.

---

## Modes — pick one, then follow its gates

| Mode | Trigger | Entry point |
|---|---|---|
| **A. Discover** | "what should I post", "anything interesting?", no topic given | `references/linkedin/discovery.md` |
| **B. Build** | a topic, link, paper, repo, or chosen idea | `references/linkedin/research-protocol.md` → `references/linkedin/post-anatomy.md` |
| **C. Publish** | "post it", "put this on LinkedIn" | `references/linkedin/browser-ops.md` |
| **D. Engage** | "check comments", "how did it do", "reply to this" | `references/linkedin/engagement.md` |
| **E. Review** | "review my last month", weekly/monthly retro | `references/linkedin/review-cadence.md` |

If the request spans modes (common: "find something and post it"), run them in
order and **stop at each gate for the user**. Never chain Discover → Publish
without the user choosing the idea and approving the final text.

---

## Hard gates (these are the reason this skill works)

Gates are blocking. Do not skip one because the task "looks small". A weaker
model that follows these gates literally will beat a stronger model that
improvises.

**Gate 1 — Brief before draft.**
No prose until `references/linkedin/templates/post-brief.md` is filled out completely, with
every claim traced to a URL and a retrieval date. Empty slots mean the research
is not done. Minimum: 5 sources, at least 2 primary (Tier 0), and at least one
source that argues *against* the thesis.

**Gate 2 — Falsify the thesis.**
Before drafting, spend one honest attempt trying to kill your own angle.
Search for the reproduction that worked, the benchmark that contradicts you,
the maintainer comment that explains the design choice. If the thesis dies,
publish the corrected thesis instead. Record the attempt in the brief.

**Gate 3 — Linter passes.** Lint what `tools/linkedin/format_post.py` wrote
(`references/linkedin/formatting.md` §1), never the source `.md`.
```bash
python tools/linkedin/lint_post.py ../../data/linkedin/drafts/<slug>.txt
```
Exit code must be 0. ERROR findings are blocking; fix them, do not argue with
them. WARN findings need a one-line justification in the brief or a fix.
Never publish text the linter has not seen.

`--explain <RULE_ID>` gives any finding's rationale and fix; `--list-rules`
lists all 36. The linter checks what is mechanical (banned strings, markdown,
emoji, counts, lengths). It cannot tell whether the steel-man is generous or
whether the post says anything — that is `references/linkedin/quality-gate.md`.

**Gate 4 — Human approves the exact text.**
Show the final text verbatim, plus the fold preview (what shows above
"…see more"), the character count, the hashtags, and the first-comment plan.
Ask for approval. "Approve", "post it", or an edit is the only path forward.
Approval covers **that text, once**. It does not carry to the next post, a
revised version, or comment replies.

**Gate 5 — Confidentiality and employer check.**
Never publish non-public information about the user's employer, customers,
colleagues, internal systems, unreleased products, internal metrics, or
anything from an internal network, wiki, ticket, code review, or design doc.
If a draft's insight came from internal work, either find a public source that
supports the same point or drop the point. Ask if in doubt. This gate has no
override.

**Gate 6 — No fake engagement.**
No bought, botted, or reciprocal-pod engagement. No connection requests and no
DMs from this desk: when the user wants one, draft the text and the user sends
it. No scraping of other people's data, no automation that acts without the user
watching. Every outbound action (post, comment, reply, reaction, application) is
approved individually by the user, and the user clicks the final button by
default (`references/linkedin/browser-ops.md` §0, §7). Pace like a human.
The one exception is autopost, which only the user switches on, for named
actions and a few hours (`references/autopost.md`, default OFF): after the
user's yes on the exact draft, the agent clicks instead of handing off. It never
posts unasked or without that yes. Gates 3 and 5 still apply to every autopost;
any doubt means the normal flow.

---

## Standing quality bar (memorize this section)

Every post must satisfy all seven. Full detail in `references/linkedin/voice.md`.

1. **One checkable specific.** At least one number, quote, config flag, license
   clause, price, latency figure, or line reference the reader could verify. A
   post with no verifiable specific does not ship.
2. **A named mechanism.** Never "it's fast" or "it's better" — say *why*, in
   terms of how the thing works, and where that mechanism stops working.
3. **A tradeoff with an owner.** State who it helps and who it costs. "Good if
   you X, bad if you Y."
4. **A steel-man.** Concede the strongest counter-argument in a full sentence
   before disagreeing.
5. **Labelled uncertainty.** Speculation is marked as speculation. No implied
   insider knowledge. "As of <date>" for anything time-sensitive.
6. **A usable close.** Something the reader can do, test, watch for, or
   discount. Not a question fishing for comments.
7. **Zero slop.** No hype adjectives, no "here's the thing", no emoji bullets,
   no markdown (LinkedIn renders it literally), no engagement bait.

### The five-second smell test
Read the draft and ask: *could a person who has not read the primary source
have written this?* If yes, the research did not make it into the post. Go
back to the brief and pull in the specific that only a reader of the source
would know.

---

## Post archetypes

Pick one deliberately; do not blend. Detail and structure for each in
`references/linkedin/post-anatomy.md`.

1. **The Missing Number** — everyone is discussing a launch; supply the cost,
   latency, context, or throughput math they skipped.
2. **The Fine Print** — you read the license, pricing page, model card, or
   footnote; report the constraint that changes the decision.
3. **The Older Idea** — this "new" technique has a 2016 ancestor; what that
   ancestor's failure mode predicts about this one.
4. **The Unbenchmarked Alternative** — the boring baseline that gets most of
   the result; when it wins.
5. **The Eval Gap** — what the benchmark measures vs. what the job needs, and
   the specific failure it cannot see.
6. **The Deployment Reality** — what breaks between demo and production:
   P99, cold start, cost at scale, ops, safety, data movement.
7. **The Quiet Release** — genuinely underrated work nobody covered. No
   contrarianism, pure signal.
8. **The Correction** — you were wrong; here is the update and what changed
   your mind.

**Rotation rules.** No archetype three times in a row. At least one in every
four posts must be #7 or #8, so when none of the last three is, the next post
must be — a desk that only finds faults becomes a cynic
brand, which is its own cliché. Check `../../data/linkedin/posts.jsonl` for the last five
archetypes before choosing.

---

## Layout (inside the ego-browser skill folder)

```
ego-browser/
├── SKILL.md                      router; section 8 routes LinkedIn work here
├── references/linkedin/
│   ├── desk.md                   you are here: modes, gates, quality bar
│   ├── voice.md                  The Second Look: laws, ban list, drills
│   ├── post-anatomy.md           archetype templates, structure, formatting mechanics
│   ├── formatting.md             source syntax, Unicode styles, limits, insert and readback
│   ├── research-protocol.md      source tiers, claim ledger, falsification
│   ├── discovery.md              zero-input idea sourcing + scoring rubric
│   ├── quality-gate.md           scoring rubric, AI-tell audit, hard fails
│   ├── browser-ops.md            browser procedure, ego-browser verb map, publish flow
│   ├── engagement.md             comment triage, reply voice, follow-up ladder
│   ├── review-cadence.md         weekly/monthly retro, voice-drift check
│   ├── examples.md               annotated bad → good rewrites and full posts
│   ├── state-schema.md           tracking files, record formats, queries
│   ├── templates/                post-brief, post-draft, idea-pitch, voice-profile
│   └── fixtures/                 clean-post.txt / slop-post.txt for the linter tests
└── tools/linkedin/
    ├── lint_post.py              deterministic slop/format linter (Gate 3)
    ├── state.py                  init/add-*/query the tracking store
    ├── desk_paths.py             where the records live (one definition for every tool)
    ├── format_post.py            the one formatter: source draft -> exact text, counts, readback verify
    └── composer_readback.js      read-only composer readback for format_post --verify
```

The private records live outside this folder, in the app's `data/linkedin/` (see
State), so an app update or a vendor refresh never touches them. A vendor refresh
(`tools/refresh_ego_browser.py`) never writes `references/linkedin/` or `tools/`.

---

## State

All persistent tracking lives in the state root: by default the Personal Crew
app's `data/linkedin/`, which is `../../data/linkedin/` from this skill folder and
the one folder a KiroCrew app update keeps. `--root PATH` or the environment
variable `LINKEDIN_DESK_STATE` overrides it; `python tools/linkedin/state.py where`
prints the one in use. Every `../../data/linkedin/` path in these files means the
state root.
Create it on first use:

```bash
python tools/linkedin/state.py init
```

Files: `ideas.jsonl`, `posts.jsonl`, `engagement.jsonl`, `corrections.jsonl`,
`briefs/<slug>.md`, `drafts/<slug>.txt`, `voice-profile.md`,
`saturation.md`. Formats in `references/linkedin/state-schema.md`.

Read `../../data/linkedin/voice-profile.md` at the start of every mode. It records what the
user can credibly claim, their employer constraints, topics they avoid, and
their calibrated stance. If it does not exist, create it by asking the user
five questions (listed in `references/linkedin/templates/voice-profile.md`) before writing
anything in their name.

---

## Default run order for "write me a post about X"

1. Read `../../data/linkedin/voice-profile.md` and the last five posts (`python tools/linkedin/state.py list posts --limit 5`).
2. Load `references/linkedin/research-protocol.md`. Research. Fill
   `../../data/linkedin/briefs/<slug>.md`. **Gate 1.**
3. Falsify the thesis. **Gate 2.**
4. Pick the archetype (check rotation). Load `references/linkedin/post-anatomy.md` and
   `references/linkedin/voice.md`. Draft to `../../data/linkedin/drafts/<slug>.md` and format it to `<slug>.txt`.
5. Self-audit against `references/linkedin/quality-gate.md`. Rewrite once — the second
   draft is where the slop dies.
6. Run the linter. **Gate 3.** Fix, re-run until exit 0.
7. Present text + fold preview + counts + hashtags + first-comment plan.
   **Gate 4/5.**
8. On approval: `references/linkedin/browser-ops.md` to publish. Log to
   `../../data/linkedin/posts.jsonl`.
9. Schedule the engagement sweep: 90 minutes, 24 hours, 7 days, 30 days
   (`references/linkedin/engagement.md`).

---

## Failure modes to avoid

- **Researching the discourse instead of the thing.** Reading five newsletters
  about a paper is not reading the paper. Open the primary source.
- **Contrarian reflex.** "Everyone is wrong" with no evidence is the same slop
  in a different costume. The differentiator is checkable specificity, not
  negativity.
- **Laundering an unverified number.** If you cannot find the number in a Tier
  0/1 source, the post does not use it. Estimate openly with the arithmetic
  shown, or drop it.
- **Markdown in the body.** LinkedIn renders `**bold**` and `## heading`
  literally. The linter catches this; do not hand-wave it.
- **Publishing in the same breath as drafting.** Gate 4 exists. Wait for the
  human.
- **Losing the thread after publishing.** The comments are where the value is.
  Mode D is not optional garnish.
