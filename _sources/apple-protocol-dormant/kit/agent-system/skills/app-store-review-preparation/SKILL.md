---
name: app-store-review-preparation
description: "Use when preparing an App Store or TestFlight submission: metadata and screenshots, App Review notes and demo account, privacy labels, privacy manifest, purchases, permission strings, or a rejection reply."
---

> Detailed compatibility reference. Start with `appstore-release`; this retained card is not separately auto-discovered.

# App Store review preparation

## Purpose

Align metadata, screenshots, review notes, accounts, privacy labels, purchases, permissions, accessibility evidence, and guideline-specific explanations.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Align metadata, screenshots, review notes, accounts, privacy labels, purchases, permissions, accessibility evidence, and guideline-specific explanations.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Check every NS*UsageDescription key in Info.plist (camera, location, contacts, tracking) names the concrete feature that needs it; a generic 'needs access' string invites a Guideline 5.1.1 rejection.
- Confirm PrivacyInfo.xcprivacy declares each required-reason API in use (UserDefaults, file timestamps, system boot time, disk space) and that Xcode's privacy report agrees with the App Privacy answers in App Store Connect.
- Supply a working demo account and step-by-step App Review notes for any login, region-locked or hardware-dependent feature, and re-test that account on a clean install on submission day.
- Verify in-app purchases are attached to the version, show prices from StoreKit rather than hard-coded text, and offer Restore Purchases; an external payment link without the matching entitlement fails Guideline 3.1.1.
- If the app allows account creation, confirm in-app account deletion exists and actually removes the server-side data.
- Capture screenshots from the submitted build for each required display size; screenshots showing UI that is not in the binary fail Guideline 2.3.
- Validate the archive in Xcode Organizer, clear App Store Connect warnings, and keep build number, export options and validation output as evidence.

## Apple guidance

- [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [App privacy details reference](https://developer.apple.com/app-store/app-privacy-details/)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **App Store review preparation** is checked.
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
