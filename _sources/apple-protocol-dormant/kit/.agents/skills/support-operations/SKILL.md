---
name: support-operations
description: Handle app support, crash/purchase/data incidents and safe recovery using redacted evidence, regression tests and clear ownership.
---

# Support Operations

## When to use
Operate a paid product with recovery, honest support and safe updates. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/09_SUPPORT_AND_OPERATIONS.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Publish real monitored support/policy pages and a sustainable maintenance promise.
2. Triage data loss, privacy, purchases and report integrity before cosmetic issues.
3. Collect minimum redacted diagnostics with consent and a deletion schedule.
4. Ship versioned migrations, release notes and recovery plans; verify production behavior after each release.

## Deliverables
Support playbook, incident ownership, retained release record and customer-data handling policy. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Do not ask users to repurchase before checking restore; do not collect full client archives casually or promise instant rollback of migrated data. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A07,A09,A19. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Define response ownership, severity and a redacted diagnostic bundle. A data-loss report freezes destructive changes; preserve recoverable stores and walk through tested restore. Never ask for complete customer photo libraries or sensitive signing data. Document retention/deletion for support attachments and review privacy notices when that flow changes. A paid-once model still needs updates, refund handling and compatibility maintenance. Practice recovery before a production incident.

## Workflow
Use `workflows/11_INCIDENT_AND_RECOVERY.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G072 | Post-release checks and incident plan assigned | project_policy |
| G088 | Recovery rehearsal and support retention/deletion rules documented | project_policy |

### Source links to recheck

- [A07 — Paid agreements](https://developer.apple.com/help/app-store-connect/manage-agreements/sign-and-update-agreements/)
- [A09 — App Privacy details](https://developer.apple.com/app-store/app-privacy-details/)
- [A19 — TestFlight](https://developer.apple.com/testflight/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
