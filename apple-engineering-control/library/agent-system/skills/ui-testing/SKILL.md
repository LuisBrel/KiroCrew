---
name: ui-testing
description: "Use when writing or fixing XCUITest UI tests: accessibility identifiers, launch arguments and fixtures, waiting and synchronization, flaky test triage, screenshots on failure, and keyboard paths."
---

> Detailed compatibility reference. Start with `qa-testing`; this retained card is not separately auto-discovered.

# UI testing

## Purpose

Use accessibility identifiers for critical flows, deterministic fixtures, explicit synchronization, failure screenshots, restoration, keyboard paths, and robust assertions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Use accessibility identifiers for critical flows, deterministic fixtures, explicit synchronization, failure screenshots, restoration, keyboard paths, and robust assertions.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Locate elements by accessibilityIdentifier set in app code, not by visible text or index paths, so tests survive copy changes and localization.
- Launch with launchArguments and launchEnvironment that switch the app to deterministic fixtures (stubbed network, fixed clock, reset state), and never depend on live servers.
- Synchronize with waitForExistence(timeout:) or XCTNSPredicateExpectation instead of sleep; any sleep in a UI test is a finding.
- Handle system alerts with addUIInterruptionMonitor or pre-granted permissions, and test denied-permission paths explicitly.
- Attach XCTAttachment screenshots on failure and keep the .xcresult bundle as evidence, run via xcodebuild test with a fixed simulator destination.
- Measure flakiness with xcodebuild -test-iterations and -retry-tests-on-failure off; a test failing intermittently is quarantined and fixed, not retried until green.
- Cover state restoration (terminate and relaunch), hardware keyboard navigation, and at least one large Dynamic Type run of the critical flow.

## Apple guidance

- [XCTest framework reference](https://developer.apple.com/documentation/xctest)
- [XCUIApplication reference](https://developer.apple.com/documentation/xctest/xcuiapplication)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **UI testing** is checked.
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
