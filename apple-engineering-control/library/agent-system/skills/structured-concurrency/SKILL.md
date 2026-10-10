---
name: structured-concurrency
description: "Use when writing or reviewing Swift async code: task groups, async let, cancellation, actor isolation, Sendable warnings, detached tasks, or work tied to a view's lifetime."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Structured concurrency

## Purpose

Keep child work scoped to task lifetimes, propagate cancellation, avoid detached work by default, and make async ownership visible.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Keep child work scoped to task lifetimes, propagate cancellation, avoid detached work by default, and make async ownership visible.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Prefer async let and withTaskGroup or withThrowingTaskGroup for child work so it cannot outlive its scope; flag any Task.detached or unstructured Task that has no stored handle and no stated owner.
- Propagate cancellation: long loops call try Task.checkCancellation() or check Task.isCancelled, wrapped callbacks use withTaskCancellationHandler, and a test proves cancelling the parent stops child work promptly.
- Tie UI work to view lifetime with SwiftUI's .task or .task(id:) modifier rather than starting tasks in onAppear, and verify the task is cancelled when the view disappears.
- Build with the Swift 6 language mode or complete strict concurrency checking, and fix Sendable and actor-isolation diagnostics instead of silencing them with @unchecked Sendable.
- Keep UI state on @MainActor and guard against actor reentrancy by re-validating state after every await inside an actor method.
- Run the Thread Sanitizer and the Swift Concurrency template in Instruments to catch data races and tasks that never finish.

## Apple guidance

- [Swift concurrency reference](https://developer.apple.com/documentation/swift/concurrency)
- [TaskGroup structure reference](https://developer.apple.com/documentation/swift/taskgroup)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Structured concurrency** is checked.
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
