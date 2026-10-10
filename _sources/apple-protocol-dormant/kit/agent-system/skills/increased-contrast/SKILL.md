---
name: increased-contrast
description: Use when colors, borders, separators, materials or focus rings must hold up under Increase Contrast, Reduce Transparency, Differentiate Without Color or dark mode, via colorSchemeContrast or accessibilityContrast.
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# Increased Contrast

## Purpose

Use semantic colors and stronger separation when requested, avoid opacity-only meaning, and validate text, icons, borders, and focus indicators.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Use semantic colors and stronger separation when requested, avoid opacity-only meaning, and validate text, icons, borders, and focus indicators.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Asset-catalog colors include a High Contrast appearance or the UI uses system semantic colors (`.primary`, `Color(uiColor: .label)`, `.separator`); a fixed hex value that never changes fails.
- SwiftUI branches on `@Environment(\.colorSchemeContrast) == .increased`; UIKit reads `traitCollection.accessibilityContrast` or `UIAccessibility.isDarkerSystemColorsEnabled` and updates on trait change; AppKit checks `NSWorkspace.shared.accessibilityDisplayShouldIncreaseContrast`.
- Text and essential icons reach at least 4.5:1 (3:1 for large text and bold glyphs) in light, dark and increased contrast, measured with Accessibility Inspector's Color Contrast Calculator.
- Meaning never depends on color, tint or opacity alone; with `accessibilityDifferentiateWithoutColor` on, a shape, label or pattern carries the difference.
- With Reduce Transparency (`accessibilityReduceTransparency`, `UIAccessibility.isReduceTransparencyEnabled`) materials and blurs become opaque so text over them stays legible.
- Borders, separators, disabled states and focus rings stay distinguishable; a disabled control that looks enabled or a focus ring lost against its background fails.
- Toggle Increase Contrast in the simulator, Xcode Environment Overrides and macOS System Settings > Accessibility > Display, and compare screenshots of each state.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/color — Color and contrast guidance
- https://developer.apple.com/design/human-interface-guidelines/dark-mode — Dark Mode appearance
- https://developer.apple.com/design/human-interface-guidelines/accessibility — Accessibility design overview

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Increased Contrast** is checked.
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
