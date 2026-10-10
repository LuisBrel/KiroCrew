---
name: authentication-session-security
description: Use when a task requires authentication and session security; it provides a bounded, evidence-based procedure and explicit stop conditions.
---

> Detailed compatibility reference. Start with `auth-and-sync`; this retained card is not separately auto-discovered.

# Authentication and session security

## Purpose

Protect credential handling, password storage, token rotation, revocation, expiry, replay resistance, rate limits, and account lifecycle without logging secrets.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Protect credential handling, password storage, token rotation, revocation, expiry, replay resistance, rate limits, and account lifecycle without logging secrets.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Authentication and session security** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `docs/sources/source-index.yaml` — official-source provenance and verification dates.
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `security-privacy-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
