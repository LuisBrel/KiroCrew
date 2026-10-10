---
name: wayfinder
description: "Coordinate planning modes for direction, specification, tickets and issue triage; share one context and approval contract without executing the build."
disable-model-invocation: true
---

# Planning workflow

Read `references/planning-contract.md` once. Load only the requested mode:

- **Direction:** name the destination and decisions blocking it. Keep one map
  indexing decision records; record unresolved scope without inventing tickets.
- **Specification:** synthesize existing context into problem, scope, stable
  requirement IDs, behavior, acceptance criteria, test boundaries and exclusions.
- **Tickets:** turn requirements into independently verifiable vertical slices.
  Record blockers; use expand/migrate/contract for cross-cutting compatibility work.
- **Triage:** read the full issue/PR and prior discussion, verify reported behavior
  where safe, then propose a category/state and an evidence-backed brief using
  `references/agent-brief.md`; check `.out-of-scope/` first, per
  `references/out-of-scope.md`.

Use `grilling` only for unresolved human decisions. Use `codebase-design` only
for an architecture or domain decision. Never rerun discovery already captured
in the current context record. `implement` receives the accepted plan; planning
completion is not implementation completion.

Every mode defaults to a local draft. Creation, commenting, labeling, closing,
assigning, or publishing on a tracker requires the exact action and payload to
be authorized. Follow existing tracker labels rather than inventing them.
