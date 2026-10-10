# Apple publication map — reference baseline 6 September 2026
This is a comprehensive **workflow and conditional-check map**, not a guarantee that every jurisdiction or future Apple policy is covered. Consult per-source review status; not every retained API reference was reread in this edition. Current official requirements govern the actual binary, storefronts and business model. Source IDs resolve in `research/SOURCES.md`. Detailed evidence lives in `compliance/release-gates.json`.

## 1. Seller and agreements
Choose the legal seller and understand what identity/contact information will be public. Individual enrollment is possible for this proposed app; an organization is not inherently mandatory. Use an Apple Account with required security; the annual program fee is normally USD 99 or regional equivalent (A04, A05). Organizations need appropriate legal authority/entity verification. Set team roles with least privilege.

Before charging, the authorized account holder completes paid agreements and banking/tax information (A07). Determine Small Business eligibility rather than assuming a reduced fee (A06). For EU storefronts, declare trader status, complete applicable verification and understand public contact display (A08). Local business registration, income tax, consumer obligations and cross-border data rules depend on the seller and territories; qualified advice may be required. This kit does not invent the owner's residence or legal entity.

Decide whether to use Apple's standard EULA or a legally reviewed custom agreement (A37). A custom agreement is not universally required and does not replace the privacy policy. Record the decision in `templates/EULA_DECISION.md`.

## 2. Project identity and signed build
Create the correct explicit App ID, bundle identifier and App Store Connect record (A25). Keep display name, package identity, product IDs, entitlements and provisioning consistent. Use version/build values that match the submitted archive. Production signing belongs to the owner's authorized team, not credentials embedded in a repository.

Since April 28, 2026, iOS/iPadOS uploads require their version 26 SDK or later; verify the current requirement and supported released Xcode/macOS combination before every archive (A02, A03). A beta shown in Apple's compatibility table is not automatic permission to distribute with it. Deployment target is a separate product choice.

## 3. Functional completeness and safety
The actual release must implement its advertised work, handle errors, provide adequate native usefulness and avoid concealed/reviewer-only functionality (A01). For FieldBrief, durable photos, readable PDF, backup, restore and transaction handling are essential product gates. A polished mockup, empty container or prototype with demo data is not the submission.

Use only public APIs and appropriate capabilities. Do not add background modes, executable downloads or broad filesystem access without a justified supported implementation. Offer reviewer access to all relevant functionality and explain any unusual setup. Our no-account V1 needs instructions and synthetic sample data, not fabricated login credentials.

## 4. Privacy, permissions and security
Audit actual app code, SDKs and traffic (A09–A14). Generate accurate App Privacy answers; provide a reachable public privacy policy and an in-app route. Runtime permission explanations, `.xcprivacy` declarations and store privacy labels are different artifacts. Required-reason APIs and listed SDK requirements need their own inventory. Do not copy a reason code because another project uses it.

Selected-photo import and user-directed export minimize access. Camera, microphone, location, contacts, tracking or speech permissions apply only if those features actually use them. No account means no app-account deletion workflow for V1; local deletion/export still matter. If accounts are added, in-app account deletion and the related retention/deauthorization flows must be implemented (A13).

## 5. Monetization
The proposed digital Pro unlock uses StoreKit (A15–A18). Product metadata, entitlements, localized pricing and restore must work. Submit the first IAP of each product type with a new version as required (A18). Subscriptions have their own value/disclosure/management obligations (A35); V1 is not a subscription.

External links and alternative billing/distribution differ by storefront and program (A01). This kit intentionally uses standard App Store terms and StoreKit rather than asserting one global rule or using a web checkout as a workaround. Payment for a tradesperson's real-world work would be a separate feature/business flow, not the app's digital Pro purchase.

## 6. Store presentation
Complete app information, categorization, pricing/territories, support, privacy URL, copyright, rights declarations, age questionnaire, review contact and version metadata (A20, A23). Screenshots must match actual available functionality on offered device families (A21). App previews are optional; a genuine final icon is needed. Do not claim AI, cloud sync, certified reports or an accessibility feature that the submitted build does not provide.

Current limits include 4,000 characters for description, 170 for promotional text and 100 **bytes** for keywords (A20). Use the exact Connect fields as the final validator; localizations can change byte counts. Accessibility Nutrition Labels are described as voluntary on the checked page; claim only tested support (A24).

## 7. Export compliance and regional checks
Complete encryption/export determination based on the actual code, libraries and distribution (A22). Do not mechanically set `ITSAppUsesNonExemptEncryption = NO`. Investigate documentation requirements if the implementation falls outside exemptions. Choose territories deliberately and review region-specific content, data, age and trader obligations.

## 8. Beta, review and release
Run simulator, real-device and TestFlight tests, distinguishing sandbox purchases from real revenue (A19). Keep required backend services available if one is ever introduced. Prepare clear review instructions and the IAP review material. Resolve all required release gates, then the owner authorizes upload/submission. Approval is Apple's determination, not the output of a script.

After approval, confirm availability, purchase/restore, support URLs, privacy disclosures and reporting on the actual production build. Continue monitoring data-loss, export and billing incidents; maintain compatible migrations and a support channel. A one-time purchase still creates ongoing software-maintenance obligations.
