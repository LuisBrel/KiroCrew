---
name: macos-distribution
description: Choose Mac App Store versus direct Developer ID distribution, sandbox/notarization, updates and licensing for a separate Mac product.
---

# Macos Distribution

## When to use
Implement a deliberate native Mac distribution route when justified. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/apple/MAC_DISTRIBUTION.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Choose Mac App Store vs direct Developer ID distribution; document capabilities/payment/update implications.
2. Design real Mac windows, menus, keyboard, printing and user-selected file access.
3. Apply correct sandbox or hardened-runtime settings for the chosen route. The owner runs codesign, notarytool and stapler on the Mac after an explicit yes; the agent only prepares those commands.
4. Test on a clean Mac without development tools and record Gatekeeper/update behavior.

## Deliverables
Mac-specific product ADR, signed artifact procedure and actual clean-system test evidence. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Notarization is not App Store review. Do not assume broad disk access, a Mac target exists, or the developer's Mac is customer infrastructure. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A26,A27,A28. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Inactive as a dedicated product in V1. Decide Mac App Store, direct Developer ID distribution, or allowed iOS-on-Mac availability explicitly. Validate sandbox entitlements/user-selected access for the store route, or hardened runtime/signing/notarization/stapling for direct distribution. Use current notarization tooling and owner credentials, never legacy example passwords. Test clean-machine installation, update, quarantine and removal. Do not confuse notarization with App Review.

## Workflow
Use `workflows/10_OPTIONAL_SERVICES.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G079 | Native Mac sandbox or Developer ID/notarization if distributed | apple_conditional |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A26 — Developer ID for direct Mac distribution](https://developer.apple.com/developer-id/)
- [A27 — App Sandbox](https://developer.apple.com/documentation/security/app-sandbox)
- [A28 — Notarizing macOS software](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
