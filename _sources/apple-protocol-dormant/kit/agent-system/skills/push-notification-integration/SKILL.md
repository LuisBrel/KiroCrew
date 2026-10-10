---
name: push-notification-integration
description: "Use when adding APNs push: UNUserNotificationCenter authorization, device token registration, payload parsing, foreground presentation, notification actions, service extensions, and credential-free testing."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# Push notification integration

## Purpose

Separate permission, token registration, payload validation, routing, foreground behavior, privacy, and a credential-free local simulation path.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Separate permission, token registration, payload validation, routing, foreground behavior, privacy, and a credential-free local simulation path.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Request permission with `UNUserNotificationCenter.current().requestAuthorization(options:)` at a contextual moment, handle denial and `.provisional`, and re-read `notificationSettings()` on launch.
- Call `registerForRemoteNotifications()` and send the hex token from `didRegisterForRemoteNotificationsWithDeviceToken` to the backend on every launch; the failure callback is handled too.
- The `aps-environment` entitlement matches the build (development or production) and the backend uses the matching APNs host.
- Payload parsing ignores unknown keys, survives missing fields, and checks deep links against an allowlist before routing.
- `userNotificationCenter(_:willPresent:withCompletionHandler:)` defines foreground behavior and `didReceive` handles taps and `UNNotificationAction` responses.
- Sensitive content stays out of the payload or is encrypted and decrypted in a `UNNotificationServiceExtension`, with a fallback when its time limit expires.
- Test without credentials using `xcrun simctl push <device> <bundle-id> payload.apns` or by dropping a `.apns` file on the Simulator.

## Apple guidance

- [UserNotifications framework reference](https://developer.apple.com/documentation/usernotifications)
- [HIG notification design guidance](https://developer.apple.com/design/human-interface-guidelines/notifications)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Push notification integration** is checked.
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
Responsible persona: `integration-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
