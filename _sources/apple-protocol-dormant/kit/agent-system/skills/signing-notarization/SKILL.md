---
name: signing-notarization
description: "Use when checking code signing, entitlements, hardened runtime, notarytool submission, stapling, or Gatekeeper acceptance of a macOS or iOS build without exposing signing credentials."
---

> Detailed compatibility reference. Start with `signing-ci`; this retained card is not separately auto-discovered.

# Signing and notarization

## Purpose

Inspect identities, entitlements, hardened runtime, archive contents, notarization status, stapling, and logs without exposing credentials or bypassing approval.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Inspect identities, entitlements, hardened runtime, archive contents, notarization status, stapling, and logs without exposing credentials or bypassing approval.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- List identities with `security find-identity -v -p codesigning` and confirm the expected Developer ID Application or Apple Distribution certificate and team ID.
- Inspect with `codesign -dv --verbose=4` and verify with `codesign --verify --deep --strict --verbose=2`; every nested framework, helper and dylib must be signed.
- Dump entitlements with `codesign -d --entitlements - <app>` and diff them against the intended set; flag `get-task-allow`, `disable-library-validation` or `allow-unsigned-executable-memory` in release builds.
- Hardened runtime is on (the flags show `runtime`) and a secure timestamp is present.
- Submit with `xcrun notarytool submit <file> --keychain-profile <profile> --wait` and read `xcrun notarytool log <id>` even when it is accepted.
- Staple with `xcrun stapler staple`, then check `xcrun stapler validate` and `spctl --assess --type execute -vvv` (or `-t install` for packages).
- Credentials live in a keychain profile from `notarytool store-credentials` or a CI secret, never on the command line or in logs.

## Apple guidance

- [Notarizing macOS software guide](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)
- [Hardened Runtime reference](https://developer.apple.com/documentation/security/hardened-runtime)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Signing and notarization** is checked.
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
