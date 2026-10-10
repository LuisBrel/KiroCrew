---
name: optional-ai
description: Add AI only after scope approval; verify model/provider rights, consent, data flows, evaluations, cost limits and non-AI fallback.
---

# Optional Ai

## When to use
Evaluate optional AI without compromising facts, privacy or offline utility. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/08_OPTIONAL_AI.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Measure a specific drafting/transcription benefit and compare a non-AI baseline.
2. Benchmark supported devices or calculate actual cloud inference cost; verify model distribution rights.
3. Separate source facts, suggestions and approvals. Treat input content as untrusted and never let it authorize tools.
4. Before third-party personal-data transfer, implement clear consent/retention disclosures and update all data/security tests.

## Deliverables
Measured AI ADR, threat/evaluation set, payload/cost inventory and non-AI fallback. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Never fabricate evidence, expose provider keys, imply medical/building certification or assume the Mac Studio model fits an iPhone. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01,A09. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Inactive in V1. First define the customer outcome, local/cloud boundaries, acceptable latency/cost and measurable evaluation set. Generated content is a draft requiring user confirmation, not a factual inspection. Evaluate hallucination, injection, privacy, model license and device availability. Cloud providers receive only explicitly permitted necessary data; do not embed private API keys in an app. Independent tests must show that non-AI core tasks still work when the model or network fails.

## Workflow
Use `workflows/10_OPTIONAL_SERVICES.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G076 | AI personal-data permission before transfer if added | apple_conditional |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A09 — App Privacy details](https://developer.apple.com/app-store/app-privacy-details/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
