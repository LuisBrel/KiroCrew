---
name: backend-api
description: Design optional hosted API and database services only after activation; enforce tenant authorization, idempotency, limits and restore tests.
---

# Backend Api

## When to use
Design and implement a team backend only after activation approval. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/05_BACKEND_AND_SYNC.md; optional-backend/. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Confirm owner-approved provider, region, cost cap and data-processing decisions before provisioning.
2. Implement explicit contracts and tenant/object authorization; private storage URLs expire and scope to approved assets.
3. Validate uploads and requests, enforce quotas/idempotency, redact logs and return actionable safe errors.
4. Add isolation, migration, restore, rate-limit and incident tests before exposing any endpoint.

## Deliverables
Reviewed API/schema, server-side authorization tests, operations plan and measured cost model. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
No service-role keys in clients, no public buckets by default, no insecure permissive RLS, no assumption that the sample schema is a deployed secure service. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A09,A29. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Inactive in V1. Before activation, require tenant/user authorization on every object route, typed validation, pagination, rate and size limits, idempotency, short-lived upload URLs, retention and explicit deletion. Test horizontal privilege escalation, replay, retries and partial failures. Do not put service-role credentials in the client. The supplied schema is not a deployed API; RLS policies and server authorization require adversarial integration tests. Record regions, subprocessors, backup restoration and ongoing costs.

## Workflow
Use `workflows/10_OPTIONAL_SERVICES.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G075 | Cloud backend tenant isolation/deletion/retention if added | apple_conditional |

### Source links to recheck

- [A09 — App Privacy details](https://developer.apple.com/app-store/app-privacy-details/)
- [A29 — CloudKit overview](https://developer.apple.com/icloud/cloudkit/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
