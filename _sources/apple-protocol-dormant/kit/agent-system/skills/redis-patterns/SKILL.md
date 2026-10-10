---
name: redis-patterns
description: "Use when adding Redis as a cache, lock, rate limiter, queue or session store: key naming and ownership, TTLs, eviction policy, cache stampede protection, failure fallback, and source-of-truth rules."
---

> Detailed compatibility reference. Start with `backend-api`; this retained card is not separately auto-discovered.

# Redis patterns

## Purpose

Use Redis as optional acceleration or coordination with key ownership, TTL, eviction behavior, stampede controls, failure fallback, and no source-of-truth ambiguity.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Use Redis as optional acceleration or coordination with key ownership, TTL, eviction behavior, stampede controls, failure fallback, and no source-of-truth ambiguity.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Name keys with an owning prefix and version (for example svc:v2:user:{id}) and give every cache key a TTL, with jitter to avoid synchronized expiry.
- Set maxmemory and choose an eviction policy on purpose (allkeys-lru for pure cache, noeviction for queues and locks), then confirm with INFO memory and INFO stats under load.
- Protect hot keys from stampedes with request coalescing, a short lock via SET key value NX PX, or early probabilistic refresh.
- Implement locks with SET NX PX and a unique token, and release them with a Lua compare-and-delete; a plain DEL or a lock with no expiry is a fail.
- Keep the database as the source of truth: invalidate or rewrite the cache after a committed write, and test that a Redis outage degrades to slower database reads rather than errors or data loss.
- Avoid KEYS and large blocking commands in production paths, use SCAN instead, and check SLOWLOG after load tests.
- For rate limits, use an atomic INCR with EXPIRE or a Lua sliding window, and test exact boundary behavior at the limit.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Redis patterns** is checked.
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
Responsible persona: `performance-reliability-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
