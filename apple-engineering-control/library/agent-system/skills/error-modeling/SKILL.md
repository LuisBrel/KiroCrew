---
name: error-modeling
description: "Use when designing Swift error types, mapping URLError, HTTP status, auth, validation, conflict, and CancellationError cases to user-facing recovery states, or reviewing catch-all error handling."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Error modeling

## Purpose

Distinguish transport, authentication, validation, conflict, permission, cancellation, and recovery errors while presenting actionable user-facing states.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Distinguish transport, authentication, validation, conflict, permission, cancellation, and recovery errors while presenting actionable user-facing states.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Define a domain error enum (for example `transport`, `unauthenticated`, `forbidden`, `validation([FieldError])`, `conflict(serverVersion:)`, `cancelled`) instead of passing raw `Error` or strings to the UI.
- Map at one boundary: `URLError` codes (`.notConnectedToInternet`, `.timedOut`), HTTP 401/403/409/422/5xx and decoding failures each land in a distinct case, with a test per mapping.
- `CancellationError` and `URLError.cancelled` are not failures: no alert, no retry, no error-level log.
- Each case states its recovery (retry, re-authenticate, edit input, reload) and the UI offers that action; user-facing text comes from `LocalizedError` and hides internals.
- Flag empty `catch { }`, `try?` on operations whose failure matters, and `fatalError` for recoverable conditions.
- Log the underlying error with `Logger` using `privacy: .private` for user data and a request ID; never log tokens.
- Use Swift 6 typed throws (`throws(MyError)`) only at internal boundaries where the error set is closed.

## Apple guidance

- [Swift Error protocol reference](https://developer.apple.com/documentation/swift/error)
- [Foundation URLError reference](https://developer.apple.com/documentation/foundation/urlerror)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Error modeling** is checked.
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
Responsible persona: `principal-apple-architect`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
