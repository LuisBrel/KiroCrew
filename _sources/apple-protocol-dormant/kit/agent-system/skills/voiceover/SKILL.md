---
name: voiceover
description: "Use when making UI work with VoiceOver: accessibility labels, values, hints and traits, element grouping, custom actions, rotor items, focus order, and announcements for dynamic or asynchronous changes."
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# VoiceOver

## Purpose

Define concise labels, values, hints, grouping, traits, actions, announcements, and focus order for critical flows without duplicating visible text.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Define concise labels, values, hints, grouping, traits, actions, announcements, and focus order for critical flows without duplicating visible text.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Turn VoiceOver on, on a real device, and finish each critical flow with swipe navigation only; a control that is skipped, unreachable, or read without a name is a failure.
- Give icon-only controls a short `accessibilityLabel` naming the action (Delete, not trash can), and leave the control type to traits instead of repeating it in the label.
- Put changing state in `accessibilityValue` (for example 3 of 5) and keep hints optional and brief.
- Group related elements with `.accessibilityElement(children: .combine)` or `shouldGroupAccessibilityChildren` so a card reads as one item, and hide decoration with `.accessibilityHidden(true)`.
- Expose swipe and long-press behavior through `accessibilityActions` or custom actions so it is reachable without the gesture.
- Announce asynchronous changes with `AccessibilityNotification.Announcement` or `UIAccessibility.post(notification: .announcement, argument:)`, and move focus with `@AccessibilityFocusState` when a sheet or alert appears.
- Run an Accessibility Inspector audit and a UI test calling `performAccessibilityAudit()` (Xcode 15 and later) to catch missing labels and undersized hit targets.

## Apple guidance

- [HIG VoiceOver guidance](https://developer.apple.com/design/human-interface-guidelines/voiceover)
- [Accessibility framework reference](https://developer.apple.com/documentation/accessibility)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **VoiceOver** is checked.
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
Responsible persona: `accessibility-specialist`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
