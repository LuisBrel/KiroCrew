# Conventions the briefing references rely on

The references used to point at `CONVENTIONS.md` (once `desks/CONVENTIONS.md` in the
agents repository). That file was never copied into this app, so nine pointers led
nowhere. This file restates the five sections they cite. Each one is
**reconstructed from how these references use it**. The original text was not
available when this was written on 2026-10-01 (R12-B), so where a rule appears
both here and in a reference, the reference wins.

## §3 Gate P — personal data stays local

- `state/` and the app's `data/` are git-ignored and never committed.
- Inbox, calendar, task and profile content never goes into an external search, and
  never into a subagent prompt that will itself reach the web.
- The local and work families (`mail`, `calendar`, `tasks`, `repos`, `health-habits`,
  `manual`) are read inline by the orchestrator, never by a subagent.

**Gate C**, its companion: employer-internal detail never goes into an external
prompt. That covers unreleased product names, internal metrics, customer names and
internal systems.

## §4 Evidence words

Guessed, inferred and verified are three different words. Every claim uses the one
that is true. A number with no retrieved source does not appear (Gate 4).

## §5 State and schema

- State lives in this skill's `state/` folder. `brief.py` resolves it from its own
  location, never from the working directory. Engine output lives in the app's
  `data/` folder.
- JSONL records are append-only.
- Schema changes are additive: add keys, never rename or remove them.
- Known drift, kept on purpose: `seen.jsonl` records carry `at` (not `created_at`)
  and no `id` or `source`. `key` plus `at` is the identity.

## §6 The adapter ladder

| Rung | What it is |
|---|---|
| 1 | An adapter or API for the source, authorised this session |
| 2 | A browser driving the source's own UI (ego-browser) |
| 3 | Read-only fetch of public pages and feeds, plus local files |
| 4 | Nothing but what the user pastes |

- Probe for the highest rung available and cite the host you actually reached.
- A section that degrades prints its gap and names the rung it reached:
  `no mail access this session (Rung 3)` means the session ran at Rung 3, so mail
  had no adapter.
- Never degrade silently. That is how a user ends up believing an unread inbox was
  clear.

## §7 The orchestrator keeps the judgment

Subagents return candidates in the fixed schema. Scoring, ranking, dedupe against
`seen.jsonl` and the final cut are done by the orchestrator, because only it holds
the profile and the history.
