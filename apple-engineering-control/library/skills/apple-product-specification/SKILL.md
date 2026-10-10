---
name: product-specification
description: Define the Apple app PRD, user flows, acceptance criteria, exclusions and pricing boundaries before feature implementation.
---

# Product Specification

## When to use
Convert validated customer work into a bounded product and acceptance tests. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/product/PRD.md; docs/product/BACKLOG.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Choose one buyer, trigger, output and existing alternative. State excluded customer segments.
2. Write each feature as an observable task with success, cancellation, error and recovery paths.
3. Keep local/no-account/non-AI constraints unless an approved ADR changes them.
4. Map requirements to backlog dependencies and release gates, including data recovery before monetization polish.

## Deliverables
Updated PRD IDs, user journey, out-of-scope list, acceptance cases and dependency-ordered task plan. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
A feature list with no negative tests or buyer validation is not a specification. Do not convert optional backend/AI ideas into required scope. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: M01,A01. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Define each acceptance case with precondition, action, observable result and persistence after relaunch. Keep report-generation, sharing and delivery as distinct states. A new cloud/auth/subscription feature reopens conditional gates; an ADR must name the migration, privacy, support and pricing impact before implementation. Maintain one product requirement for each behavior, not inconsistent copies in multiple skills.

## Workflow
Use `workflows/03_ENGINEERING_LOOP.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G035 | No unsupported certification/fact claims | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
