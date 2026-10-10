---
name: pointer-hover
description: Use when adding iPadOS pointer effects, macOS or visionOS hover states, .hoverEffect, .onHover, UIPointerInteraction, NSTrackingArea, cursors, tooltips or secondary-click menus that must keep touch and keyboard parity.
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# Pointer and hover behavior

## Purpose

Add hover and pointer affordances as enhancement, retain touch and keyboard parity, avoid precision-only targets, and test adaptive cursor regions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Add hover and pointer affordances as enhancement, retain touch and keyboard parity, avoid precision-only targets, and test adaptive cursor regions.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- SwiftUI uses `.hoverEffect` on iPadOS and visionOS and `.onHover` or `.onContinuousHover` for custom state; UIKit uses `UIPointerInteraction` or `isPointerInteractionEnabled`; AppKit uses `NSTrackingArea` with `NSCursor` or `.pointerStyle`.
- Hover only enhances: anything revealed on hover is also reachable by touch, keyboard and VoiceOver; a control that exists only while hovered fails.
- Touch targets stay at least 44x44 pt on iOS and iPadOS and around 60 pt on visionOS; targets that need cursor precision fail.
- Custom shapes declare `.contentShape(.hoverEffect, ...)` or a matching `UIPointerRegion`, so the highlight and snapping follow the visible shape rather than a stray rectangle.
- Secondary click and two-finger tap open the same `.contextMenu` actions as long press.
- Tooltips (`.help`) add context but never hold the only copy of essential information.
- Test with pointer input in the iPad simulator, on a Mac, and with gaze hover in the visionOS simulator; check hover animations also respect Reduce Motion.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/pointing-devices — Pointer and trackpad guidance
- https://developer.apple.com/design/human-interface-guidelines/gestures — Gestures and input parity

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Pointer and hover behavior** is checked.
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
Responsible persona: `ipados-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
