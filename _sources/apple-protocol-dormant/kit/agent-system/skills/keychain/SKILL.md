---
name: keychain
description: "Use when storing tokens, passwords, or keys with Keychain Services: SecItemAdd/Update/Delete, kSecAttrAccessible class, access groups, iCloud sync, OSStatus mapping, and keeping secret values out of logs."
---

> Detailed compatibility reference. Start with `apple-security-review`; this retained card is not separately auto-discovered.

# Keychain

## Purpose

Store only appropriate secrets with explicit accessibility class, access group, update/delete behavior, error mapping, and no logging of values.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Store only appropriate secrets with explicit accessibility class, access group, update/delete behavior, error mapping, and no logging of values.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Only secrets go in the Keychain (tokens, passwords, private keys); they never go in UserDefaults, plists, Core Data or files.
- Every `SecItemAdd` sets `kSecAttrAccessible` explicitly, usually `kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly` for tokens used in the background or `kSecAttrAccessibleWhenUnlockedThisDeviceOnly`; flag any `Always` class.
- Upserts handle `errSecDuplicateItem` by calling `SecItemUpdate`, and queries set `kSecClass`, `kSecAttrService` and `kSecAttrAccount` so they match exactly one item.
- `kSecAttrAccessGroup` is used only with a matching Keychain Sharing entitlement when an extension or app group needs the item, and `kSecAttrSynchronizable` is chosen on purpose.
- `OSStatus` results (`errSecItemNotFound`, `errSecInteractionNotAllowed` while locked, `errSecAuthFailed`) map to typed errors; `SecCopyErrorMessageString` is for diagnostics only.
- Sign-out and account deletion call `SecItemDelete`; because items survive reinstall, the first launch after reinstall is handled deliberately.
- Grep logs, analytics and crash breadcrumbs for secret values; biometric gating uses `SecAccessControlCreateWithFlags` with `.biometryCurrentSet`.

## Apple guidance

- [Keychain Services API reference](https://developer.apple.com/documentation/security/keychain-services)
- [Security framework reference](https://developer.apple.com/documentation/security)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Keychain** is checked.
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
