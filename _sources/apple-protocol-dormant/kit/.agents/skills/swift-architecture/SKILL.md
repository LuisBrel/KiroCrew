---
name: swift-architecture
description: Design Swift domain boundaries, concurrency, cancellation, dependency injection and testable interfaces before cross-module changes.
---

# Swift Architecture

## When to use
Maintain testable Swift modules, actor boundaries and dependency injection. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/ARCHITECTURE.md; starter/FieldBriefCore/. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Keep domain values Foundation-only, Codable/Sendable where appropriate; enforce invariants on decoded data too.
2. Use repository/service protocols and explicit injected dependencies. Do not access storage/network directly from a view.
3. Keep UI on MainActor and bounded file/media work off it. Pass snapshots, not live persistence contexts, across actors.
4. Make errors actionable; preserve cancellation and prevent partial state changes. Add a regression test before fixing an invariant.

## Deliverables
Small module change, protocol contract, tests and concurrency/error review. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Reject silent try? on critical saves, in-memory fallback after persistent failure, global mutable paid state and guessed availability of newer APIs. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A30,A31. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Separate UI intent, domain validation, persistence, media, reporting and commerce boundaries. Domain objects remain value types where possible; mutable repositories have explicit actor ownership. Bridge framework callbacks deliberately to the UI actor and test cancellation. Inject clock/UUID/repository interfaces rather than global mutable services. Do not silence strict-concurrency warnings with unchecked Sendable or blanket main-actor isolation without an explicit reason and stress tests.

## Workflow
Use `workflows/03_ENGINEERING_LOOP.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G022 | Durable real data replaces in-memory demonstration | project_policy |
| G060 | Native adapters and UI compile on supported Xcode | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [A30 — Model your schema with SwiftData](https://developer.apple.com/videos/play/wwdc2023/10195/)
- [A31 — SwiftData inheritance and schema migration](https://developer.apple.com/videos/play/wwdc2025/291/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
