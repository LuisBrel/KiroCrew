---
name: haptics
description: Use when adding or reviewing haptic feedback with .sensoryFeedback, UIFeedbackGenerator, Core Haptics, WKInterfaceDevice play or NSHapticFeedbackManager for success, warning, selection or impact events.
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Haptics

## Purpose

Use system haptics for meaningful confirmation or warning, synchronize with visible state, avoid repetition, and degrade silently when unavailable.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Use system haptics for meaningful confirmation or warning, synchronize with visible state, avoid repetition, and degrade silently when unavailable.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Prefer SwiftUI `.sensoryFeedback(_:trigger:)` or UIKit `UINotificationFeedbackGenerator`, `UIImpactFeedbackGenerator` and `UISelectionFeedbackGenerator`; a custom `CHHapticEngine` pattern needs a reason the system types cannot cover.
- Each haptic maps to one meaningful event (success, warning, error, selection change, snap); feedback on every tap or scroll tick fails.
- Feedback fires with the visible state change it confirms; a haptic that lands early, late, or reports success when the action failed is a failure.
- Latency-sensitive feedback calls `prepare()` shortly beforehand, and generators are not kept alive indefinitely.
- Haptics are never the only signal: the outcome is also shown on screen and announced to VoiceOver.
- Core Haptics checks `CHHapticEngine.capabilitiesForHardware().supportsHaptics` and sets reset and stopped handlers; iPad, the simulator and Macs without a Force Touch trackpad play nothing and must not crash or log errors.
- watchOS uses `WKInterfaceDevice.current().play(_:)` with a type matching the meaning; macOS limits `NSHapticFeedbackManager.defaultPerformer` to alignment and level-change moments.
- Verify on a physical device with System Haptics on and off, and confirm the app stays silent when the user disables it.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/playing-haptics — Playing haptics guidance

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Haptics** is checked.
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
Responsible persona: `interaction-designer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
