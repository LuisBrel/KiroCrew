---
name: reversible-migrations
description: "Use when writing database schema or data migrations that must roll back: expand-contract changes, lock and timeout control, batched backfills, old-version compatibility, integrity checks, and rehearsed rollback."
---

> Detailed compatibility reference. Start with `persistence-migrations`; this retained card is not separately auto-discovered.

# Reversible migrations

## Purpose

Pair forward and rollback procedures, control locks, preserve compatibility, backfill in bounded batches, verify integrity, and rehearse failure recovery.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Pair forward and rollback procedures, control locks, preserve compatibility, backfill in bounded batches, verify integrity, and rehearse failure recovery.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Use expand-contract: add the new column or table as nullable, ship code that writes both shapes, backfill, switch reads, and drop the old shape only in a later release.
- Every up migration has a tested down migration (or a documented forward fix), and both run in CI against production-shaped data.
- Set `lock_timeout` and `statement_timeout` (PostgreSQL) or the engine's equivalent, build indexes with `CREATE INDEX CONCURRENTLY`, and avoid table rewrites under exclusive locks.
- Backfill in bounded primary-key batches with a stored checkpoint and a pause between batches; each batch is idempotent so a rerun is safe.
- The previous application version still works on the migrated schema, so rolling back code never forces a schema rollback.
- Check integrity before and after: row counts, checksums of affected columns, and constraints added `NOT VALID` then checked with `VALIDATE CONSTRAINT`.
- Rehearse up, down, up on a staging snapshot and time it; a rollback that has never run does not count as reversible.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Reversible migrations** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `database-migration-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
