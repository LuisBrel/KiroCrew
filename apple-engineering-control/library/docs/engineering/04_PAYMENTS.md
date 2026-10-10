# Payments implementation
Sources: A15–A18, A35, A01. V1 selects standard StoreKit digital-feature purchase; it does not implement alternative regional payment programs.

## Product design
Create one non-consumable with an owner-controlled identifier such as `your.bundle.pro`. Obtain its localized display name, price and description from `Product.products(for:)`. App Store Connect owns actual pricing and availability. The configuration placeholder `example.fieldbrief.prototype.pro` must be replaced consistently in code, tests and Connect.

The purchase service exposes loading/available/unavailable/pending/cancelled/verified/error states. Verify StoreKit transaction results before enabling paid features. Observe current entitlements on launch and transaction updates throughout the session; handle revocation/refund and family/ownership changes if supported. Finish verified processed transactions; do not finish arbitrary unverified data as a successful sale. Re-evaluate state after a verified update. Restore calls `AppStore.sync()` only following an explicit user action, then rechecks entitlements.

An offline device with valid locally available signed StoreKit entitlement may remain entitled; a network error must not be converted into a permanent revocation. Never substitute a `UserDefaults.isPro` Boolean for transaction verification. Unknown/pending is not purchased. Do not require a new login to access an already purchased local product.

## Free tier/data access
Paid gating applies to creating more active jobs and new Pro customization. Reading, viewing existing assets, backup, ordinary report export and deletion remain accessible after refund or entitlement uncertainty. The portable entitlement policy is only a pure policy function; the StoreKit adapter must supply the verified state.

## Test matrix
Local StoreKit testing → sandbox device → TestFlight → production smoke checks after owner release. Cases: success, cancel, pending/Ask to Buy, deferred approval, duplicate transaction, interrupted purchase, missing product, offline launch, restore after reinstall, refund/revoke, price localization and user changing Apple ID. Sandbox/TestFlight purchases are not sales validation.

The native `PurchaseStore.swift` is a starter adapter that must be compiled and independently tested on Mac. It is not production-certified. Review worker isolation and update-task lifecycle when integrating it into scene/application lifecycle.

## Submission
The first IAP of each product type is submitted with a new app version (A18). Prepare review screenshot, localization, price and reviewer path. No hidden free unlock for reviewers in a release build. Reviewer testing uses Apple's purchase environment and the actual visible flow.

If subscriptions are added later, define real ongoing value, billing period, renewal/trial disclosures, subscription management and server-notification handling if used. Do not rename a simple one-time local feature as a subscription solely to charge more.
