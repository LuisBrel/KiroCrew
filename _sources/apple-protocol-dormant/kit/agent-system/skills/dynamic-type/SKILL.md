---
name: dynamic-type
description: Use when SwiftUI or UIKit text must scale with Dynamic Type, including accessibility sizes, custom fonts, .dynamicTypeSize caps, clipped or truncated labels, fixed-height rows, or large-text layout reflow.
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# Dynamic Type

## Purpose

Use semantic text styles, flexible layout, bounded readable widths, scroll fallback, and test accessibility categories without clipping or overlap.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Use semantic text styles, flexible layout, bounded readable widths, scroll fallback, and test accessibility categories without clipping or overlap.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Text uses semantic styles (`.font(.body)`, `UIFont.preferredFont(forTextStyle:)`); custom fonts scale through `Font.custom(_:size:relativeTo:)` or `UIFontMetrics`. A hard-coded point size that ignores the setting is a failure.
- UIKit labels, text fields and text views set `adjustsFontForContentSizeCategory = true`; text that only resizes after relaunch is a failure.
- Run every changed screen at the largest accessibility size (`.accessibility5`) using Accessibility Inspector or the simulator's Larger Text setting; clipped, overlapping or ellipsized essential text fails.
- Horizontal arrangements switch axis when `dynamicTypeSize.isAccessibilitySize` is true (for example `ViewThatFits` or HStack to VStack); text squeezed to a few characters per line fails.
- Any `.dynamicTypeSize(...)` range cap is justified per element and never applied to body content or a whole screen.
- Fixed `frame(height:)`, constant `heightAnchor` values and `numberOfLines = 1` on content text are removed or justified, and screens scroll when content outgrows them.
- Icons and spacing scale with `@ScaledMetric`, `.imageScale` or symbol text styles so glyphs stay proportional to the text beside them.
- Previews or snapshot tests cover default, `.xxxLarge` and `.accessibility5`; on watchOS and visionOS also check the platform's largest text setting.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/typography — Typography and scalable text
- https://developer.apple.com/design/human-interface-guidelines/accessibility — Accessibility design overview

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Dynamic Type** is checked.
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
