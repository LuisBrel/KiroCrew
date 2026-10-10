---
name: governed-ledger
description: >-
  Run governed learning sessions in KopfSprung workspaces: full lifecycle
  (start, submit, evaluate, confirm/reject, complete/abandon) with a
  hash-chained tamper-evident journal. Model evaluations are PROPOSALS — only
  user-confirmed passes become capability evidence in progress.json and seed
  spaced reviews. Use whenever real learning progress must be recorded,
  not just course material produced.
---

# Governed Ledger (learning sessions)

Single home of the learner-side session lifecycle. Course production
(compiler, artifacts, QA) is upstream and unaffected; this ledger is where
*attempts become evidence*.

## The one rule

**Model judgments are proposals.** An assistant may `evaluate` an attempt,
but the score only counts after the learner explicitly runs `confirm`.
`reject` records the learner's reason and never writes capability evidence.
Only a confirmed `passed` result satisfies capability and mastery gates;
confirmed `partial` or `not_passed` results may be retained as non-passing
evidence. Provisional evaluations are not promoted to `progress.json` at
session close; the close report counts them as discarded while the journal
and derived state retain the audit history. Mastery gates (`transfer-ready`,
`mastered-pending-retention`, `mastered`) require **user-confirmed** passing
evidence.

## Commands

Canonical entrypoint: `python3 aion.py session-lifecycle --workspace <ws> <cmd>`.
The underlying implementation is `scripts/session_lifecycle.py`.

| Step | Command | Notes |
|------|---------|-------|
| Open | `start --objective "..." --topic <id> [--topic ...]` | one open session per workspace |
| Submit work | `submit --topic-id T --stage recall --text "..."` *(or `--artifact path` — exactly one)* | sha256 recorded; text ≤ 20,000 characters |
| Model evaluates | `evaluate --attempt-id A --score 0.85 --confidence 0.7 --stage explanation` | `[0.00, 0.30)` → `not_passed`; `[0.30, 0.60)` → `partial`; `[0.60, 1.00]` → `passed`; status stays `provisional` |
| Learner decides | `confirm --attempt-id A` / `reject --attempt-id A --reason "..."` | confirm records user confirmation and writes confirmed evidence when topic/stage are available; reject records the reason and writes no capability evidence |
| Close | `complete --note "..."` or `abandon --reason "..."` | provisional count is reported as discarded; journal/state retain the audit history |
| Inspect | `status` · `verify` | verify re-walks the journal chain; non-zero exit on tampering |

Stages: recognition → recall → explanation → guided-execution →
independent-execution → transfer (+ delayed-retention for mastery).

## Submission and journal contract

`submit` requires exactly one of inline `--text` or `--artifact`. Text is
limited to 20,000 characters. Artifact mode requires an existing regular file
of at most 10 MiB. The attempt hash is SHA-256 over UTF-8 text or the artifact
bytes, and `response_bytes` records the bounded size. Artifact content is
hashed at submission time; later file changes do not rewrite the journal.

Each `ledger/journal.jsonl` line has `seq`, `ts`, `type`, `data`, `prev_hash`,
and `hash`. The hash is the lowercase SHA-256 hex digest of
`seq|ts|type|json.dumps(data, sort_keys=True, ensure_ascii=False)|prev_hash`.
The first `prev_hash` is empty; every later event uses the previous event's
`hash`. `verify` recomputes both the event hashes and the links, prints
`{"events": ..., "ok": ..., "problems": [...]}`, and returns exit code 0
only when the chain is intact.

## Files

- `ledger/journal.jsonl` — append-only, hash-chained events (source of truth)
- `ledger/state.json` — derived snapshot (rebuilt automatically)
- `progress/progress.json` — capability record; confirmed evidence carries `"confirmed": true`
- Schema: `schemas/ledger-session.schema.json` (derived session/ledger state and journal events)

## Assistant etiquette

1. Never fabricate confirmations. If the learner is absent, leave evaluations provisional.
2. When the learner says "that's right" / "correct", run `confirm` with their attempt id.
3. Surface `status` at session start; run `verify` if anything looks off.
4. Manual evidence (outside a session) should use `progress_cli.py evidence --confirmed` only when the learner personally verified it.
