---
name: integration-testing
description: "Use when testing across real boundaries: database, network, file system, keychain or service contracts, with XCTest or Swift Testing, controlled infrastructure, isolated state and collected artifacts."
---

> Detailed compatibility reference. Start with `qa-testing`; this retained card is not separately auto-discovered.

# Integration testing

## Purpose

Exercise real boundaries with controlled infrastructure, isolate state, verify contracts and transactions, collect artifacts, and classify unavailable dependencies.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Exercise real boundaries with controlled infrastructure, isolate state, verify contracts and transactions, collect artifacts, and classify unavailable dependencies.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Give each test its own state: a temporary directory, a per-test database file or in-memory store, and a unique keychain service name, all removed in teardown.
- Control the network with a custom `URLProtocol` on a dedicated `URLSessionConfiguration`, or a local test server, so tests never reach production endpoints.
- Verify the contract at the boundary: decode recorded real payloads, assert required fields and error shapes, and fail on unknown enum cases instead of ignoring them.
- Test transactions by interrupting a multi-write operation and asserting the store holds either all of the writes or none.
- Run the suite in random order and in parallel (test plan options or `swift test --parallel`); a pass that depends on order is a failure.
- Attach evidence on failure (`XCTAttachment`, logs, the request and response pair) and keep the `.xcresult` bundle.
- When a dependency is unavailable, skip with a stated reason (`XCTSkip`, or a `.disabled` / `.enabled(if:)` trait) instead of letting the test pass silently.

## Apple guidance

- [XCTest framework reference](https://developer.apple.com/documentation/xctest)
- [Swift Testing framework reference](https://developer.apple.com/documentation/testing)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Integration testing** is checked.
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
Responsible persona: `build-test-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
