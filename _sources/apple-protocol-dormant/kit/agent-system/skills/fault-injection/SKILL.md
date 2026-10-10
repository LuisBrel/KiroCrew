---
name: fault-injection
description: "Use when testing resilience by injecting failures: timeouts, dropped or duplicated messages, clock skew, database or cache outages, failed migrations or uploads, and dependency errors, with abort controls."
---

> Detailed compatibility reference. Start with `performance-energy`; this retained card is not separately auto-discovered.

# Fault injection

## Purpose

Inject bounded database, cache, queue, timeout, duplicate, skew, migration, upload, and dependency failures with abort controls and recovery assertions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Inject bounded database, cache, queue, timeout, duplicate, skew, migration, upload, and dependency failures with abort controls and recovery assertions.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Define the steady-state metric and the abort condition before injecting anything, and limit the blast radius to one test environment, tenant or traffic slice.
- Inject at a controllable seam: a stub `URLProtocol` or proxy for network faults, a wrapper around the database client, an injected clock for skew.
- Cover the common faults explicitly: timeout, connection reset, 5xx and 429 responses, responses just under the timeout, duplicate delivery and out-of-order delivery.
- Assert recovery, not just survival: retries use bounded exponential backoff with jitter, idempotency keys absorb duplicates, and no record is lost or written twice.
- Interrupt multi-step work midway (kill during a migration, drop an upload at 90 percent) and verify the system resumes or rolls back to a consistent state.
- Make sure the fault switch cannot ship enabled: compile it out of release builds or gate it behind a test-only flag, and confirm turning it off restores normal behavior at once.
- Failure looks like a silent hang, an unbounded retry loop, a crash, a half-written record, or an error swallowed into an empty result.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Fault injection** is checked.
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
