---
name: navigation-architecture
description: "Use when designing app navigation: SwiftUI NavigationStack or NavigationSplitView paths, tab structure, sheets and full-screen covers, deep links and universal links, and state restoration."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# Navigation architecture

## Purpose

Model destinations and paths as data, preserve deep links and restoration, define modal ownership, and avoid view-identity-driven routing.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Model destinations and paths as data, preserve deep links and restoration, define modal ownership, and avoid view-identity-driven routing.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Model routes as a Hashable enum and drive NavigationStack from a NavigationPath or typed array owned by one router object, with navigationDestination(for:) declared once per type; routing from inside leaf views is a fail.
- Feed every deep link and universal link (onOpenURL, NSUserActivity) through the same route parser, and test malformed, stale-id and logged-out URLs, which must land on a safe screen.
- Persist the path through Codable NavigationPath.codableRepresentation or SceneStorage, then kill and relaunch the app to confirm the stack restores.
- Give each sheet, fullScreenCover and alert a single owner bound to optional item state; two modals competing for presentation or a sheet that reappears after dismissal is a fail.
- Use NavigationSplitView for multi-column layouts on iPad and Mac and check that the same route data collapses correctly into a stack in compact width.
- Verify the back button, swipe-back, tab re-selection that pops to root, and VoiceOver focus after each push and pop.

## Apple guidance

- [NavigationStack reference](https://developer.apple.com/documentation/swiftui/navigationstack)
- [Tab bars HIG](https://developer.apple.com/design/human-interface-guidelines/tab-bars)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Navigation architecture** is checked.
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
Responsible persona: `interaction-designer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
