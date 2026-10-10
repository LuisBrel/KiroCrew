---
name: accessibility-audit
description: "Use when auditing an Apple app for VoiceOver, Dynamic Type, Switch Control, Full Keyboard Access, contrast, Reduce Motion, or retesting accessibility fixes before release."
---

> Detailed compatibility reference. Start with `accessibility-localization`; this retained card is not separately auto-discovered.

# Accessibility audit

## Purpose

Combine static checks, Accessibility Inspector, assistive technology flows, Dynamic Type, keyboard, Switch Control, contrast, motion, and issue retesting.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Combine static checks, Accessibility Inspector, assistive technology flows, Dynamic Type, keyboard, Switch Control, contrast, motion, and issue retesting.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Run the Accessibility Inspector Audit on every changed screen in the Simulator and record each warning (missing label, clipped text, small hit region, low contrast) with the element it points at.
- Turn on VoiceOver and finish the primary task with swipe navigation only; it fails if any control is unlabeled, read out of order, has the wrong trait, or cannot be reached.
- Set Dynamic Type to the largest accessibility size and confirm text wraps or scrolls instead of truncating, and that semantic text styles (`.font(.body)`) are used rather than fixed point sizes.
- Drive the screen with Full Keyboard Access (iPad/Mac) and Switch Control: focus order is logical and every custom gesture has an `accessibilityAction` alternative.
- Measure contrast at 4.5:1 or better for body text (3:1 for large text) in light and dark appearance and with Increase Contrast on.
- With Reduce Motion and Reduce Transparency on, parallax, auto-playing animation and blur are replaced; code reads `accessibilityReduceMotion` / `UIAccessibility.isReduceMotionEnabled`.
- Add `XCUIApplication().performAccessibilityAudit()` UI tests so regressions fail CI, and retest each fixed issue on a device before closing it.

## Apple guidance

- [HIG accessibility principles](https://developer.apple.com/design/human-interface-guidelines/accessibility)
- [Accessibility framework API reference](https://developer.apple.com/documentation/accessibility)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Accessibility audit** is checked.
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
