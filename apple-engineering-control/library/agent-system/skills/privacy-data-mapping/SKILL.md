---
name: privacy-data-mapping
description: "Use when inventorying personal data a feature collects, stores, sends, or deletes, or when preparing privacy manifests, App Store privacy labels, retention rules, or deletion flows."
---

> Detailed compatibility reference. Start with `privacy-compliance`; this retained card is not separately auto-discovered.

# Privacy data mapping

## Purpose

Trace collection, purpose, storage, transmission, retention, deletion, processors, user controls, and classification for each data element.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Trace collection, purpose, storage, transmission, retention, deletion, processors, user controls, and classification for each data element.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- List every data element with its purpose, source, storage location (device, Keychain, iCloud, server), recipients and retention, and confirm each purpose is one the user would recognise.
- Reconcile the inventory with PrivacyInfo.xcprivacy: NSPrivacyCollectedDataTypes, NSPrivacyTracking, NSPrivacyTrackingDomains, and required-reason API entries in NSPrivacyAccessedAPITypes such as UserDefaults and file timestamps.
- Generate the Xcode privacy report from an archive, including third-party SDK manifests, and compare it with the App Store Connect privacy label.
- Check that every permission prompt has a specific purpose string such as NSCameraUsageDescription, and that the feature degrades gracefully when the user denies access.
- Verify account deletion removes or anonymises server data, local caches and backups within the stated retention, and test it end to end.
- Capture network traffic from a debug build with the Instruments network tools or a proxy, and confirm no undeclared data element or domain leaves the device.

## Apple guidance

- [Privacy manifest files reference](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)
- [Privacy design guidance](https://developer.apple.com/design/human-interface-guidelines/privacy)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Privacy data mapping** is checked.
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
