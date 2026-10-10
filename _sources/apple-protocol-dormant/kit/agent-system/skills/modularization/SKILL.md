---
name: modularization
description: "Use when splitting an app into modules or packages: choosing feature, domain and core boundaries, breaking dependency cycles, trimming public API, or aligning targets, tests and ownership with boundaries."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Modularization

## Purpose

Partition by stable responsibility and dependency direction, prevent feature cycles, minimize public surface, and align tests and ownership to boundaries.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Partition by stable responsibility and dependency direction, prevent feature cycles, minimize public surface, and align tests and ownership to boundaries.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Draw the dependency graph (from `Package.swift` or `swift package show-dependencies`) and confirm edges point from features toward core; a cycle or a feature-to-feature import is a finding.
- Each module has one stated responsibility and an owner, and shared code lives in a lower-level module instead of being copied.
- Default to `internal`, use `package` access (Swift 5.9 and later) for cross-module internals, and justify every `public` symbol.
- Feature modules depend on protocols or interface modules, so each feature builds and tests without its siblings.
- Build each module alone (`swift build --target <name>`) to expose missing dependency declarations that the full app build hides.
- Give each module its own test target that imports only that module and its test support, and keep `@testable import` out of production targets.
- Measure incremental build time before and after the split; a split that widens rebuild scope is a regression.

## Apple guidance

- [Organizing code with local packages](https://developer.apple.com/documentation/xcode/organizing-your-code-with-local-packages)
- [Xcode Swift packages overview](https://developer.apple.com/documentation/xcode/swift-packages)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Modularization** is checked.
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
