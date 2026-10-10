---
name: visual-hierarchy-review
description: "Use when reviewing a screen's visual hierarchy: primary action prominence, grouping and spacing, readable line length, density, destructive styling, and consistency across appearances and Dynamic Type sizes."
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Visual hierarchy review

## Purpose

Evaluate task priority, grouping, readable width, density, emphasis, destructive distinction, and consistency across appearance and content sizes.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Evaluate task priority, grouping, readable width, density, emphasis, destructive distinction, and consistency across appearance and content sizes.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Name the screen's primary task and confirm it owns the most prominent element (for example one `.borderedProminent` button); two competing prominent actions is a fail.
- Related controls are grouped by spacing and sections (`Section`, `GroupBox`, inset grouped lists) rather than extra borders and colors.
- Hierarchy comes from semantic text styles (`.largeTitle`, `.headline`, `.body`, `.footnote`), with no more than three or four levels on a screen.
- Body text keeps a readable width on iPad and Mac (`readableContentGuide` or a maximum frame width) instead of running edge to edge.
- Destructive actions use `role: .destructive`, sit apart from the primary action, and confirm through `confirmationDialog`.
- Check light, dark, Increase Contrast and the largest Dynamic Type size; emphasis must survive, with no hard-coded hex colors and no truncated headings.
- Blur a screenshot: the reading order you still see should match the task order.

## Apple guidance

- [HIG layout guidance](https://developer.apple.com/design/human-interface-guidelines/layout)
- [HIG typography guidance](https://developer.apple.com/design/human-interface-guidelines/typography)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Visual hierarchy review** is checked.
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
Responsible persona: `ui-accessibility-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
