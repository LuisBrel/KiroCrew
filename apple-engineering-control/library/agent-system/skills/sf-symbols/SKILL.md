---
name: sf-symbols
description: "Choose, configure and verify SF Symbols and custom icons: semantic choice, weight and scale matching text, rendering mode, availability by OS version, localization and accessibility labels."
---

> Reference card for the `design-system` entry skill, loaded directly by the agents that need it.

# SF Symbols and Iconography

## Purpose

Icons carry meaning, so a wrong or unlabeled symbol is a functional bug, not a cosmetic one. Use system symbols
first, configure them to match the surrounding text, and make every icon-only control understandable without the icon.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`. In addition you need: the minimum OS
version for each target, the design tokens (`design/` and `docs/design/`), and the list of icon-only controls.

## Procedure

1. Pick by meaning, not looks: the symbol must match what the action does on this platform (share, delete, add,
   settings). When two symbols are plausible, prefer the one the system itself uses for that action.
2. Check availability: every symbol name exists on the minimum OS of every target. A newer symbol needs an
   availability check and a fallback symbol, never a blank image.
3. Match the text: set the symbol's font or text style so weight and size follow Dynamic Type; use symbol scale
   (small/medium/large) instead of hard-coded frames.
4. Rendering mode: monochrome or hierarchical by default; palette or multicolor only when color adds meaning and
   still reads in Increase Contrast and dark appearance. Never rely on color alone to tell states apart.
5. Direction and locale: symbols with direction (arrows, text alignment, progress) flip in right-to-left layouts;
   use the localized variants where the system provides them.
6. Accessibility: every icon-only button has an accessibility label that names the action ("Delete draft"), not the
   picture ("trash"). Decorative symbols are hidden from accessibility.
7. Custom symbols: export as a symbol template with the same weights and scales as the system set, so they align with
   text; record their source file in the design-system inventory.

## Validation

- A screenshot at the largest accessibility text size shows symbols scaling with their labels.
- A VoiceOver pass reads every icon-only control by its action.
- A right-to-left run shows directional symbols mirrored.
- The minimum-OS build (or its availability report) shows no missing symbol names.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill. Also stop and
hand back when the check needs a device, simulator or Xcode run this host cannot do: record it as
`NOT_RUN_ENVIRONMENT_UNAVAILABLE` with the exact Mac step.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- Apple Human Interface Guidelines (the current page for each topic below; re-read it at implementation time,
  this card summarizes the review in our own words and does not reproduce Apple text):
  https://developer.apple.com/design/human-interface-guidelines
- `agent-system/registries/skills-index.yaml` - owner, triggers and replacement entry skill.

Last verified: 2026-10-08
Verification status: written for the KiroCrew package; platform behavior still depends on the declared host toolchain.
Responsible persona: `apple-design-system-engineer`
Required recheck interval: 90 days.
