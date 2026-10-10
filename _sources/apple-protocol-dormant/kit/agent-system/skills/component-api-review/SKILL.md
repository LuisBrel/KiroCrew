---
name: component-api-review
description: "Use when reviewing a reusable SwiftUI or UIKit component's public API: initializers, bindings vs owned state, ViewBuilder slots, style protocols, accessibility defaults, and source compatibility."
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Component API review

## Purpose

Review public component APIs for semantic intent, composability, state ownership, accessibility defaults, source compatibility, and platform-native escape hatches.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Review public component APIs for semantic intent, composability, state ownership, accessibility defaults, source compatibility, and platform-native escape hatches.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Initializers express intent (semantic roles such as `role: .destructive`, meaningful names) instead of raw colors, sizes or flags like `isRed`.
- State ownership is explicit: caller-owned values arrive as `Binding`, internal state stays private `@State`; flag components that copy a binding into `@State` and drift.
- Customization goes through `@ViewBuilder` content slots or a style protocol (like `ButtonStyle`) read from the environment, not a growing list of optional parameters.
- Defaults are accessible: a label is required, traits are set, text scales with Dynamic Type, and the hit area is at least 44x44 pt.
- The component honors `.tint`, `.controlSize`, `.disabled` and other environment values rather than overriding them.
- Run `swift package diagnose-api-breaking-changes <baseline>` (or diff the `.swiftinterface`) and fail on unannounced breaks; renames keep `@available(*, deprecated, renamed:)` shims.
- Previews or snapshot tests cover light/dark, largest Dynamic Type, right-to-left and disabled states.

## Apple guidance

- [HIG components catalog](https://developer.apple.com/design/human-interface-guidelines/components)
- [SwiftUI framework reference](https://developer.apple.com/documentation/swiftui)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Component API review** is checked.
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
Responsible persona: `apple-design-system-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
