# Operating rules

Moved verbatim from SKILL.md on 2026-10-01 (R12-B) when SKILL.md became a router.
Nothing here was reworded; `tests/test_skill_router.py` checks that every rule
sentence from the old SKILL.md still exists in SKILL.md or in `references/`.

## Provider lifecycle boundary


The former Monitoring MCP is retired. Its evening-review, follow-up, and mutual-
calendar tools must not be invoked or automatically reinstalled. Compose each
section from the read capabilities actually available in the current authorized
session or explicitly supplied source material. Unread mail, calendars, tasks,
and activity must be marked unavailable, not empty or complete. The bundled brief
engine is separate source; its presence is not evidence of a running scheduler,
authorized account, provider acceptance, or successful delivery. Historical
provider observations below remain dated observations, not current live checks.

Three briefings a day, each answering a different question. Same engine,
different composition — and the composition is **data, not code**, so sections
can be added, removed, reordered, or muted without editing the skill.

The output standard: **the user reads it once, top to bottom, without scrolling
back — and it tells them at least one thing they would have missed.**

A brief that only restates what the user already knows has failed, even if every
fact in it is correct. Novelty and consequence are the product; completeness is
not.

---

## The section registry — how this scales


A brief is a list of **sections**, each declared in `state/config.json`:

```json
{
  "id": "research",
  "title": "Research worth your time",
  "provider": "arxiv+hf+openreview",
  "briefs": ["morning"],
  "max_items": 3,
  "weight": 8,
  "enabled": true,
  "params": {"topics": ["inference", "robotics", "evals"], "min_signal": 3}
}
```

To add a capability you add a section, not a code path. `references/registry.md`
defines every field, the eleven built-in providers, how to write your own, and
the fallback when a provider is unavailable. Adding a section is a Mode B
conversation, and `scripts/brief.py add-section` validates it.

Built-in providers: `research`, `releases`, `industry`, `mail`, `calendar`,
`tasks`, `repos`, `learning`, `health-habits`, `custom-prompt`, `manual`. The
last two are the escape hatches — `custom-prompt` runs a user-written question
against the source set, `manual` just holds text the user maintains themselves.

**Every section degrades independently.** If the mail provider has no adapter
this session, its section prints `— no mail access this session (Rung 3)` and the
brief still ships. A brief that fails because one source is down is a brief the
user stops trusting.

---

## The gates


**Gate 1 — Freshness and attribution.**
Every factual item carries a source and an as-of date. Anything older than the
window for its brief is dropped, not padded. Never present a cached item as new:
`state/seen.jsonl` records what has already been shown, and repeats are silently
dropped unless the item genuinely changed — in which case say what changed.

**Gate 2 — Signal, not headlines.**
Every item must state a **consequence**, not just an event. "X released Y" is not
an item. "X released Y; it changes the cost math for Z if you're doing W" is.
Items that cannot carry a consequence get cut, not softened. Scoring rubric in
`references/sources.md` §2 — an item scoring under 3/6 does not appear.

**Gate 3 — Linter passes.**
```bash
python scripts/brief.py lint state/briefs/<date>-<slot>.md
```
Exit 0 required. Checks length budget, section order, undated claims, source
coverage, banned slop, duplicate items against `state/seen.jsonl`, and empty
sections that should have been dropped.

**Gate 4 — No invented facts, ever.**
This is the gate that matters most, because a brief is trusted by default and
read fast. If a number, date, or quote is not in a retrieved source, it does not
appear. No "approximately", no interpolation, no remembering. When a source could
not be reached, say `unavailable`, never guess. If a section produced nothing,
print nothing and note the gap at the end.

**Gate 5 — Nothing outbound.**
A brief is read-only. It never replies to mail, never accepts an invite, never
posts, never closes a ticket. It may *propose* those, and the relevant desk's
approval gate handles them.

---

## Formatting


Briefs are read in a terminal or a note app, in under 90 seconds. Full rules in
`references/formatting.md`.

- Section headers as short plain lines. No nested bullets beyond one level.
- One line per item where possible; two if the consequence needs it.
- Numbers and times in the item, not in a footnote. ISO dates always.
- Times in the user's timezone with the zone named once at the top.
- No emoji. No ASCII art. No horizontal rules between every section.
- No "Good morning!" greeting, no sign-off, no "hope you have a great day".
- Never bold more than one thing per section — if everything is emphasized,
  nothing is.
- **Deltas over states.** "3 new since 22:00" beats "you have 47 unread".

---

## Fan-out budget


This is the desk where fan-out genuinely earns its cost: source families are
independent and each returns a capped list.

- **One agent per source family**, max **5** concurrent, max **12** per run.
- Each agent gets a hard schema: max items, max characters per field, JSON only,
  no narration. Contracts in `references/sources.md` §6.
- Large output goes to disk; agents return a path and a one-line summary.
- Pipeline, do not barrier: render each section as its source family lands
  instead of waiting for every family to return.
- Scoring, ranking, dedup against `seen.jsonl`, and the final cut are done **by
  the orchestrator**, never by a subagent: only the orchestrator has the profile
  and the history.
- If a family returns null, print the gap. Never imply coverage you did not get.

Follow the concurrency rules stated above, and the full budget in
`references/CONCURRENCY.md`, when changing any of this. The shared
source-repo conventions are maintained separately from the installed skill.

---

## Failure modes


- **The newsletter trap.** Restating headlines with no consequence. Gate 2.
- **Padding to fill a section.** An empty section is information; filler is not.
- **Repeating yesterday.** `seen.jsonl` exists for this. Check it.
- **Three briefs that read identically.** Different questions, different tenses.
- **Yesterday's plan as today's news.** Calendar items already known are not
  items; the *change* is the item.
- **Fabricating a number to make an item land.** Gate 4. No override.
- **Growing without bound.** Every new section displaces an old one. Enforce the
  word budget; ask the user what to cut.
- **Ignoring feedback.** If the user says "stop showing me funding rounds", that
  goes in `state/config.json` immediately, not just in the conversation.
