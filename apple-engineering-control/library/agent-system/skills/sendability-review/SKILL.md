---
name: sendability-review
description: "Use when reviewing Swift concurrency safety: Sendable conformance, values crossing actor or task boundaries, @Sendable closures, @unchecked Sendable justifications, @MainActor isolation, and Swift 6 strict checking."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Sendability review

## Purpose

Check values crossing concurrency domains for Sendable correctness, reference sharing, closure capture, unchecked conformance justification, and compiler-mode compatibility.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Check values crossing concurrency domains for Sendable correctness, reference sharing, closure capture, unchecked conformance justification, and compiler-mode compatibility.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Build with Swift 6 language mode or SWIFT_STRICT_CONCURRENCY=complete and treat every concurrency diagnostic as a finding, not a warning to silence.
- Prefer value types and final classes with immutable let properties for Sendable conformance; a mutable class marked Sendable without isolation is a fail.
- Require a written justification next to each @unchecked Sendable naming the lock or queue (Mutex, OSAllocatedUnfairLock, serial queue) that protects every stored property, and verify it in code.
- Check closures passed to Task, Task.detached and TaskGroup for captured mutable state or non-Sendable references, and confirm @Sendable on escaping callbacks.
- Audit @preconcurrency imports and nonisolated(unsafe) uses; each one needs a reason and a plan to remove it.
- Confirm UI types are @MainActor and that actor-isolated state is not reached through a non-isolated synchronous path.
- Run the tests with Thread Sanitizer enabled and treat any data race report as a blocker.

## Apple guidance

- [Sendable protocol reference](https://developer.apple.com/documentation/swift/sendable)
- [Swift concurrency documentation](https://developer.apple.com/documentation/swift/concurrency)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Sendability review** is checked.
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
Responsible persona: `swift-concurrency-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
