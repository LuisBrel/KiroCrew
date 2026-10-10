---
name: rate-limiting
description: "Use when adding or reviewing rate limits on an API, login, OTP or upload endpoint: choosing keys and windows, token bucket or sliding window counters, 429 responses, proxy trust, and bypass tests."
---

> Detailed compatibility reference. Start with `apple-security-review`; this retained card is not separately auto-discovered.

# Rate limiting

## Purpose

Select identity and operation dimensions, atomic counters, bounded windows, clear responses, trusted proxy handling, bypass tests, and degradation behavior.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Select identity and operation dimensions, atomic counters, bounded windows, clear responses, trusted proxy handling, bypass tests, and degradation behavior.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Choose the limiting key deliberately (per account, device, IP and operation) and apply stricter limits to login, password reset and OTP endpoints.
- Use an atomic counter (Redis `INCR` with expiry, a Lua script, or a token bucket) so concurrent requests cannot race past the limit.
- Pick the algorithm per endpoint: fixed windows allow a double burst at the window edge, while sliding windows and token buckets smooth it.
- Return `429 Too Many Requests` with a `Retry-After` header, and keep the response identical for existing and non-existing accounts to avoid enumeration.
- Take the client IP only from a trusted proxy hop; honoring a client-supplied `X-Forwarded-For` lets an attacker rotate identities freely.
- Test bypasses: spoofed headers, case or Unicode variants of one username, parallel bursts, and alternate routes or API versions that reach the same backend.
- Define and test behavior when the limiter store is down: fail closed for authentication, fail open with alerting for low-risk reads.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Rate limiting** is checked.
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
Responsible persona: `security-privacy-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
