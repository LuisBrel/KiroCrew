---
name: openapi-contract-design
description: "Use when writing or changing an HTTP API contract in OpenAPI 3.1: resources, operations, JSON Schema validation, error format, pagination, auth schemes, idempotency, versioning, and generated clients."
---

> Detailed compatibility reference. Start with `backend-api`; this retained card is not separately auto-discovered.

# OpenAPI contract design

## Purpose

Specify resources, operations, validation, errors, pagination, idempotency, authentication, examples, compatibility, and generated-client impact before implementation.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Specify resources, operations, validation, errors, pagination, idempotency, authentication, examples, compatibility, and generated-client impact before implementation.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Write the contract as OpenAPI 3.1 with JSON Schema 2020-12 components, and lint it (for example Spectral or Redocly) in CI with zero errors before any handler is written.
- Give every operation a unique operationId, explicit required fields, additionalProperties decisions, and format constraints (uuid, date-time, minLength, maximum).
- Use one error shape for every 4xx and 5xx, such as RFC 9457 problem+json with a stable machine-readable type, and document each status an operation can return.
- Specify pagination explicitly (opaque cursor plus limit with a maximum) and declare the Idempotency-Key header on non-idempotent POSTs.
- Declare securitySchemes and per-operation security; an operation with no security entry must be intentionally public and say why.
- Run a breaking-change diff (for example oasdiff) against the last released spec; removed fields, new required inputs or narrowed enums without a version bump are a fail.
- Generate a client (for example swift-openapi-generator) and compile it, and validate example payloads against the schema in contract tests.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **OpenAPI contract design** is checked.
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
