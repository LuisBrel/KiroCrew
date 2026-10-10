---
name: idempotency
description: "Use when an operation may be retried or delivered twice: payment or order APIs, webhook and queue consumers, mobile offline sync, background retries, or any POST that must not apply twice."
---

> Detailed compatibility reference. Start with `backend-api`; this retained card is not separately auto-discovered.

# Idempotency

## Purpose

Scope keys to actor and operation, atomically store outcomes, detect payload mismatch, expire safely, and test retries and concurrent duplicates.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Scope keys to actor and operation, atomically store outcomes, detect payload mismatch, expire safely, and test retries and concurrent duplicates.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Require a client-generated Idempotency-Key (a UUID) on every non-idempotent POST, and store key, request hash and response atomically with the side effect.
- Replay the stored response for a repeated key with the same body; answer 409 or 422 for the same key with a different body instead of executing again.
- Scope keys per caller and give them a documented retention window (for example 24 hours) in the API contract.
- Cover the concurrent case: two in-flight requests with the same key must serialize through a unique constraint or lock so only one executes; prove it with parallel requests.
- Make queue and webhook consumers deduplicate on message or event id, and use conditional writes (version check, upsert, compare-and-set) instead of blind increments.
- Inject a timeout after the side effect commits but before the response returns, then retry; a duplicate charge, row or email is a fail.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Idempotency** is checked.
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
