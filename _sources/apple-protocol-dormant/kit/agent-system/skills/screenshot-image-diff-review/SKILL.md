---
name: screenshot-image-diff-review
description: "Use when reviewing screenshots or image diffs of an Apple app UI, such as baseline versus candidate comparison, perceptual thresholds, dark mode, Dynamic Type, RTL or device-size regressions before approving a baseline."
---

> Detailed compatibility reference. Start with `visual-quality`; this retained card is not separately auto-discovered.

# Screenshot and image-diff review

## Purpose

Use deterministic fixtures and perceptual thresholds, inspect side-by-side and diffs, separate approved baselines, and never auto-approve movement.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Use deterministic fixtures and perceptual thresholds, inspect side-by-side and diffs, separate approved baselines, and never auto-approve movement.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Baseline and candidate come from the same device or simulator model, OS runtime, scale factor, locale, time zone, appearance and Dynamic Type size, and the review records all of them. Failure looks like a runtime upgrade being reviewed as a UI change.
- Volatile content is frozen before capture: fixed clock and dates, seeded fixture data, animations disabled (UIView.setAnimationsEnabled(false) or a disabled-animation Transaction), caret hidden, and local placeholder images instead of network images. Failure looks like a small nonzero diff on every run.
- The status bar is normalized with xcrun simctl status_bar override, and safe-area, Dynamic Island and home-indicator regions are checked on notched and non-notched devices. Failure looks like clock or battery changes flagged as regressions while clipped content under the sensor housing is missed.
- Each diff is inspected side by side, as an overlay or difference image, and against a stated per-surface tolerance; tolerance is never raised globally to turn a run green. Failure looks like precision lowered to 0.9 to silence a real regression.
- Every changed surface is reviewed in dark mode, increased contrast, the largest accessibility text size and one right-to-left locale. Failure looks like a light-mode-only approval that ships unreadable dark-mode text or mirrored icons that should not mirror.
- Every changed region is classified as intended, regression or noise, and a new baseline needs a named human approver plus the criterion it satisfies; an agent never accepts a baseline on its own. Failure looks like re-recorded references committed inside the same change with no reviewer.
- Reference, actual and diff images are kept with the result (XCTAttachment with lifetime .keepAlways, or the CI artifact store) so a reviewer can open them without rerunning. Failure looks like a red check with no visual evidence attached.

## Apple guidance

- Dark mode appearance: https://developer.apple.com/design/human-interface-guidelines/dark-mode
- Right-to-left layout mirroring: https://developer.apple.com/design/human-interface-guidelines/right-to-left
- Layout and safe areas: https://developer.apple.com/design/human-interface-guidelines/layout

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Screenshot and image-diff review** is checked.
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
Responsible persona: `build-test-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
