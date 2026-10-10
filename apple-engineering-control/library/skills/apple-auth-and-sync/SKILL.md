---
name: auth-and-sync
description: Add optional accounts or synchronization with authentication, deletion, conflict handling and offline-safe behavior; not enabled for V1.
---

# Auth And Sync

## When to use
Implement optional identity, deletion and conflict-safe synchronization. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/05_BACKEND_AND_SYNC.md; optional-backend/. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Choose account/CloudKit path via ADR and explain why local-only cannot serve the buyer.
2. Verify tokens server-side; for provider login check issuer/audience/expiry/signature and nonce where relevant.
3. Implement version checks, bounded tombstones, offline queues and conflict copies rather than silent last-write-wins loss.
4. Test account deletion, tenant removal, sign-out, lost access, quota exhaustion and restoring old backups.

## Deliverables
Auth threat model, account/deletion UX, sync protocol and multi-client conflict tests. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
JWT decode is not verification. Signing in with Apple is not universally required; assess actual login flow and applicable policy exceptions. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A13,A29. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Inactive in V1. Define identity, account recovery, credential storage, logout and account deletion before adding login UI. Sync needs tombstones, version checks, conflict handling, retries and deterministic duplicate prevention. Never treat CloudKit sync as a complete portable backup. Test two devices offline, concurrent edits, revoked access, server deletion and reinstall. If a third-party primary login is used, revisit the applicable equivalent-login rule and exceptions rather than copying an old checkbox.

## Workflow
Use `workflows/10_OPTIONAL_SERVICES.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G073 | Account creation/deletion flow if accounts added | apple_conditional |
| G074 | Primary social-login equivalent option if applicable | apple_conditional |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A13 — Account deletion](https://developer.apple.com/support/offering-account-deletion-in-your-app/)
- [A29 — CloudKit overview](https://developer.apple.com/icloud/cloudkit/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
