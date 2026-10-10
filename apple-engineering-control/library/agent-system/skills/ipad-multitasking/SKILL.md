---
name: ipad-multitasking
description: "Use when an iPad app must work in Split View, Slide Over, Stage Manager or multiple windows: size-class changes, arbitrary window sizes, UIScene or WindowGroup state, external displays, keyboard use."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# iPad multitasking

## Purpose

Validate compact and regular widths, split view, Stage Manager resizing, multiwindow, keyboard, pointer, and state restoration without device assumptions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Validate compact and regular widths, split view, Stage Manager resizing, multiwindow, keyboard, pointer, and state restoration without device assumptions.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Support all orientations and leave UIRequiresFullScreen unset, then confirm the app is offered in Split View and Stage Manager.
- Drive layout from size classes and the real container size (horizontalSizeClass, GeometryReader, ViewThatFits), never from UIScreen.main.bounds or device-model checks.
- Resize across the full range in Stage Manager and Split View (one third, half, two thirds, Slide Over) and check for clipped controls, overlapping text or lost scroll position.
- With UIApplicationSupportsMultipleScenes enabled, open the same content in two windows and verify per-scene restoration (NSUserActivity or SceneStorage) and that an edit in one window updates the other.
- Test moving a window to an external display and backgrounding one scene while another stays active.
- Verify hardware keyboard shortcuts (keyboardShortcut or UIKeyCommand) and pointer hover effects at both narrow and wide widths.

## Apple guidance

- [Multitasking HIG](https://developer.apple.com/design/human-interface-guidelines/multitasking)
- [Designing for iPadOS HIG](https://developer.apple.com/design/human-interface-guidelines/designing-for-ipados)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **iPad multitasking** is checked.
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
