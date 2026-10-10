---
name: swift-api-design
description: "Use when designing or reviewing a Swift module's public API: naming, value vs reference types, access control, generics and protocols, DocC comments, error behavior, and source compatibility."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Swift API design

## Purpose

Design clear names, value semantics, access control, generic constraints, documentation, error behavior, and source compatibility appropriate to the module boundary.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Design clear names, value semantics, access control, generic constraints, documentation, error behavior, and source compatibility appropriate to the module boundary.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Call sites read as grammatical English (`remove(at:)`, `makeIterator()`), needless words are omitted, and mutating/non-mutating pairs follow `sort()` / `sorted()`.
- Structs and enums with value semantics are the default; classes only for identity or shared mutable state, `final` unless subclassing is designed, and `Sendable` checked under strict concurrency.
- Access is minimal: `public` only for what clients need, `package` for cross-module internals, `open` only on purpose.
- Generic constraints are as loose as the code allows (`some Collection<Element>`, primary associated types), and `any` existentials on hot paths are justified.
- Every public symbol has a `///` DocC comment covering parameters, return value, throws and non-obvious complexity, and Build Documentation runs without warnings.
- Recoverable failures throw, programmer errors use preconditions, and optionals are returned only when absence is a normal answer.
- Check compatibility against the last tag with `swift package diagnose-api-breaking-changes <tag>`; renames keep `@available(*, deprecated, renamed:)`.

## Apple guidance

- [Swift standard library reference](https://developer.apple.com/documentation/swift)
- [DocC documentation compiler reference](https://developer.apple.com/documentation/docc)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Swift API design** is checked.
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
