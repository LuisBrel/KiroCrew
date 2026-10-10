---
name: actor-isolation-review
description: "Use when reviewing Swift concurrency: actor or @MainActor isolation, Sendable diagnostics, data races, nonisolated members, Task.detached, or cross-actor awaits under Swift 6 language mode."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Actor isolation review

## Purpose

Verify mutable state has a coherent isolation domain, UI state is main-actor isolated, and cross-actor calls are explicit and awaited.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Verify mutable state has a coherent isolation domain, UI state is main-actor isolated, and cross-actor calls are explicit and awaited.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Build the affected target in Swift 6 language mode (or with `-strict-concurrency=complete`) and treat every new isolation or `Sendable` diagnostic as a finding, not a warning to silence.
- Flag each `@unchecked Sendable`, `nonisolated(unsafe)` and `@preconcurrency import`; each one needs a written invariant (a lock, immutability after init) or it fails review.
- Confirm UI-observable state (`@Observable` models, view models, UIKit/AppKit controllers) is `@MainActor`, and that `MainActor.assumeIsolated` is used only where the caller is provably on the main actor.
- Look for actor reentrancy: state read before an `await` and trusted after it. A check-then-act sequence split across a suspension point is a race even inside an actor.
- Check `Task {}` and `Task.detached` launches for lost isolation, missing cancellation handling and captured non-Sendable values; prefer `async let` or task groups when the lifetime is bounded.
- Verify delegate, Combine and C callbacks hop to the intended actor explicitly instead of relying on whichever thread they arrive on.
- Run the affected tests with Thread Sanitizer enabled (scheme Diagnostics or `-sanitize=thread`); a TSan report, or a hang under parallel test execution, is a failing result.

## Apple guidance

- [Swift concurrency reference](https://developer.apple.com/documentation/swift/concurrency)
- [MainActor API reference](https://developer.apple.com/documentation/swift/mainactor)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Actor isolation review** is checked.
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
