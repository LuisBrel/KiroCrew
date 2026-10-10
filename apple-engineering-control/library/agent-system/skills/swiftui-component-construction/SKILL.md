---
name: swiftui-component-construction
description: "Use when building or reviewing a reusable SwiftUI view: data flow with @State, @Binding and @Observable, stable identity in lists, previews, accessibility, Dynamic Type, adaptive layout, testable actions."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# SwiftUI component construction

## Purpose

Build small semantic views with explicit data flow, stable identity, previews, accessibility behavior, adaptive layout, and testable actions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Build small semantic views with explicit data flow, stable identity, previews, accessibility behavior, adaptive layout, and testable actions.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Keep each view small with one job and pass in only what it needs: values or @Binding from the parent, @State for local UI state, @Observable models injected, never created inside body.
- Give ForEach and List items stable identifiers from the model (Identifiable id); using indices or \.self on mutable values causes animation and state bugs.
- Avoid heavy work in body; move formatting and loading to the model or .task, and check with Instruments' SwiftUI template that the view does not re-render on unrelated changes.
- Add #Preview cases for empty, loading, error, long text, dark mode and accessibility Dynamic Type sizes.
- Use semantic controls (Button, Toggle, Label) and add accessibilityLabel, accessibilityHint or accessibilityElement(children:) where needed; verify with Accessibility Inspector and VoiceOver.
- Lay out with stacks, Grid, ViewThatFits or the Layout protocol instead of fixed frames, and confirm no truncation at large text sizes.
- Expose actions as closures or model methods so they can be unit tested without rendering the view.

## Apple guidance

- [SwiftUI framework reference](https://developer.apple.com/documentation/swiftui)
- [Accessibility HIG](https://developer.apple.com/design/human-interface-guidelines/accessibility)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **SwiftUI component construction** is checked.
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
Responsible persona: `ios-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
