---
name: qa-testing
description: Build a risk-based unit, integration, UI, device and regression test plan; report exact execution evidence and untested behavior.
---

# Qa Testing

## When to use
Establish reproducible layered tests and honest completion evidence. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/07_TESTING_AND_CI.md; compliance/release-gates.json. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Run kit validation and portable Swift tests; save exact commands, versions and exit codes.
2. Build native UI/adapters on supported Xcode and run simulator workflows; run real-device workflows only after the owner's explicit yes for the device and build.
3. Exercise failed saves, import cancellation, long reports, backup restoration and payment revocation.
4. Map every release gate to actual build-specific evidence and flag unrun tests clearly.

## Deliverables
Test report with passed/failed/not-run separation, fixtures and independent release-gate review. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Portable Linux tests cannot validate SwiftUI, camera, signing or App Store approval. No invented coverage percentages. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A19. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Use domain unit tests, native adapter tests, simulator UI tests, real-device workflows and field pilots as distinct evidence levels. Name tests after acceptance criteria and keep deterministic fixtures. Reproduce a failure before fixing it, preserve the regression test and inspect results rather than inferring success from compilation. Test target must contain actual tests: an empty or skipped suite is not a pass. Capture exact revision, environment, destination, command, result and limitations.

## Workflow
Use `workflows/08_INDEPENDENT_REVIEW.md` from KIT_ROOT.

## v2.1 operational corrections

Require meaningful nonzero tests. Portable core success is not app integration success. Run both native bundles, inspect xcresult counts and test trees, retain failures/skips as blockers, and use real device coverage for camera, storage and recovery. A result schema mismatch is an investigation, not permission to invent evidence.

See [repair ledger](../../FIXES.md), [native runbook](../../docs/engineering/NATIVE_VALIDATION.md) and [migration workflow](../../workflows/15_KIT_UPGRADE.md).

## Frontend verification (v2.2)
Keep native test bundles and Debug-only gallery routing. `frontend_contract.py` prevents selected structural regressions; `visual_review.py` checks review coverage and artifact integrity. Neither renders the app. Include negative states, genuine system settings and manual assistive input. Pass evidence must identify which screen/state was actually exercised; never substitute a core-only receipt.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G059 | Portable core suite passes on recorded commit | project_policy |
| G060 | Native adapters and UI compile on supported Xcode | project_policy |
| G061 | Real-device camera/Files/share tests passed | project_policy |
| G065 | TestFlight field pilot completed; sandbox not sales | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [A19 — TestFlight](https://developer.apple.com/testflight/)
- [A32 — Embed the Photos picker: privacy and selection](https://developer.apple.com/videos/play/wwdc2023/10107/)
- [T01 — XcodeGen ProjectSpec](https://github.com/yonaskolb/XcodeGen/blob/2.46.0/Docs/ProjectSpec.md)
- [E12 — GitHub macOS 15 runner image and installed Xcode versions](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)
- [D15 — Perform accessibility audits for your app — WWDC23](https://developer.apple.com/videos/play/wwdc2023/10035/)
- [D13 — Create UI prototypes using agents in Xcode — WWDC26](https://developer.apple.com/videos/play/wwdc2026/227/)
- [T12 — jsonschema: explicit local reference resolution and Registry migration](https://python-jsonschema.readthedocs.io/en/stable/referencing/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
