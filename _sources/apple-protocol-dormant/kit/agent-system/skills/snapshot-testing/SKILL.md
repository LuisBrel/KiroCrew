---
name: snapshot-testing
description: "Use when adding or updating SwiftUI, UIKit or AppKit snapshot tests, such as recording reference images, pinning device, locale, appearance and Dynamic Type, fixing flaky diffs or reviewing re-recorded baselines."
---

> Detailed compatibility reference. Start with `visual-quality`; this retained card is not separately auto-discovered.

# Snapshot testing

## Purpose

Select stable representative surfaces, control locale and environment, use perceptual review, require human baseline approval, and avoid replacing behavioral tests.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Select stable representative surfaces, control locale and environment, use perceptual review, require human baseline approval, and avoid replacing behavioral tests.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- The snapshot target is a small, stable view or view controller rendered in isolation with injected fixture data (no live network, clock or randomness), hosted through UIHostingController, NSHostingView or ImageRenderer at an explicit size. Failure looks like whole-flow snapshots that change whenever unrelated data changes.
- The configuration matrix is explicit and minimal: named devices or sizes (a compact iPhone, a large iPhone, an iPad split width), light and dark, one accessibility text size via .dynamicTypeSize or trait overrides, and one RTL locale. Failure looks like results that depend on whichever simulator the machine defaults to.
- References are recorded on a pinned OS and simulator runtime that the test target documents, and record mode (for example the swift-snapshot-testing record setting) is never left on in committed code. Failure looks like tests that always pass because they re-record on every run.
- Tolerance (precision and perceptualPrecision, or the equivalent) is set per test with a written reason, and text-heavy views use perceptual comparison so antialiasing differences between Apple silicon and Intel runners do not flake. Failure looks like intermittent CI-only diffs.
- Each snapshot is paired with behaviour tests in XCTest or Swift Testing that assert state, accessibility labels and actions; a snapshot is never the only check on logic. Failure looks like a logic regression that passes because the pixels still match.
- On mismatch the reference, actual and diff images are attached (XCTAttachment) and the failure message names the device, locale and appearance. Failure looks like a CI log that only says the snapshot does not match.
- Re-recorded references show up in review as image diffs, and each changed file needs human approval before merge. Failure looks like a bulk re-record commit nobody looked at.

## Apple guidance

- Dynamic Type text sizes: https://developer.apple.com/design/human-interface-guidelines/typography
- Dark mode appearance: https://developer.apple.com/design/human-interface-guidelines/dark-mode
- Right-to-left layout mirroring: https://developer.apple.com/design/human-interface-guidelines/right-to-left

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Snapshot testing** is checked.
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
