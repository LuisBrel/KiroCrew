---
name: privacy-manifest-review
description: "Use when creating or auditing PrivacyInfo.xcprivacy: required-reason API declarations, collected data types, tracking domains, third-party SDK manifests, and the Xcode privacy report before submission."
---

> Detailed compatibility reference. Start with `privacy-compliance`; this retained card is not separately auto-discovered.

# Privacy manifest review

## Purpose

Inventory accessed API categories and collected data, reconcile manifests and SDK declarations with behavior, validate required reasons, and document evidence.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Inventory accessed API categories and collected data, reconcile manifests and SDK declarations with behavior, validate required reasons, and document evidence.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Search app and SDK code for required-reason API categories (UserDefaults, file timestamps, system boot time, disk space, active keyboards) and declare each under `NSPrivacyAccessedAPITypes` with an approved reason code such as `CA92.1`.
- `NSPrivacyCollectedDataTypes` lists every collected type with linked, tracking and purpose values that match what network traffic actually sends.
- If `NSPrivacyTracking` is true, `NSPrivacyTrackingDomains` lists those domains and the app asks via `ATTrackingManager` before contacting them.
- Each third-party SDK on Apple's commonly used list ships its own `PrivacyInfo.xcprivacy` (and a signature for binaries); inspect the built `.app` and frameworks.
- Generate the privacy report from the archive in the Xcode Organizer and reconcile it with the App Store Connect privacy label.
- The manifest is in the target's Copy Bundle Resources and passes `plutil -lint`.

## Apple guidance

- [Privacy manifest files reference](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)
- [Required reason API guide](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Privacy manifest review** is checked.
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
Responsible persona: `security-privacy-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
