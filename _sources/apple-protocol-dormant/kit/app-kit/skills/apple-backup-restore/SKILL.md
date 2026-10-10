---
name: backup-restore
description: Design or test restorable job/media backups, safe import, checksums, schema compatibility and atomic recovery without data loss.
---

# Backup Restore

## When to use
Design non-destructive portable backup and hostile-import defenses. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/02_DATA_AND_BACKUP.md; starter/FieldBriefCore/. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Define manifest/schema versions, relative asset names, lengths and hashes; distinguish integrity from authenticity.
2. Enforce bounded extraction, traversal and symlink defenses, canonical containment and duplicate/case/Unicode collision checks.
3. Validate the complete staging copy and show a preview before committing; remap IDs on copy import.
4. Test export/restore after reinstall and damaged, interrupted, oversized, stale or unsupported archives.

## Deliverables
Backup service, versioned fixture, round-trip checks and recovery UX. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
The core lexical path check is insufficient alone. Never overwrite unrelated jobs or require Pro to recover the user's own data. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A09,A30. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Use a manifest with schema version, immutable IDs, file counts, declared byte lengths and hashes. Reject absolute paths, dot traversal, symlinks, normalized collisions and unexpected members. Bound compressed and expanded sizes, number of files and decode sizes. Restore into a staging area, validate all references, then atomically swap or merge with a rollback copy. Simulate interrupted restore; the original store remains usable. Give users a verification summary without exposing secrets.

## Workflow
Use `workflows/05_DATA_MIGRATION_RECOVERY.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G032 | Backup and restore round-trip verified on device | project_policy |
| G033 | Archive quotas/path/symlink/hash protections tested | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A09 — App Privacy details](https://developer.apple.com/app-store/app-privacy-details/)
- [A30 — Model your schema with SwiftData](https://developer.apple.com/videos/play/wwdc2023/10195/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
