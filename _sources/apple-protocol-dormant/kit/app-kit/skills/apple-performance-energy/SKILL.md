---
name: performance-energy
description: Measure app launch, scrolling, media/PDF memory, storage and energy on real supported devices before performance claims.
---

# Performance Energy

## When to use
Measure media/report cost on supported devices and bound resource use. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/03_MEDIA_AND_PDF.md; docs/product/PRD.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Profile representative smallest-supported hardware, not only a high-RAM development Mac.
2. Set concurrency and image-resolution budgets; stream work where possible and cancel promptly.
3. Measure cold/open job latency, peak memory, storage growth, export duration and background/thermal behavior.
4. Report reproducible workloads and regressions; optimize measured bottlenecks without dropping evidence.

## Deliverables
Device/workload metrics, resource budgets and verified improvement with correctness retained. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
A fast synthetic desktop benchmark is not proof of iPhone performance. Never delete originals just to pass a memory test. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A03. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Choose representative largest jobs and measure peak memory, export time, responsiveness, storage growth and energy on supported physical devices. Set budgets as product targets, not invented benchmark results. Downsample images, avoid loading all originals into memory and keep expensive work off interactive paths. Test background interruption and low storage. Regressions require measurements from a comparable build/device, not only simulator timing.

## Workflow
Use `workflows/04_SIMULATOR_FEEDBACK.md` from KIT_ROOT.

## Photo-heavy frontend (v2.2)
Use the [performance scenarios](../../docs/design/PERFORMANCE.md). Bound thumbnail decoding/caches, stable row identities and effects. Measure on named devices with realistic/stress fixtures; preserve original media. No benchmark numbers are claimed by this kit. A smooth sample gallery doesn't establish performance for a 200-photo job.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G062 | Low storage, background interruption and large job tested | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [D09 — Optimize SwiftUI performance with Instruments — WWDC25](https://developer.apple.com/videos/play/wwdc2025/306/)
- [D02 — Applying Liquid Glass to custom views](https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
