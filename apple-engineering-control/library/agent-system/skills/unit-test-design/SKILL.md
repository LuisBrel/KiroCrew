---
name: unit-test-design
description: "Use when writing or reviewing unit tests in XCTest or Swift Testing: naming, deterministic fakes, boundary and failure cases, async and cancellation tests, or brittle mocks."
---

> Detailed compatibility reference. Start with `qa-testing`; this retained card is not separately auto-discovered.

# Unit-test design

## Purpose

Test externally meaningful behavior with deterministic dependencies, clear names, boundary cases, cancellation, failures, and no overspecified implementation details.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Test externally meaningful behavior with deterministic dependencies, clear names, boundary cases, cancellation, failures, and no overspecified implementation details.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Test observable behavior through the public API; a test that breaks on a private refactor that leaves behavior unchanged is overspecified.
- Name each test after its scenario and expected outcome, and assert with Swift Testing's #expect and #require or the XCTAssert family with a message.
- Inject fakes for clock, UUID, network and storage so every run is deterministic, and repeat the suite with Xcode's test repetition (run until failure) to expose flakiness.
- Cover boundaries and failures: empty, single, maximum and invalid input, and every thrown error path asserted with #expect(throws:) or XCTAssertThrowsError.
- Test async code with async test functions and confirmation() or XCTestExpectation with a short timeout, and assert that cancellation stops the work and leaves state consistent.
- Use parameterized tests with @Test(arguments:) for input tables instead of copied cases, and check coverage of the changed lines rather than an overall percentage.

## Apple guidance

- [Swift Testing framework reference](https://developer.apple.com/documentation/testing)
- [XCTest framework reference](https://developer.apple.com/documentation/xctest)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Unit-test design** is checked.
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
