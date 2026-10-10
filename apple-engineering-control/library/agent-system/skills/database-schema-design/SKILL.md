---
name: database-schema-design
description: "Use when designing or changing a database schema: tables or collections, keys and constraints, indexes for real query patterns, normalization trade-offs, migrations, and backfills on live data."
---

> Detailed compatibility reference. Start with `persistence-migrations`; this retained card is not separately auto-discovered.

# Database schema design

## Purpose

Model constraints, keys, ownership, indexes, lifecycle, nullability, retention, and query patterns before relying on application validation.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Model constraints, keys, ownership, indexes, lifecycle, nullability, retention, and query patterns before relying on application validation.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Write down the top read and write queries first and give each a supporting index; confirm with EXPLAIN (EXPLAIN ANALYZE on a realistic data copy) that no hot query does a full table scan.
- Enforce invariants in the schema itself with NOT NULL, foreign keys, UNIQUE and CHECK constraints instead of trusting application code alone.
- Choose primary keys deliberately (UUID or bigint surrogate versus natural key) and state how they behave under sharding, replication and record merges.
- Store money as integer minor units or DECIMAL and timestamps in UTC with zone; FLOAT money or local-time timestamps are a fail.
- Plan each migration as expand then contract: add a nullable column, backfill in batches, ship readers, then add the constraint and drop the old column; one locking ALTER on a large live table is a fail.
- Run the migration and its rollback against a production-sized copy and record duration and lock time.
- Tag personal-data columns and define retention or deletion so a deletion request can actually be honored.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Database schema design** is checked.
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
