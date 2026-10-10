# Prepare and authorize a release candidate


**Load:** `release-account-setup`, `appstore-release`, `signing-ci`, `privacy-compliance`, `storekit-commerce`, `evidence-traceability`.

1. Freeze a candidate commit and version/build. Confirm selected Git checkout is clean, release branch protection is appropriate and dependencies/toolchain are recorded. The kit registry is a template: preserve canonical gate definitions while filling evidence in a candidate copy under `.local/`.
2. Complete the [seven user requirement groups](../docs/steering/SEVEN_REQUIREMENTS.md). Owner handles enrollment, legal agreements, banking/tax, trader declarations and final publication authorization.
3. Test all supported devices/OS scenarios, actual native integrations, migration/backup/restore, purchase/restore and accessibility. Produce real report exports and inspect every layout class. Apply conditional gates rather than deleting them.
4. Review icons, real screenshots, name rights, descriptions, category, age-rating questions, pricing, support/privacy URLs, accessibility claims, encryption/export questions and regional availability against the exact binary. Explain every non-obvious and paid feature in review notes. No account is needed for V1, so do not invent demo credentials; if accounts are later added, provide working reviewer access.
5. Reread all applicable primary sources for this release. The two-day freshness gate is **our project policy**, not an Apple rule. A global last-checked date or successful download does not replace source-level semantic review.
6. Archive and signing are Mac-only owner steps: stop here on a host without Xcode. Archive and sign only after the owner's explicit, action-specific yes for this exact commit and build; the owner runs the signing step on the Mac with the Keychain identity, and agents only prepare the command. Store sensitive artifacts outside the public repo. Record exact artifact SHA-256 and a redacted review record for each applicable gate; N/A requires rationale and named review.
7. Validate a candidate copy:
   ```sh
   python3 scripts/release_preflight.py --repo /absolute/repo --trust-repo \
     --gates /absolute/repo/.local/releases/CANDIDATE.json
   ```
   Pass `--trust-repo` only after reviewing the repository's git config and filters: the clean-checkout check runs `git status`, which can run them. Without it the check reports the checkout as unverified and blocks.
   Owner authorization must bind action scope, build, commit and artifact hash. A passing result is a local evidence check, **not** proof of Apple approval or an instruction to upload. Missing/old evidence, placeholders and unselected conditional gates block.
8. Owner explicitly approves the next external action: upload to TestFlight, submit for review, release manually, or publish a phased release. These are different scopes. No script in this kit performs them automatically.
9. Record Apple's actual outcome, monitor crash/support/purchase signals and use [incident recovery](11_INCIDENT_AND_RECOVERY.md). Address rejection with evidence; do not hide functionality or evade review.

**Output:** exact candidate, current evidence, source review, owner authorization and verified App Store metadata. **Stop:** any unresolved required gate. Agreement/private-account checks cannot be completed from public research.
