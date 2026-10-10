---
name: jobs-queues
description: "Use when building background jobs or message queues: durable enqueue, idempotent handlers, visibility timeouts, retries with backoff, dead-letter queues, or cancellation."
---

> Detailed compatibility reference. Start with `backend-api`; this retained card is not separately auto-discovered.

# Jobs and queues

## Purpose

Define durable enqueue, idempotent handlers, visibility timeout, retry schedule, poison-message handling, cancellation, observability, and data consistency.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Define durable enqueue, idempotent handlers, visibility timeout, retry schedule, poison-message handling, cancellation, observability, and data consistency.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Enqueue in the same transaction as the state change or through a transactional outbox, so a crash cannot commit data without its job or send a job without its data.
- Make handlers idempotent with an idempotency key or dedupe table; deliver the same message twice in a test and assert a single side effect.
- Set the visibility timeout above the worst-case handler duration, or extend it with a heartbeat, and test that a slow handler is not processed twice at once.
- Retry with exponential backoff and jitter up to a maximum attempt count, then move the message to a dead-letter queue with its error; alarm when DLQ depth is above zero.
- Classify errors as retryable or permanent so a malformed payload goes straight to the DLQ instead of looping.
- Support cancellation by checking job status between steps, and log job ID, attempt number, queue latency and outcome with a trace ID.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Jobs and queues** is checked.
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
