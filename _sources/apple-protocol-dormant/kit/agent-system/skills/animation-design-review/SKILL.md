---
name: animation-design-review
description: "Use when reviewing SwiftUI or UIKit motion: transitions, spring timing, interruptible gestures, matched geometry, Reduce Motion substitutes, or looping decorative animation."
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Animation design and review

## Purpose

Use semantic motion roles with interruption, reversal, cancellation, clear end states, Reduced Motion substitutions, and no continuous decoration by default.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Use semantic motion roles with interruption, reversal, cancellation, clear end states, Reduced Motion substitutions, and no continuous decoration by default.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Every animation has a stated job (feedback, orientation, continuity); loops or ambient motion with no user-triggered cause are rejected by default.
- Interrupt each animation mid-flight (tap again, reverse the drag, dismiss during the transition): it must retarget from the current value, not jump or queue; `withAnimation(.spring)` and `UIViewPropertyAnimator` support this.
- After completion, cancellation and rapid repeats, view state and model state agree: no half-faded views and no stale `matchedGeometryEffect` sources.
- When `@Environment(\.accessibilityReduceMotion)` is true, slides, zooms and parallax become crossfades or no motion; verify under Settings > Accessibility > Motion.
- UI transitions stay short (roughly 0.2-0.5 s) and never block input; state changes that must be instant use a `Transaction` with `disablesAnimations`.
- Profile the transition with Instruments (SwiftUI and Animation Hitches templates) on a lower-end device; any hitch during the animation is a finding.
- Snapshot or UI-test the start and end states so a motion change cannot silently move layout.

## Apple guidance

- [HIG motion design guidance](https://developer.apple.com/design/human-interface-guidelines/motion)
- [SwiftUI animations reference](https://developer.apple.com/documentation/swiftui/animations)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Animation design and review** is checked.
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
Responsible persona: `interaction-designer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
