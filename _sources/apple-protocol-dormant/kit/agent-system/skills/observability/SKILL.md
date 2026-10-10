---
name: observability
description: "Use when adding logging, metrics, traces, or alerts: structured logs with request IDs, redaction, metric cardinality, health checks, SLIs, OSLog, or MetricKit payloads."
---

> Detailed compatibility reference. Start with `performance-energy`; this retained card is not separately auto-discovered.

# Observability

## Purpose

Emit structured logs, request IDs, metrics, traces, error classification, redaction, cardinality limits, health signals, and actionable service-level indicators.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Emit structured logs, request IDs, metrics, traces, error classification, redaction, cardinality limits, health signals, and actionable service-level indicators.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Emit structured logs (JSON fields, or os.Logger with typed interpolation) carrying a request or trace ID propagated across service hops, so one request can be reconstructed end to end.
- Redact by default: mark user data as .private with OSLogPrivacy or the server logger's redaction filter, and grep captured test output for emails, tokens and Authorization headers.
- Keep metric label cardinality bounded: never tag with user ID, request ID or raw URL path; use route templates and enumerated status classes.
- Classify errors (client, dependency, internal, timeout) in both logs and metrics so alerts fire only on actionable classes.
- Define SLIs such as availability and p95/p99 latency with an SLO and a burn-rate alert, and link every alert to a runbook.
- On device, collect MetricKit MXMetricPayload and MXDiagnosticPayload reports and review hang, crash and launch-time diagnostics after each release.
- Make health endpoints check real dependencies with a timeout, and prove in a test that a failing dependency turns the signal red.

## Apple guidance

- [Unified logging reference](https://developer.apple.com/documentation/os/logging)
- [MetricKit framework reference](https://developer.apple.com/documentation/metrickit)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Observability** is checked.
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
