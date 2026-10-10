---
name: accessibility-localization
description: Audit or implement VoiceOver, Dynamic Type, focus, contrast, iPad layouts, string catalogs and locale-safe formatting.
---

# Accessibility Localization

## When to use
Test inclusive interaction and truthful accessibility claims. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/product/UX_SPEC.md; templates/APP_STORE_METADATA.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Use semantic labels/values/hints and a sensible reading order; expose image phase and reorder controls accessibly.
2. Run essential tasks with VoiceOver, largest Dynamic Type, increased contrast and Reduce Motion.
3. Externalize user strings; format dates, numbers and prices by locale. Test long text, RTL and plural forms.
4. Only claim store accessibility features demonstrated on the supported device/build matrix.

## Deliverables
Task-based accessibility report, localized string inventory and corrected layout snapshots. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Fail overlapping required content, unlabeled icon-only actions, color-only status, truncated prices or unsupported accessibility labels. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A24,A34. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Test focus order, spoken labels and values, actionable controls, text enlargement, contrast and reduced motion on real supported layouts. Format money/dates/plurals using locale APIs. Confirm PDF fonts and line breaks for the actual languages. Never assert accessibility-label support merely because native controls were used. Keep sample outputs free of customer data and inspect exported documents separately from UI accessibility.

## Workflow
Use `workflows/04_SIMULATOR_FEEDBACK.md` from KIT_ROOT.

## Native review requirements (v2.2)
Follow the [accessibility implementation guide](../../docs/design/ACCESSIBILITY.md). Include native audit tests plus manual VoiceOver, keyboard, settings, large text and actual translated strings. Check logical order and focus after errors/dismissal. Never silence audit classes wholesale or claim supported App Store accessibility features based on a preview. Preview injection does not replace system-settings evidence.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G063 | VoiceOver/Dynamic Type/contrast/RTL checks recorded | project_policy |
| G064 | Accessibility label claims reflect tests | apple_conditional |

### Source links to recheck

- [A24 — Accessibility Nutrition Labels](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels/)
- [A34 — Human Interface Guidelines: accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility)
- [D04 — HIG: Typography](https://developer.apple.com/design/human-interface-guidelines/typography)
- [D06 — HIG: Color](https://developer.apple.com/design/human-interface-guidelines/color)
- [D10 — Elevate the design of your iPad app — WWDC25](https://developer.apple.com/videos/play/wwdc2025/208/)
- [D15 — Perform accessibility audits for your app — WWDC23](https://developer.apple.com/videos/play/wwdc2023/10035/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
