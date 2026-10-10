---
name: empty-loading-error-states
description: "Use when a SwiftUI or UIKit screen needs empty, loading, offline, partial, permission-denied or error states, such as ContentUnavailableView, ProgressView, skeleton placeholders or retry and recovery actions."
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Empty, loading, and error states

## Purpose

Provide truthful progress, useful empty guidance, stale and partial distinctions, permission recovery, retry constraints, and preserved user work.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Provide truthful progress, useful empty guidance, stale and partial distinctions, permission recovery, retry constraints, and preserved user work.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Each async screen models its states explicitly (for example an enum with idle, loading, loaded, empty, partial and failed cases) instead of inferring them from an optional or empty array, and every case has a preview or test. Failure looks like a blank list while a fetch is still running or after it failed.
- Empty results use ContentUnavailableView (iOS 17, macOS 14 and later) or an equivalent view with a title, a one-line reason and a next action; no-match search uses ContentUnavailableView.search. Failure looks like an empty screen with no explanation and nothing to tap.
- Loading uses ProgressView (determinate when progress is known) or .redacted(reason: .placeholder) on the real layout, and placeholder content is hidden from or labelled for VoiceOver. Failure looks like a spinner that never resolves, a layout jump when data arrives, or VoiceOver reading placeholder text.
- Errors distinguish offline, timeout, signed-out or permission denied, and server failure, each with a matching recovery (Retry, Sign in, Open Settings via UIApplication.openSettingsURLString). Failure looks like one generic 'Something went wrong' for every cause, or a Retry that cannot succeed.
- Retry is bounded and cancellable: loading runs in .task or .task(id:) so it cancels on disappear, and repeated taps never start parallel requests. Failure looks like duplicate network calls or a stale response overwriting newer data.
- During .refreshable or background refresh, already-loaded content stays visible with a stale or partial indicator, and a failed refresh never discards loaded data or the user's unsaved input. Failure looks like a pull-to-refresh error that replaces the list and loses a typed draft.
- State copy is localized, readable at the largest accessibility text sizes and in dark mode, and status changes that do not move focus are announced (AccessibilityNotification.Announcement or UIAccessibility.post). Failure looks like a truncated error at AX5 or a silent change for VoiceOver users.

## Apple guidance

- Loading content guidance: https://developer.apple.com/design/human-interface-guidelines/loading
- Progress indicator usage: https://developer.apple.com/design/human-interface-guidelines/progress-indicators
- Clear empty and error copy: https://developer.apple.com/design/human-interface-guidelines/writing

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Empty, loading, and error states** is checked.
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
