---
name: deep-link-routing
description: "Use when adding or debugging deep links, custom URL schemes, Universal Links, .onOpenURL, NSUserActivity handoff or notification taps that must route into NavigationStack paths on cold or warm launch."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# Deep-link routing

## Purpose

Parse allowlisted routes into typed destinations, authenticate and authorize before navigation, reject malformed parameters, and test cold and warm launches.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Parse allowlisted routes into typed destinations, authenticate and authorize before navigation, reject malformed parameters, and test cold and warm launches.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Custom-scheme URLs and Universal Links (applinks entries in the Associated Domains entitlement plus the apple-app-site-association file) go through one pure parser that returns a typed route enum; unknown hosts, paths and parameters yield nil or a safe fallback. Failure looks like string matching scattered across views or a crash on a malformed id.
- Every entry point feeds the same router: .onOpenURL and .onContinueUserActivity(NSUserActivityTypeBrowsingWeb) in SwiftUI, scene(_:openURLContexts:), scene(_:continue:) and the connectionOptions passed to scene(_:willConnectTo:options:) in UIKit, plus notification responses. Failure looks like a link that works while the app is running but is dropped on cold launch.
- Routing sets NavigationStack state (a NavigationPath or an array of route values) and tab or split selection instead of pushing views imperatively, and the path is Codable where restoration is required. Failure looks like duplicate screens stacked on repeated taps or Back leading somewhere unexpected.
- Authentication and authorization run before navigation; a pending route is held and resumed after sign-in, and a link to content the user cannot see shows an explained error. Failure looks like a protected screen flashing before a redirect, or the destination lost after login.
- Parameters are validated for type, length and allowlisted values, and no link performs a destructive or state-changing action without explicit user confirmation. Failure looks like a crafted link that deletes data, sends a message or starts a purchase.
- Tests cover the parser (valid, malformed, unknown, percent-encoded and case-variant inputs), cold and warm launch with xcrun simctl openurl booted against a sample URL, and AASA path patterns for each shipped domain. Failure looks like a Universal Link opening Safari because the AASA pattern does not match.

## Apple guidance

- Navigation and search patterns: https://developer.apple.com/design/human-interface-guidelines/navigation-and-search
- Launch and restore state: https://developer.apple.com/design/human-interface-guidelines/launching

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Deep-link routing** is checked.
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
Responsible persona: `ios-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
