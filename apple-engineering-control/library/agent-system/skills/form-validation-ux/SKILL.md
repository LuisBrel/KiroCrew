---
name: form-validation-ux
description: "Use when building or reviewing SwiftUI or UIKit forms: validation timing, inline field errors, preserved input, VoiceOver error announcements, focus on the first invalid field, and server conflicts."
---

> Detailed compatibility reference. Start with `design-system`; this retained card is not separately auto-discovered.

# Form validation UX

## Purpose

Validate at an appropriate time, keep messages specific and colocated, preserve input, announce errors, focus summaries, and distinguish server conflicts.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Select representative states and platform contexts.
2. Review against semantic tokens and native conventions rather than pixel preference.
3. Apply this skill's central rule: Validate at an appropriate time, keep messages specific and colocated, preserve input, announce errors, focus summaries, and distinguish server conflicts.
4. Record reproducible findings with screenshots only as supporting evidence.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Validate on submit and when a field loses focus (`onSubmit`, `@FocusState` changes), not on every keystroke, and never before the user has touched the field.
- Each message sits next to its field and says how to fix it ("Enter a date after today"), not "Invalid input"; color is never the only signal.
- After a failed submit, move focus to the first invalid field with `@FocusState` and post an announcement (`AccessibilityNotification.Announcement` or `UIAccessibility.post(notification: .announcement, argument:)`).
- Entered values survive failures, rotation, backgrounding and server errors; the submit button blocks double submission while a request is in flight.
- Fields set `textContentType`, `keyboardType` and `autocorrectionDisabled()` correctly so AutoFill and the keyboard help.
- Server 422 field errors map back onto fields, 409 conflicts show what changed and offer reload or overwrite, and transport failures keep input and offer retry.
- UI-test empty, boundary, invalid and pasted input, plus the largest Dynamic Type size so messages do not clip.

## Apple guidance

- [HIG text field guidance](https://developer.apple.com/design/human-interface-guidelines/text-fields)
- [SwiftUI Form reference](https://developer.apple.com/documentation/swiftui/form)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Form validation UX** is checked.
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
Responsible persona: `content-designer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
