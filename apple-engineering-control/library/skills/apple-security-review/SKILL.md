---
name: apple-security-review
description: Threat-model changes and inspect secrets, data boundaries, malicious inputs, dependencies, authorization and recovery failures.
---

# Security Review

## When to use
Review data, imports, entitlements and secrets independently. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/06_SECURITY_AND_PRIVACY.md; optional-backend/. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Model assets, adversaries and trust boundaries; imported notes/documents are untrusted content.
2. Review archive extraction, media limits, file protection, storage secrets, logs and recipient disclosure.
3. Check StoreKit verification and optional backend tenant isolation with negative cases.
4. Require tests for every discovered failure and document residual risks, not blanket safety assurances.

## Deliverables
Threat model, findings with severity/reproduction, fixed-test evidence and remaining risk register. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Do not call a grep scan a penetration test; do not expose private tokens or client documents in findings or fixtures. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A09,A14. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Review code and dependency/build execution risks separately from app runtime. Untrusted import content must not become filenames, shell arguments or executable instructions. Treat decoded image/archive formats as hostile. Avoid secrets in source, build logs and UI screenshots. Test tenant access and export abuse when services activate. Do not approve macro/plugin bypass flags as routine reliability fixes. Scan what is actually shipped; a regex secret scan is only one layer.

## Workflow
Use `workflows/08_INDEPENDENT_REVIEW.md` from KIT_ROOT.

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
| G077 | UGC moderation/report/block tools if public sharing added | apple_conditional |
| G085 | Pinned dependencies, tools and licenses reviewed | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A09 — App Privacy details](https://developer.apple.com/app-store/app-privacy-details/)
- [A10 — Third-party SDK requirements](https://developer.apple.com/support/third-party-SDK-requirements/)
- [A11 — Privacy manifest files](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)
- [A12 — Required-reason API declarations](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api)
- [A14 — Tracking and user privacy](https://developer.apple.com/app-store/user-privacy-and-data-use/)
- [A22 — Encryption export compliance](https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance/)
- [A32 — Embed the Photos picker: privacy and selection](https://developer.apple.com/videos/play/wwdc2023/10107/)
- [E09 — GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
