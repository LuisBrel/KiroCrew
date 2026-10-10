---
name: macos-commands-menus-toolbars-windows
description: "Use when adding macOS menu commands, keyboard shortcuts, toolbars, a Settings window, multiple windows, or responder-aware actions with SwiftUI scenes or AppKit."
---

> Detailed compatibility reference. Start with `macos-distribution`; this retained card is not separately auto-discovered.

# macOS commands, menus, toolbars, and windows

## Purpose

Use the command and scene systems for discoverable shortcuts, validation, window identity, toolbar state, settings, and responder-aware actions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Use the command and scene systems for discoverable shortcuts, validation, window identity, toolbar state, settings, and responder-aware actions.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Declare menu items with .commands, CommandMenu and CommandGroup(replacing:) or CommandGroup(after:) instead of ad hoc buttons, and give each a keyboardShortcut that does not clash with standard system shortcuts.
- Route commands to the active window with @FocusedValue and focusedSceneValue (or NSMenuItemValidation in AppKit) so items disable when no target exists; an enabled item that does nothing is a failure.
- Use WindowGroup(for:) with a Codable value or openWindow(id:) for document-like windows, and verify that reopening the same value focuses the existing window instead of duplicating it.
- Put preferences in a Settings scene so Command-comma opens it from the app menu, and check that it restores its last tab.
- Build toolbars with .toolbar and explicit placements such as .primaryAction and .navigation, and verify customization, icon-only and label modes, and overflow in a narrow window.
- Check that window size, position and open windows restore across relaunch, and that Full Keyboard Access and VoiceOver reach every toolbar and menu action.

## Apple guidance

- [The menu bar design guidance](https://developer.apple.com/design/human-interface-guidelines/the-menu-bar)
- [Toolbars design guidance](https://developer.apple.com/design/human-interface-guidelines/toolbars)
- [SwiftUI Commands protocol reference](https://developer.apple.com/documentation/swiftui/commands)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **macOS commands, menus, toolbars, and windows** is checked.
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
Responsible persona: `macos-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
