---
name: rtl-review
description: Use when reviewing right-to-left layouts for Arabic or Hebrew, mirrored navigation, directional SF Symbols, mixed-direction text, layoutDirection overrides, swipe gestures, or locale-formatted numbers and dates.
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# RTL review

## Purpose

Check semantic leading/trailing layout, mirrored navigation and icons, mixed-direction text, number/date handling, gestures, and image directionality.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Check semantic leading/trailing layout, mirrored navigation and icons, mixed-direction text, number/date handling, gestures, and image directionality.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Run with the scheme's App Language set to Right-to-Left Pseudolanguage and with a real Arabic or Hebrew locale; anything still pinned left-to-right fails.
- Layout uses leading and trailing (`.padding(.leading)`, `leadingAnchor`) rather than left and right, and previews with `.environment(\.layoutDirection, .rightToLeft)` mirror correctly.
- Directional images (back chevrons, arrows, progress) use auto-mirroring SF Symbols, `.flipsForRightToLeftLayoutDirection(true)` or `imageFlippedForRightToLeftLayoutDirection()`; logos, photos and checkmarks stay unflipped.
- Mixed-direction strings, such as Hebrew text containing an English product name or URL, render in the right order, and alignment uses `.natural` or `.leading` instead of `.left`.
- Numbers, dates, currency and measurements go through `formatted()` or locale-aware formatters; digits glued into strings by concatenation fail.
- Swipe actions, paging direction and custom gestures follow the layout direction; a next-page swipe that moves the wrong way fails.
- Forced `semanticContentAttribute = .forceLeftToRight` or `layoutDirection` overrides appear only on inherently left-to-right content such as phone numbers, code or media timelines.

## Apple guidance

- https://developer.apple.com/design/human-interface-guidelines/right-to-left — Right-to-left layout guidance
- https://developer.apple.com/design/human-interface-guidelines/layout — Adaptive layout principles

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **RTL review** is checked.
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
