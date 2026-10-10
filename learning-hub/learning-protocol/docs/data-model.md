# Persistent Data Model

Learning Protocol keeps source truth, plans, learner evidence, and conversation summaries in separate artifacts so one cannot silently overwrite another.

## Core objects

| Object | Purpose | What it must not contain |
|---|---|---|
| Learner profile | goals, constraints, preferences, accessibility needs, declared background | unverified mastery claims |
| Source manifest | authority, version, hashes, rights, locators, conflicts, security findings | learner progress |
| Curriculum | topic graph, outcomes, prerequisites, mastery gates, source links | calendar commitments or scores |
| Roadmap | learner-specific sequence, milestones, effort ranges, target dates, risks | source text copied wholesale |
| Progress | current topic statuses and links to evidence | invented completion or overwritten history |
| Evidence | a dated performance artifact, support used, score/result, stage, source version | vague statements such as “understood” |
| Review queue | due retrieval items, interval/ease, last quality | final mastery decisions by itself |
| Misconception log | recurring error model, examples, intervention, status | labels about intelligence/personality |
| Session receipt | bounded summary and exact next action | full raw transcript unless intentionally retained |
| Project record | milestones, artifacts, rubric evidence, decisions, review | untraceable agent-generated completion claims |
| Program knowledge | maintained competencies, themes, lexicon, projects, source and rights metadata | learner-specific status or copied copyrighted inventories |
| External tutor report | bounded proposed activity/evidence handoff from another AI | automatic mastery or unreviewed state mutation |

## Evidence ladder

`recognition → recall → explanation → guided-execution → independent-execution → transfer → delayed-retention`

Status and evidence stage are distinct. A learner may be in remediation while retaining earlier valid evidence. Durable mastery requires passing transfer and delayed-retention evidence under the relevant gate.

## Stable identifiers

- Keep topic IDs stable when wording changes but meaning does not.
- Version source locators and curriculum definitions.
- Never reuse evidence IDs.
- When a source changes, set affected topics `review_required`; do not delete historical evidence.

## Atomicity and audit

Bundled scripts write JSON atomically and create backups for existing state files. For multi-process deployments, place the workspace on storage that supports atomic rename and add a host-level lock; the standard scripts are designed primarily for one active learning process per workspace.

External tutor imports additionally use a workspace lock, deterministic evidence
IDs, report hashes, and an import ledger. A retry is idempotent. The import log
is committed after state writes so an interrupted retry repairs missing writes
without duplicating evidence.
