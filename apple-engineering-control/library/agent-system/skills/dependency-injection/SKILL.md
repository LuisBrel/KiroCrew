---
name: dependency-injection
description: "Use when making Swift code testable by injecting clocks, UUIDs, storage, networking, analytics, or schedulers through protocols, initializers, or a composition root."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Dependency injection

## Purpose

Inject clocks, UUIDs, storage, networking, analytics, schedulers, and external services through narrow protocols with production and test compositions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Inject clocks, UUIDs, storage, networking, analytics, schedulers, and external services through narrow protocols with production and test compositions.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Pass dependencies through initializers behind narrow protocols (a clock, a UUID provider, an HTTP client); a type that calls Date(), UUID() or URLSession.shared internally is not testable and fails review.
- Keep one composition root (the App struct or scene delegate) that builds the live graph; tests and SwiftUI previews build their own graph with fakes.
- Use Swift's Clock protocol (ContinuousClock in production, a manual test clock in tests) for timers and sleeps so time-based tests run instantly and deterministically.
- Provide SwiftUI environment dependencies through custom EnvironmentValues keys with safe defaults; a preview that crashes on a missing dependency is a failure.
- Avoid service locators and global singletons; grep the diff for new .shared accessors and static var instances.
- Run the test target with no network access, so an accidentally live dependency shows up as a failed request rather than a pass.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Dependency injection** is checked.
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
