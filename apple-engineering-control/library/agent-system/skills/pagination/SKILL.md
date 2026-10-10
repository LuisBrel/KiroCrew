---
name: pagination
description: "Use when designing or reviewing paginated list APIs or clients: cursor versus offset, page-size limits, stable sort keys, inserts during paging, or infinite-scroll loading."
---

> Detailed compatibility reference. Start with `backend-api`; this retained card is not separately auto-discovered.

# Pagination

## Purpose

Use stable ordering and opaque cursors, bound page sizes, define mutation behavior, avoid duplicate or skipped items, and test terminal pages.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Use stable ordering and opaque cursors, bound page sizes, define mutation behavior, avoid duplicate or skipped items, and test terminal pages.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Use cursor (keyset) pagination over a stable, unique sort key such as (created_at, id); offset pagination over a changing table skips or duplicates rows and fails review for live data.
- Make cursors opaque (encoded sort key, optionally signed) and reject tampered or expired cursors with a 400, not a 500.
- Clamp page size to a documented default and server maximum; test limit=0, negative values and very large values.
- Define what happens when items are inserted or deleted between pages, then test it by walking all pages while mutating and asserting no duplicates and no skipped stable items.
- Signal the last page explicitly (next_cursor null or has_more false) and test an empty collection, an exact multiple of the page size, and a single partial page.
- On the client, prevent concurrent fetches of the same page during infinite scroll and dedupe items by ID when merging pages.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Pagination** is checked.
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
Responsible persona: `backend-api-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
