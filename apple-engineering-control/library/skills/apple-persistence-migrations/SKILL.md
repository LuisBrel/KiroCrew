---
name: persistence-migrations
description: Change SwiftData schemas, repository logic or durable media references; require migration fixtures and non-destructive recovery.
---

# Persistence Migrations

## When to use
Implement durable local SwiftData storage with safe evolution. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/02_DATA_AND_BACKUP.md; starter/FieldBriefCore/. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Define release-one VersionedSchema and explicit migration plan. Keep UUIDs stable and numbering derived.
2. Implement JobRepository with explicit saves, revision/conflict semantics and value snapshots.
3. Coordinate asset lifecycle with record commits; recover staging safely after termination.
4. Test fixtures from every shipped schema, protected-data conditions, low disk, interruption and corrupt stores.

## Deliverables
Production persistence adapter, migration fixtures, recovery path and no-data-loss test evidence. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Never delete/reset the store or fall back to empty memory when migration fails. Do not claim passing in-memory tests validates SwiftData. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A30,A31. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Create old-schema fixtures, migrate in an isolated directory, reopen, count records and resolve media references. Cover disk full, interruption between file copy and record commit, duplicate IDs and incompatible future schemas. Save failures must be visible and recoverable. Never clear the store to make a test pass. A rollback is tested against the same media layout, not only the database. Persist known-good data before pruning abandoned staging files.

## Workflow
Use `workflows/05_DATA_MIGRATION_RECOVERY.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G022 | Durable real data replaces in-memory demonstration | project_policy |
| G023 | Create/edit/archive/reorder works after relaunch | project_policy |
| G026 | Interrupted import/save preserves valid records | project_policy |
| G027 | Versioned schema and migration tests passed | project_policy |
| G028 | No destructive fallback on store errors | project_policy |
| G034 | Deletion/archiving semantics and confirmations tested | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A09 — App Privacy details](https://developer.apple.com/app-store/app-privacy-details/)
- [A30 — Model your schema with SwiftData](https://developer.apple.com/videos/play/wwdc2023/10195/)
- [A31 — SwiftData inheritance and schema migration](https://developer.apple.com/videos/play/wwdc2025/291/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
