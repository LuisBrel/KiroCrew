---
name: platform-adaptation-review
description: "Use when reviewing a shared feature across iOS, iPadOS, macOS, watchOS, tvOS or visionOS: native navigation, menus, windows, focus, pointer and touch input, density, materials, and keyboard use."
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Platform adaptation review

## Purpose

Confirm each component respects native navigation, menus, windows, focus, pointer, touch, density, materials, and input conventions per platform.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Confirm each component respects native navigation, menus, windows, focus, pointer, touch, density, materials, and input conventions per platform.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Check that each platform uses its native container: tab bar or stack on iPhone, sidebar on iPad and Mac, menu bar commands via CommandMenu on macOS, focus-driven layout on tvOS; an iPhone layout stretched to a Mac window is a fail.
- On macOS confirm standard menu items, keyboard shortcuts, multiple windows, resizing to small sizes, and that hover rather than long-press reveals secondary actions.
- On iPad and Mac verify pointer hover effects, contextMenu on secondary click, and full keyboard navigation with a hardware keyboard.
- On tvOS and visionOS verify every control is reachable by focus or gaze and that focus effects and hit targets meet platform sizes.
- Compare control density and sizes with system defaults per platform (for example controlSize and default row heights) instead of shared hard-coded paddings.
- Gate platform-only APIs with #if os() or availability checks, and build every supported destination in CI; a target that was never built is unreviewed.
- Capture screenshots per platform and per light, dark and increased-contrast appearance as review evidence.

## Apple guidance

- [Designing for macOS HIG](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos)
- [Designing for iPadOS HIG](https://developer.apple.com/design/human-interface-guidelines/designing-for-ipados)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Platform adaptation review** is checked.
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
