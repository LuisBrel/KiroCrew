---
name: apple-hig-review
description: Review a screen or flow against Apple platform conventions (navigation, controls, layout, feedback, accessibility) and report each deviation with severity and a native alternative.
---

> Reference card for the `visual-quality` entry skill, loaded directly by the agents that need it.

# Apple HIG Conformance Review

## Purpose

Judge whether a screen behaves like a native app on its platform. The question is not "is it pretty" but "would a
user who knows this platform predict what every control does, find their way back, and get the same result with
VoiceOver, keyboard or large text". Every finding names the convention, what the build does instead, and the native
replacement.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`. In addition you need: the target
platform(s), the exact build or commit, real captures or a running scene for each changed state, and the screen-state
contract (`docs/design/SCREEN_STATES.md`).

## Procedure

1. List the changed screens and states (empty, loading, content, error, offline, disabled). A state you cannot see in a
   real capture is reported as NOT RUN, never as passing.
2. Navigation: back always returns to where the user came from; sheets and full-screen covers have an obvious dismiss;
   tab bars stay for top-level destinations only; no custom gesture is the only way to reach an action.
3. Controls: system controls are used where one exists (pickers, toggles, menus, search fields); destructive actions
   use the destructive role and ask for confirmation when they cannot be undone; primary actions sit where the
   platform puts them (toolbar trailing, bottom on watchOS, ornament on visionOS).
4. Layout: respect safe areas and readable width; content reflows at the largest accessibility text size without
   truncating meaning; nothing depends on one screen size.
5. Feedback: every tap produces a visible result within the same frame or a progress state; errors say what happened
   and what to do next; success is not announced only by color or sound.
6. Platform fit: iPad uses split or multi-column layouts where content warrants it, macOS has menu-bar commands and
   keyboard shortcuts for primary actions, watchOS keeps one task per screen, visionOS keeps content within comfortable
   reach (load `visionos-spatial-design`).
7. Write each finding as: screen/state, convention, observed behavior, severity (critical/major/minor), native fix.

## Validation

- Each finding cites a capture, a test, or a reproducible interaction, not memory of how the screen looks.
- Accessibility findings were checked with the setting actually on (VoiceOver, Bold Text, Increase Contrast,
  Reduce Motion, largest text), or are marked NOT RUN.
- A reviewer who did not build the screen can reproduce every critical and major finding from the report alone.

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
Responsible persona: `ui-accessibility-reviewer`
Required recheck interval: 90 days.
