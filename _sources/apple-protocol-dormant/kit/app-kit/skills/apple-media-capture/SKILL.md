---
name: media-capture
description: Implement camera/photo import, ownership, permissions, downsampling and media lifecycle with cancellation and failure handling.
---

# Media Capture

## When to use
Implement bounded photo capture/import without unnecessary access. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/03_MEDIA_AND_PDF.md; compliance/permissions.json. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Use selected PhotosPicker imports; request camera only at the implemented capture action.
2. Validate type/size/dimensions, copy to app-owned storage and handle temporary provider lifetimes and cancellation.
3. Create bounded thumbnails/export derivatives while preserving originals and orientation.
4. Stage transactions and expose per-file failures; strip unnecessary GPS from shared derivatives.

## Deliverables
Media service, permissions UX, interruption tests and representative memory measurements. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Fail on full-library scanning without a product need, persisted temp URLs, unbounded parallel decoding, silently omitted photos or invented metadata. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A32,A33. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Prefer user-selected photo import and request camera access only when needed. Treat imported paths, metadata and image decoders as untrusted. Enforce limits before decoding; copy into app-owned storage with stable IDs and controlled filenames. Test limited access, denied access, cloud-backed selection not downloaded, corrupt image, unsupported type and cancellation. EXIF location should not silently escape through a report/export. Use small synthetic fixtures; originals are never sent to an AI service in V1.

## Workflow
Use `workflows/05_DATA_MIGRATION_RECOVERY.md` from KIT_ROOT.

## Loaded-media boundary

A selected PhotosPicker item is not yet an owned durable file. Handle per-item delayed/failed asset loading, preserve previously saved work, and test an unavailable iCloud asset. Store owned copies with cancellation and recovery behavior. The related current API reference remains flagged until fully reviewed; the official WWDC sources supplement its rationale.

## Content integrity and presentation (v2.2)
Keep original evidence separate from derived thumbnails; downsample before display, handle orientation and import cancellation, and avoid image work in view body. Preserve text if media fails. Never send customer photos to visual-review agents/cloud services without appropriate permission. See [frontend performance](../../docs/design/PERFORMANCE.md).

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G024 | Batch media imports copy into owned storage | project_policy |
| G025 | Camera/picker denial and cancellation handled | project_policy |
| G029 | Missing/corrupt media clearly handled | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A32 — Embed the Photos picker: privacy and selection](https://developer.apple.com/videos/play/wwdc2023/10107/)
- [A33 — SwiftUI PhotosPicker sample](https://developer.apple.com/documentation/photokit/bringing-photos-picker-to-your-swiftui-app)
- [A42 — Photos picker data loading — official WWDC22 transcript](https://developer.apple.com/videos/play/wwdc2022/10023/)
- [D09 — Optimize SwiftUI performance with Instruments — WWDC25](https://developer.apple.com/videos/play/wwdc2025/306/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
