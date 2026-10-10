---
name: design-token-governance
description: "Use when adding, renaming or auditing design tokens: semantic colors, Dynamic Type styles, spacing, radius, materials, motion or haptics, or adapting one token set across iOS, macOS, watchOS and visionOS."
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Design token governance

## Purpose

Define semantic typography, spacing, color, radius, material, border, elevation, icon, motion, haptic, and platform adaptation tokens with review ownership.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Define semantic typography, spacing, color, radius, material, border, elevation, icon, motion, haptic, and platform adaptation tokens with review ownership.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Tokens are semantic (`textPrimary`, `surfaceElevated`), not literal (`blue500`); a view that uses a raw hex color or a fixed point size directly is a finding.
- Each color token has Any and Dark appearances plus an increased-contrast variant in the asset catalog, and maps to a system color such as `Color.primary` or `UIColor.label` where one fits.
- Typography tokens resolve to text styles (`.body`, `.headline`) or custom fonts scaled with `UIFontMetrics`, so Dynamic Type scales them through the accessibility sizes.
- Check contrast of every foreground and background token pair in light, dark and increased-contrast modes against WCAG AA (4.5:1 for body text, 3:1 for large text).
- Motion tokens have a fallback tied to `accessibilityReduceMotion`, and haptic tokens map to `UIFeedbackGenerator` or `sensoryFeedback` styles instead of ad hoc patterns.
- Renaming or removing a token is a breaking change: find every consumer, keep a deprecated alias for one release, and record the owner who approved it.
- Snapshot-test a representative screen in each appearance and at the largest content size to catch tokens that clip, truncate or collide.

## Apple guidance

- [HIG color guidance](https://developer.apple.com/design/human-interface-guidelines/color)
- [HIG typography guidance](https://developer.apple.com/design/human-interface-guidelines/typography)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Design token governance** is checked.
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
