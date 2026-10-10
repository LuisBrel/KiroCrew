# Audit privacy, permissions, SDKs and regional obligations


**Load:** `privacy-compliance`, `apple-security-review`, `release-account-setup`, `appstore-release`.

1. Enumerate every input/storage/recipient: photos, EXIF/location, customer addresses, reports, backups, purchase metadata, logs, crash diagnostics, analytics, SDKs, website/support forms and developer tools. Distinguish **app runtime** collection from development-tool telemetry and coding-provider uploads.
2. Update `compliance/data-map.json`, permissions and SDK inventory to match actual code. Include retention, purpose, consent, export/deletion, encryption, access and reviewer. Local-first is not permission to guess “Data Not Collected.”
3. Trace native APIs and transitive SDKs to required-reason categories. Use approved reasons only when they accurately describe the shipped behavior; do not paste a permissive reason list. Validate privacy-manifest placement/aggregation in an archive and inspect applicable SDK manifest/signature requirements.
4. Request permissions at the point of need, with accurate purpose strings and refusal paths. Prefer user-selected media access where appropriate; do not request full photo-library, location or microphone access for a feature that does not need it.
5. Review GDPR/other relevant jurisdiction obligations with qualified advice where necessary. The kit gives engineering controls, not a legal determination. Record EU trader status and verification/public contact decisions with the owner.
6. Publish real privacy/support pages; check that their claims, version, retention, providers and contact routes match the app. A template URL or blank policy is a blocker.
7. Activate conditional gates for accounts, social/UGC, children/regulated claims, subscription, AI transmission, cloud sync, alternative payments and Mac. Newly introduced collection resets the review even if the previous release passed.
8. Recheck A01/A08–A14/A22/A23/A24 and affected sources before release. Use [source updates](14_SOURCE_UPDATES.md); HTTP success does not constitute a compliance review.

**Output:** data map, permission matrix, SDK inventory, privacy answers, source-review note and redacted owner decisions. **Stop:** undisclosed destination, unnecessary permission, unsupported legal/security claim, inaccessible deletion route or unreviewed data transfer.
