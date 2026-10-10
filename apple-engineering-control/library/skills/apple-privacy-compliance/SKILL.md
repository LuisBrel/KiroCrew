---
name: privacy-compliance
description: Audit permissions, data flows, SDK manifests, required-reason APIs, App Privacy and policy accuracy before privacy-sensitive changes.
---

# Privacy Compliance

## When to use
Keep disclosures aligned with actual data and SDK behavior. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then compliance/; docs/apple/APPLE_PUBLICATION_MAP.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Inventory app, SDK, support, analytics and export flows; identify recipients, retention and user controls.
2. Audit required-reason APIs and SDK manifests/signatures against current Apple sources.
3. Produce separately the runtime purpose strings, final privacy manifest, store privacy answers and reviewed policy.
4. Verify traffic and denial paths on the archived build; update inventories for every new service/capability.

## Deliverables
Dated data/permission/SDK audit and evidence-backed declarations with unresolved legal decisions flagged. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Never auto-select Data Not Collected or encryption exemptions. Local-first does not negate user exports, OS backup or support processing. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A09,A10,A11,A12,A13,A14,A22. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Audit the actual archive, dependencies, permission prompts, network calls, logs and support flow. Local storage, user-directed sharing, diagnostics to us and third-party telemetry are distinct flows. Keep purpose strings, App Privacy disclosures and privacy manifests consistent but separate. A required-reason code is justified by actual API use. Account deletion, AI transfer consent, tracking and regional rules are conditional on implemented behavior. Escalate unresolved legal applicability; do not claim legal certification.

## Workflow
Use `workflows/07_PRIVACY_AND_POLICY.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G036 | Actual data map matches archived build | apple_requirement |
| G037 | Public HTTPS privacy policy is final and accessible | apple_requirement |
| G038 | In-app policy/support routes work | apple_requirement |
| G039 | Purpose strings match implemented permissions | apple_requirement |
| G040 | Required-reason API usage audited | apple_requirement |
| G041 | Final privacy manifest evaluated and embedded correctly | apple_requirement |
| G042 | Third-party SDK manifests/signatures audited if present | apple_conditional |
| G043 | Store privacy labels match app and SDK flows | apple_requirement |
| G044 | Tracking/ATT decision documented | apple_conditional |
| G045 | Network/log capture reviewed for personal data | apple_requirement |
| G046 | File protection and sensitive export review tested | apple_requirement |
| G047 | Dependency licenses and secret scan reviewed | apple_requirement |
| G048 | Encryption export determination truthfully completed | apple_conditional |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A09 — App Privacy details](https://developer.apple.com/app-store/app-privacy-details/)
- [A10 — Third-party SDK requirements](https://developer.apple.com/support/third-party-SDK-requirements/)
- [A11 — Privacy manifest files](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)
- [A12 — Required-reason API declarations](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api)
- [A13 — Account deletion](https://developer.apple.com/support/offering-account-deletion-in-your-app/)
- [A14 — Tracking and user privacy](https://developer.apple.com/app-store/user-privacy-and-data-use/)
- [A22 — Encryption export compliance](https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance/)
- [A32 — Embed the Photos picker: privacy and selection](https://developer.apple.com/videos/play/wwdc2023/10107/)
- [A41 — Privacy manifests — official WWDC23 transcript](https://developer.apple.com/videos/play/wwdc2023/10060/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
