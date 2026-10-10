---
name: swiftui-frontend
description: Build or review SwiftUI screens, navigation, forms, state and native interaction; include error and accessibility states.
---

# Swiftui Frontend

## When to use
Build native SwiftUI workflows with real empty/error/loading states. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/product/UX_SPEC.md; docs/product/PRD.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Map screens to acceptance IDs and build a complete create/edit/report vertical slice before visual extras.
2. Make view models inject repository/export/purchase services. Derive navigation from stable identities.
3. Handle denied permissions, missing files, storage failure, pending purchases and cancelled shares without losing drafts.
4. Adapt layout for iPad, large text, keyboard and RTL. Keep demo-only state visibly labeled until replaced.

## Deliverables
Native screen changes, previews with synthetic data, UI task tests and an accessibility handoff. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Do not represent an in-memory demo as saved user data, show cloud features that do not exist, or put critical actions only behind gestures. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A34. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
For every screen implement loading, empty, error, offline, cancellation and disabled-action states. Persist edits intentionally; warn before abandoning unsaved work. Use stable accessibility identifiers for tests rather than coordinates. Verify long localized strings, large text, small iPhone, iPad and rotation. Inspect actual screenshots from the selected build; do not present synthetic mockups as UI evidence. Every user-visible action needs a working path and a truthful result.

## Workflow
Use `workflows/04_SIMULATOR_FEEDBACK.md` from KIT_ROOT.

## Premium frontend contract (v2.2)
Before a UI task load `design-system` and `visual-quality`; add `liquid-glass` for navigation/material changes. Read the [screen-state contract](../../docs/design/SCREEN_STATES.md) and [adaptive input guide](../../docs/design/ADAPTIVE_INPUT.md). Use native containers and generated semantic tokens, preserve draft/error state, and avoid magic screen sizes. No production component is done without older-OS and accessibility-state checks. Run the bounded [frontend workflow](../../workflows/16_PREMIUM_FRONTEND.md). A prettier in-memory prototype is still an in-memory prototype.
Check the screen contract with `scripts/frontend_contract.py` from KIT_ROOT and keep `scripts/test_design.py`
green. Detail cards under `agent-system/skills/`: dynamic-type, reduced-motion, increased-contrast, rtl-review, long-string-review, switch-control-keyboard-access, empty-loading-error-states, apple-hig-review, sf-symbols, state-management, deep-link-routing, search, uikit-interoperability, pointer-hover, haptics, file-photo-handling, onboarding-flows, visionos-spatial-design.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G023 | Create/edit/archive/reorder works after relaunch | project_policy |
| G060 | Native adapters and UI compile on supported Xcode | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [A34 — Human Interface Guidelines: accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility)
- [D01 — HIG: Materials](https://developer.apple.com/design/human-interface-guidelines/materials)
- [D04 — HIG: Typography](https://developer.apple.com/design/human-interface-guidelines/typography)
- [D05 — HIG: Buttons](https://developer.apple.com/design/human-interface-guidelines/buttons)
- [D08 — Build a SwiftUI app with the new design — WWDC25](https://developer.apple.com/videos/play/wwdc2025/323/)
- [D10 — Elevate the design of your iPad app — WWDC25](https://developer.apple.com/videos/play/wwdc2025/208/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
