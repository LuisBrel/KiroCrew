---
name: appstore-release
description: Prepare an exact App Store candidate, metadata, review instructions and conditional requirements; block on missing evidence or owner approval.
---

# Appstore Release

## When to use
Prepare an evidence-backed App Store submission and review response. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/apple/SUBMISSION_RUNBOOK.md; templates/; compliance/. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Refresh current policy/SDK/agreements and check seller/territory status.
2. Match archive identity, screenshots, feature claims, privacy and product metadata.
3. Test actual reviewer access and prepare clear instructions for paid/local features.
4. Run fail-closed release preflight; hand the exact artifact and declarations to the owner for approval.

## Deliverables
Submission dossier, linked gate evidence, reviewer notes and post-release verification plan. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
No guaranteed approval, dummy accounts, dead support links, hidden features or substituted declarations merely to pass a form. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A02,A18,A20,A21,A22,A23. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Prepare a candidate from a known clean revision and capture the archive identity. Recheck current rules, supported toolchain, paid product setup, privacy, age/content answers, rights, EULA and territories. Review instructions must let Apple exercise all advertised functions without hidden bypasses. Attach required first-product IAP review information. Only an authorized owner approves upload/submission. A complete evidence file or successful preflight never guarantees approval.

## Workflow
Use `workflows/09_RELEASE_CANDIDATE.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G068 | Current age questionnaire answered accurately | apple_requirement |
| G069 | Review contact/instructions and test data verified | apple_requirement |
| G071 | Owner approves exact archive/price/territories/submission | apple_requirement |
| G080 | Alternative payments/distribution territory-specific terms if selected | apple_conditional |
| G081 | Children/regulated-content assessment if scope changes | apple_conditional |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A02 — Upcoming submission requirements](https://developer.apple.com/news/upcoming-requirements/)
- [A07 — Paid agreements](https://developer.apple.com/help/app-store-connect/manage-agreements/sign-and-update-agreements/)
- [A18 — Submit an In-App Purchase](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-in-app-purchase/)
- [A20 — Version information and metadata](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information/)
- [A21 — Screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/)
- [A22 — Encryption export compliance](https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance/)
- [A23 — Age-rating questionnaire](https://developer.apple.com/help/app-store-connect/manage-app-information/set-an-app-age-rating/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
