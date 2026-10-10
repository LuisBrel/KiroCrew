---
name: drag-and-drop
description: "Use when adding drag and drop on iPadOS, iOS, macOS or visionOS: SwiftUI draggable and dropDestination, Transferable types, UIDragInteraction or UIDropInteraction, spring loading, cross-app drops."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# Drag and drop

## Purpose

Define transferable types, preview and target feedback, permission and cancellation behavior, cross-window semantics, and keyboard alternatives.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Define transferable types, preview and target feedback, permission and cancellation behavior, cross-window semantics, and keyboard alternatives.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Model dragged content as a Transferable type with a CodableRepresentation plus a FileRepresentation or plain-text fallback, so apps that only accept public types still receive something useful.
- In SwiftUI use .draggable and .dropDestination(for:action:isTargeted:); in UIKit use UIDragInteraction and UIDropInteraction and return a UIDropProposal (.copy, .move or .forbidden) based on source and destination.
- Show a clear target highlight while isTargeted is true and a meaningful drag preview; a drop that silently does nothing is a fail.
- Test in-app reordering, cross-app drops with Files, Photos and Notes in Split View, multi-item drags, and unsupported types, which must be refused visibly rather than crash.
- Load NSItemProvider data asynchronously and cover slow or failed loads with a placeholder and an error path.
- Give every drag action an accessible alternative (a context menu, or accessibilityDragPoint and accessibilityDropPoint) and confirm it with VoiceOver.

## Apple guidance

- [Drag and drop HIG](https://developer.apple.com/design/human-interface-guidelines/drag-and-drop)
- [Core Transferable framework reference](https://developer.apple.com/documentation/coretransferable)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Drag and drop** is checked.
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
