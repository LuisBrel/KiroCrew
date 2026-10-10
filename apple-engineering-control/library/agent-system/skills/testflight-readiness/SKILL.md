---
name: testflight-readiness
description: "Use when preparing a TestFlight build: version and build numbers, archive and export, entitlements, privacy manifest, export compliance, What to Test notes, tester groups, crash monitoring, and upload approval."
---

> Detailed compatibility reference. Start with `appstore-release`; this retained card is not separately auto-discovered.

# TestFlight readiness

## Purpose

Verify versioning, archive, entitlements, privacy, export compliance, beta notes, groups, monitoring, rollback, and explicit upload approval.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Verify versioning, archive, entitlements, privacy, export compliance, beta notes, groups, monitoring, rollback, and explicit upload approval.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- `CFBundleShortVersionString` matches the release plan and `CFBundleVersion` is higher than any build already uploaded for that version.
- Archive the Release configuration with `xcodebuild archive` and export with an `ExportOptions.plist` (method `app-store-connect`); the archive carries no debug entitlements and the production `aps-environment`.
- `ITSAppUsesNonExemptEncryption` is set in Info.plist (or compliance is answered) so the build does not stall in Missing Compliance.
- The privacy manifest and an `NS...UsageDescription` string exist for every protected API the build uses.
- What to Test notes are written for this build, internal and external groups are chosen, and external groups allow time for Beta App Review.
- Crash and feedback monitoring (TestFlight feedback, Xcode Organizer crashes) is watched, and there is a plan to expire the build if it is bad.
- Upload (Transporter, `xcodebuild -exportArchive` with upload, or the App Store Connect API) happens only after explicit human approval, and the uploaded build number is recorded.

## Apple guidance

- [TestFlight beta testing overview](https://developer.apple.com/testflight/)
- [App Store Connect API reference](https://developer.apple.com/documentation/appstoreconnectapi)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **TestFlight readiness** is checked.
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
Responsible persona: `release-coordinator`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
