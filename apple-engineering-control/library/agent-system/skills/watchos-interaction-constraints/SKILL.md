---
name: watchos-interaction-constraints
description: "Use when designing or reviewing a watchOS app or complication: glanceable layout, short sessions, Digital Crown input, minimal text entry, WidgetKit complications, background refresh, and iPhone fallback."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# watchOS interaction constraints

## Purpose

Prioritize glanceability, short sessions, Crown-friendly controls, minimal text entry, energy-aware refresh, and clear phone-companion fallback.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Prioritize glanceability, short sessions, Crown-friendly controls, minimal text entry, energy-aware refresh, and clear phone-companion fallback.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Design for sessions of a few seconds: the main answer is readable at a glance on the first screen, with the primary action reachable without scrolling.
- Use digitalCrownRotation or scrollable lists for value adjustment and navigation, and keep tap targets at system sizes on the smallest supported watch.
- Replace typed input with presets, pickers, dictation or Scribble, and confirm every flow can complete without a keyboard.
- Build complications and Smart Stack widgets with WidgetKit timelines, check accessoryCircular, accessoryRectangular and accessoryInline families, and test the Always On luminance-reduced appearance.
- Schedule background work with WKApplicationRefreshBackgroundTask or background URLSession and stay within the refresh budget; expect fewer refreshes than requested.
- Test the app with the paired iPhone unreachable: WatchConnectivity sendMessage fails, so data must come from local cache or the watch's own network access.
- Check workout or audio sessions only when the feature truly needs them, and measure energy impact in Instruments.

## Apple guidance

- [Designing for watchOS HIG](https://developer.apple.com/design/human-interface-guidelines/designing-for-watchos)
- [WatchKit framework reference](https://developer.apple.com/documentation/watchkit)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **watchOS interaction constraints** is checked.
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
Responsible persona: `watchos-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
