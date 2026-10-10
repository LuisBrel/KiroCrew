---
name: reduced-motion
description: Use when animations, transitions, parallax, matchedGeometryEffect, springs or auto-playing media must respect Reduce Motion via accessibilityReduceMotion or UIAccessibility.isReduceMotionEnabled.
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Reduced Motion

## Purpose

Replace spatial or decorative movement with fades or immediate state changes, preserve comprehension, and avoid removing essential progress feedback.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Replace spatial or decorative movement with fades or immediate state changes, preserve comprehension, and avoid removing essential progress feedback.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- SwiftUI views read `@Environment(\.accessibilityReduceMotion)` and replace slide, scale, zoom or `matchedGeometryEffect` transitions with `.opacity` or no animation when it is true.
- UIKit checks `UIAccessibility.isReduceMotionEnabled` and observes `UIAccessibility.reduceMotionStatusDidChangeNotification`; AppKit checks `NSWorkspace.shared.accessibilityDisplayShouldReduceMotion`. A toggle that only takes effect after relaunch fails.
- Parallax (`UIMotionEffect`), background zooms, spinning and looping decorative animations stop under Reduce Motion; anything that still travels across the screen is a failure.
- Progress, loading and state-change feedback survives as a crossfade or static indicator; removing the only cue that something happened is a failure.
- Navigation honours `UIAccessibility.prefersCrossFadeTransitions` where custom transitions exist, and auto-playing video respects `UIAccessibility.isVideoAutoplayEnabled`.
- On visionOS, large moving or camera-like content in immersive spaces is reduced or made user-initiated when the setting is on.
- Toggle Reduce Motion in the simulator, Xcode Environment Overrides or macOS System Settings and record each animated screen with the setting off and on.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/motion — Motion and animation guidance
- https://developer.apple.com/design/human-interface-guidelines/accessibility — Accessibility design overview

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Reduced Motion** is checked.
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
