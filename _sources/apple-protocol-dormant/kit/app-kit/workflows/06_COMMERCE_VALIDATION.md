# Validate the Pro unlock and commercial setup


**Load:** `storekit-commerce`, `release-account-setup`, `privacy-compliance`, `qa-testing`.

1. Owner confirms seller identity and applicable agreement/banking/tax status. Keep only redacted completion attestations, not financial or tax documents, in agent-readable evidence.
2. Confirm the standard App Store payment route for selected storefronts. For this product the proposal is a non-consumable Pro unlock, not a subscription; pricing is a hypothesis. Change of business model requires an ADR and activation of conditional gates.
3. Match product IDs across App Store Connect, configuration and code. Display StoreKit-localized price, not a hard-coded currency. Core access, export, backup and deletion must handle offline or purchase-service failures without data loss.
4. Model available/unavailable, purchasing, canceled, pending, verified, unverified, revoked, restored and offline-known-entitlement states. Verify transactions before granting paid access; finish at the appropriate point and observe updates for the lifetime of the app.
5. Test local StoreKit configuration, sandbox/TestFlight separately: purchase, Ask to Buy/pending, user cancellation, interruption, restore, reinstall, refund/revocation, wrong product, network error, switching sandbox users and no duplicate grants. Simulated TestFlight purchases are not sales.
6. Provide visible restore action and explain its result. Avoid repeatedly forcing a purchase login on launch. Do not revoke read/export access to existing work because a transient entitlement refresh fails.
7. Review truthful paywall scope and purchase disclosure. Recheck Apple rules for a new storefront or external-payment approach rather than applying one region's exception globally.
8. Link screenshots, native tests, product setup and owner completion evidence to exact build/commit. Submit the IAP with the app where required, using review instructions that allow all paid functionality to be tested.

**Stop:** fabricated price/product status, unverified transactions, hidden recurring charge, missing restoration, or agreements incomplete. Sources A01/A07/A15–A18/A35/A37; requirements and evidence in the gate registry.
