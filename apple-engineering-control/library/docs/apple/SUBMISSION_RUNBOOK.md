# Submission runbook
## Stage A — prepare the account and record
Owner confirms seller identity, program enrollment, agreements, banking/tax status, team permissions, chosen territories and trader declaration where applicable. Register the intended bundle ID and App Store Connect app. Record IDs without secrets in `config/project-decisions.json`. Re-check A02–A08 and A25.

## Stage B — create a reviewable release candidate
Generate/compile with supported Xcode, run the native/device matrix, set final version/build; then, only after the owner's explicit yes for this build, the owner archives and signs on the Mac with the Keychain identity (agents prepare the command and never run it). Verify supported devices/orientations, entitlement/provisioning match and dependency/license/privacy inventory. Remove prototype/demo-only banners only when replaced by real functionality. No development server endpoints, mock purchase flags, sample customer identities or placeholder URLs in a production archive.

## Stage C — store metadata and legal/data declarations
Complete localization, real screenshots and icon, description, support and privacy URLs, category, age questionnaire, content rights, export compliance and App Privacy answers. Complete Accessibility Nutrition Labels only for verified features. Review A09–A12 and A20–A24. Policy templates in this kit are not publish-ready legal documents.

## Stage D — commerce
The owner creates the actual non-consumable product; only after the owner's explicit yes for the device and build, the owner loads it on a sandbox device, then test purchase/restore/revocation and localized prices. Supply product localization/review screenshot and link the first IAP of the type to the app version (A18). Verify that existing user data can be exported without Pro. Do not use a hidden reviewer entitlement.

## Stage E — TestFlight and review notes
Run external beta review when required and record results from real field workflows (A19). Use synthetic example jobs, clear step-by-step instructions and a monitored review contact. If no login exists, state that plainly. If later login/hardware/backends are required, provide working access and deterministic instructions; do not let a temporary token expire during review.

## Stage F — preflight and owner authorization
Run `python3 scripts/release_preflight.py --repo /absolute/repo --gates CANDIDATE.json --trust-repo` (`--trust-repo` only after reviewing the repository's git config and filters; without it the clean-checkout check blocks). All required gates need evidence for the exact build. The script does not upload or certify approval. An authorized human reviews the archive, declarations, price and source changes, then explicitly authorizes upload/submission. Follow App Store Connect's current process and resolve automated processing issues without modifying facts to bypass them.

## Stage G — response to review
Read the cited guideline and reproduce the issue on the submitted build. Reply factually with steps/screenshots and the actual fix. Do not argue that another app does it or hide a feature remotely. If Apple misunderstood, explain the accessible behavior and provide evidence; use appeal channels when justified. Any new build reruns affected tests and updates metadata if behavior changes.

## Stage H — approved production release
Owner chooses release timing/territories. Verify product availability, purchase/restore, policy/support links, launch crashes, exports and expected privacy behavior. Preserve a versioned recovery plan. Rollout and legal obligations do not end at approval.

## Required release bundle
Archive/build identity; code commit; toolchain; test reports; privacy/data/SDK inventory; permission/encryption decisions; actual screenshots/icon; purchase IDs and review materials; policy/support pages; reviewer instructions/contact; owner approval; release notes and incident owner. Keep credentials out of it.
