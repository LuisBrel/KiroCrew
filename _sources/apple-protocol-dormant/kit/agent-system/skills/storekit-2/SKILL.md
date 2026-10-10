---
name: storekit-2
description: "Use when implementing or reviewing in-app purchases with StoreKit 2: Product loading, purchase flow, Transaction verification, Transaction.updates, entitlements, restore, subscriptions, refunds, and StoreKit testing."
---

> Detailed compatibility reference. Start with `storekit-commerce`; this retained card is not separately auto-discovered.

# StoreKit 2

## Purpose

Model products and entitlements, verify transactions, observe updates, support restore and cancellation, and use local StoreKit configurations for tests.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Model products and entitlements, verify transactions, observe updates, support restore and cancellation, and use local StoreKit configurations for tests.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Load products with Product.products(for:) and display product.displayPrice; a hard-coded price string is a fail.
- Handle every Product.PurchaseResult case (success, userCancelled, pending) and every VerificationResult, granting content only for .verified transactions and calling transaction.finish() afterwards.
- Start a Transaction.updates listener at app launch so Ask to Buy approvals, renewals and refunds made outside the app are applied.
- Derive entitlements from Transaction.currentEntitlements (and revocationDate) rather than a locally stored flag, and offer a restore action that calls AppStore.sync().
- For subscriptions, read Product.SubscriptionInfo status for grace period, billing retry and expiry, and provide a manage-subscription entry point.
- Test with a .storekit configuration file in Xcode and with SKTestSession in unit tests, covering interrupted purchases, refunds, expiry and failed verification.
- If a server is involved, verify signed transactions or use the App Store Server API and notifications instead of trusting the client.

## Apple guidance

- [StoreKit framework reference](https://developer.apple.com/documentation/storekit)
- [In-app purchase HIG](https://developer.apple.com/design/human-interface-guidelines/in-app-purchase)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **StoreKit 2** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `ios-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
