---
name: switch-control-keyboard-access
description: Use when every action must be reachable via Full Keyboard Access, Switch Control or keyboard focus, including focus order, visible focus rings, keyboardShortcut conflicts, custom controls and focus traps.
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# Switch Control and keyboard access

## Purpose

Ensure every action is reachable, focus is visible and ordered, custom controls expose semantics, shortcuts avoid conflict, and traps are absent.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Ensure every action is reachable, focus is visible and ordered, custom controls expose semantics, shortcuts avoid conflict, and traps are absent.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- With Full Keyboard Access on (iOS and iPadOS) or keyboard navigation on (macOS), each primary flow completes with Tab, arrows, Space and Return only; any unreachable action fails.
- Gesture-built custom controls expose `accessibilityAddTraits(.isButton)`, `accessibilityAction` or `accessibilityAdjustableAction`; a bare `onTapGesture` view is invisible to Switch Control.
- Focus order is logical: SwiftUI uses `.focusable()`, `@FocusState`, `.focused(_:)` (and `.focusSection()` on macOS and tvOS); UIKit uses `canBecomeFocused` and `focusGroupIdentifier`; AppKit uses `acceptsFirstResponder` and `nextKeyView`.
- Focus indicators stay visible in every appearance; `.focusEffectDisabled()` or a hidden ring without a replacement indicator fails.
- `.keyboardShortcut`, `UIKeyCommand` and menu key equivalents avoid system shortcuts (Cmd-Q, Cmd-W, Cmd-H, Cmd-Tab) and show in the iPad shortcut overlay and the macOS menu bar.
- Sheets, popovers and custom overlays hold focus while open, close with Escape (`.onExitCommand`, `accessibilityPerformEscape`) and return focus to their trigger; a context the user cannot leave is a trap.
- Drag-only and long-press-only interactions have a menu, context menu or accessibility action alternative.
- Run an Accessibility Inspector audit in the simulator and a Switch Control item-scanning pass on a physical device for each changed screen.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/keyboards — Keyboard interaction guidance
- https://developer.apple.com/design/human-interface-guidelines/accessibility — Accessibility design overview

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Switch Control and keyboard access** is checked.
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
