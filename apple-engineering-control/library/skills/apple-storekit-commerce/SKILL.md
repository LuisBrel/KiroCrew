---
name: storekit-commerce
description: Implement or audit StoreKit purchases, verified entitlements, pending/cancel/refund states, restore and truthful localized paywalls.
---

# Storekit Commerce

## When to use
Integrate verified StoreKit purchases without trapping existing data. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/04_PAYMENTS.md; starter/AppleApp/PurchaseStore.swift. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Load actual localized products; handle absent products without hardcoding fallback prices.
2. Verify transaction results, inspect current entitlements and observe updates/revocations over app lifetime.
3. Treat pending/cancelled/unverified distinctly; finish only verified handled transactions; restore on user action.
4. Run local StoreKit, sandbox and device tests; attach the first-of-type IAP to the submitted app version.

## Deliverables
Purchase adapter, paid-feature policy, product configuration and lifecycle matrix. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Reject UserDefaults paid flags, hidden review bypasses, accidental test unlocks, repeated purchase prompts and treating sandbox transactions as revenue. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A15,A16,A17,A18. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Display Product-provided localized pricing and keep the purchase action user initiated. Verify transactions before granting access, finish handled transactions, observe updates and reconcile current entitlements at startup/foreground. Test pending, cancelled, unverified, refunded/revoked, offline and interrupted completion paths, including reinstall/restore. A cached grant is not an unbounded fake paid flag. Existing data export remains available even if Pro access changes. Align product type, ID, metadata and review material.

## Workflow
Use `workflows/06_COMMERCE_VALIDATION.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G049 | Real non-consumable product ID and metadata configured | apple_requirement |
| G050 | Localized price displayed from StoreKit | apple_requirement |
| G051 | Verified purchase success and cancellation tested | apple_requirement |
| G052 | Pending/unverified/offline states tested | apple_requirement |
| G053 | Transaction updates and revocation tested | apple_requirement |
| G054 | Restore after reinstall tested on real device | apple_requirement |
| G055 | Existing user data remains accessible after entitlement loss | project_policy |
| G056 | No hidden release reviewer unlock or external bypass | apple_requirement |
| G057 | First IAP of its type attached to app version | apple_requirement |
| G058 | IAP review screenshot and localization complete | apple_requirement |
| G078 | Subscription disclosures/lifecycle if subscriptions added | apple_conditional |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A15 — StoreKit overview](https://developer.apple.com/storekit/)
- [A16 — Current StoreKit entitlements](https://developer.apple.com/documentation/storekit/transaction/currententitlements)
- [A17 — StoreKit transaction updates](https://developer.apple.com/documentation/storekit/transaction/updates)
- [A18 — Submit an In-App Purchase](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-in-app-purchase/)
- [A35 — Auto-renewable subscriptions](https://developer.apple.com/app-store/subscriptions/)
- [A39 — Meet StoreKit 2 — official WWDC21 transcript](https://developer.apple.com/videos/play/wwdc2021/10114/)
- [A40 — Proactive purchase restoration — official WWDC22 transcript](https://developer.apple.com/videos/play/wwdc2022/110404/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
