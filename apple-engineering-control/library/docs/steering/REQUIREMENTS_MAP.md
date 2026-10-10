# Requirement-to-skill coverage

Generated from the canonical gate registry. Coverage means documented ownership, NOT implementation or legal certification.

| ID | Requirement | Basis | Primary skill | Sources | Applies to V1 |
|---|---|---|---|---|---|
| G001 | Seller identity and public-name choice | apple_requirement | release-account-setup | A04 | True |
| G002 | Brand and content rights cleared | apple_requirement | appstore-marketing | A01 | True |
| G003 | Target territory/legal obligations reviewed | apple_conditional | release-account-setup | A08 | True |
| G004 | Owner authorizes chosen scope and price | project_policy | release-account-setup | A07 | True |
| G005 | Buyer interviews and repeat-use pilot decision recorded | project_policy | market-validation | M01 | True |
| G006 | Support/update funding decision recorded | project_policy | release-account-setup | A05 | True |
| G007 | Developer membership active | apple_requirement | release-account-setup | A04, A05 | True |
| G008 | Account security and least-privilege roles checked | project_policy | release-account-setup | A04 | True |
| G009 | Bundle ID and Connect app record match | apple_requirement | release-account-setup | A25 | True |
| G010 | Paid agreement accepted by authorized human | apple_requirement | release-account-setup | A07 | True |
| G011 | Banking and tax information complete | apple_requirement | release-account-setup | A07 | True |
| G012 | Commission program status known; not assumed | apple_conditional | release-account-setup | A06 | True |
| G013 | Trader declaration/verification reviewed for territories | apple_conditional | release-account-setup | A08 | True |
| G014 | Released toolchain and upload SDK meet current minimum | apple_requirement | project-configuration | A02, A03 | True |
| G015 | Deployment target and API availability tested | apple_requirement | project-configuration | A03, D03 | True |
| G016 | Version/build/commit uniquely recorded | apple_requirement | project-configuration | A20 | True |
| G017 | Production signing and entitlements match | apple_requirement | signing-ci | A25 | True |
| G018 | No unnecessary capabilities/background modes | apple_requirement | project-configuration | A01 | True |
| G019 | No debug endpoints or secret credentials in archive | apple_requirement | signing-ci | A01 | True |
| G020 | Final original app icon installed | apple_requirement | appstore-marketing | A20, D14 | True |
| G021 | Supported device families/orientations tested | apple_requirement | project-configuration | A21, D10 | True |
| G022 | Durable real data replaces in-memory demonstration | project_policy | persistence-migrations | A01 | True |
| G023 | Create/edit/archive/reorder works after relaunch | project_policy | persistence-migrations | A01, D05 | True |
| G024 | Batch media imports copy into owned storage | project_policy | media-capture | A32 | True |
| G025 | Camera/picker denial and cancellation handled | project_policy | media-capture | A32 | True |
| G026 | Interrupted import/save preserves valid records | project_policy | persistence-migrations | A01 | True |
| G027 | Versioned schema and migration tests passed | project_policy | persistence-migrations | A30 | True |
| G028 | No destructive fallback on store errors | project_policy | persistence-migrations | A30 | True |
| G029 | Missing/corrupt media clearly handled | project_policy | media-capture | A01 | True |
| G030 | PDF long-text/image/Unicode layout verified | project_policy | pdf-reporting | A01, D04 | True |
| G031 | Sharing does not falsely claim delivery | project_policy | pdf-reporting | A01 | True |
| G032 | Backup and restore round-trip verified on device | project_policy | backup-restore | A01 | True |
| G033 | Archive quotas/path/symlink/hash protections tested | project_policy | backup-restore | A01 | True |
| G034 | Deletion/archiving semantics and confirmations tested | project_policy | persistence-migrations | A09 | True |
| G035 | No unsupported certification/fact claims | project_policy | product-specification | A01 | True |
| G036 | Actual data map matches archived build | apple_requirement | privacy-compliance | A09 | True |
| G037 | Public HTTPS privacy policy is final and accessible | apple_requirement | privacy-compliance | A09 | True |
| G038 | In-app policy/support routes work | apple_requirement | privacy-compliance | A09 | True |
| G039 | Purpose strings match implemented permissions | apple_requirement | privacy-compliance | A32 | True |
| G040 | Required-reason API usage audited | apple_requirement | privacy-compliance | A12 | True |
| G041 | Final privacy manifest evaluated and embedded correctly | apple_requirement | privacy-compliance | A11 | True |
| G042 | Third-party SDK manifests/signatures audited if present | apple_conditional | privacy-compliance | A10 | True |
| G043 | Store privacy labels match app and SDK flows | apple_requirement | privacy-compliance | A09 | True |
| G044 | Tracking/ATT decision documented | apple_conditional | privacy-compliance | A14 | True |
| G045 | Network/log capture reviewed for personal data | apple_requirement | privacy-compliance | A09 | True |
| G046 | File protection and sensitive export review tested | apple_requirement | apple-security-review | A09 | True |
| G047 | Dependency licenses and secret scan reviewed | apple_requirement | apple-security-review | A01 | True |
| G048 | Encryption export determination truthfully completed | apple_conditional | privacy-compliance | A22 | True |
| G049 | Real non-consumable product ID and metadata configured | apple_requirement | storekit-commerce | A15 | True |
| G050 | Localized price displayed from StoreKit | apple_requirement | storekit-commerce | A15 | True |
| G051 | Verified purchase success and cancellation tested | apple_requirement | storekit-commerce | A15 | True |
| G052 | Pending/unverified/offline states tested | apple_requirement | storekit-commerce | A16 | True |
| G053 | Transaction updates and revocation tested | apple_requirement | storekit-commerce | A17 | True |
| G054 | Restore after reinstall tested on real device | apple_requirement | storekit-commerce | A15 | True |
| G055 | Existing user data remains accessible after entitlement loss | project_policy | storekit-commerce | A01 | True |
| G056 | No hidden release reviewer unlock or external bypass | apple_requirement | storekit-commerce | A01 | True |
| G057 | First IAP of its type attached to app version | apple_requirement | storekit-commerce | A18 | True |
| G058 | IAP review screenshot and localization complete | apple_requirement | storekit-commerce | A18 | True |
| G059 | Portable core suite passes on recorded commit | project_policy | qa-testing | A01 | True |
| G060 | Native adapters and UI compile on supported Xcode | project_policy | qa-testing | A03, D15 | True |
| G061 | Real-device camera/Files/share tests passed | project_policy | qa-testing | A32, D10 | True |
| G062 | Low storage, background interruption and large job tested | project_policy | performance-energy | A01, D09 | True |
| G063 | VoiceOver/Dynamic Type/contrast/RTL checks recorded | project_policy | accessibility-localization | A34, D04, D06, D15 | True |
| G064 | Accessibility label claims reflect tests | apple_conditional | accessibility-localization | A24, A34 | True |
| G065 | TestFlight field pilot completed; sandbox not sales | project_policy | qa-testing | A19, D11 | True |
| G066 | Final screenshots represent actual device build | apple_requirement | appstore-marketing | A21, D12 | True |
| G067 | Description/keywords/category/rights consistent | apple_requirement | appstore-marketing | A20, D12 | True |
| G068 | Current age questionnaire answered accurately | apple_requirement | appstore-release | A23 | True |
| G069 | Review contact/instructions and test data verified | apple_requirement | appstore-release | A20 | True |
| G070 | All policy/SDK/terms sources refreshed before submission | project_policy | source-maintenance | A02 | True |
| G071 | Owner approves exact archive/price/territories/submission | apple_requirement | appstore-release | A07 | True |
| G072 | Post-release checks and incident plan assigned | project_policy | support-operations | A19 | True |
| G073 | Account creation/deletion flow if accounts added | apple_conditional | auth-and-sync | A13 | False |
| G074 | Primary social-login equivalent option if applicable | apple_conditional | auth-and-sync | A01 | False |
| G075 | Cloud backend tenant isolation/deletion/retention if added | apple_conditional | backend-api | A09 | False |
| G076 | AI personal-data permission before transfer if added | apple_conditional | optional-ai | A01 | False |
| G077 | UGC moderation/report/block tools if public sharing added | apple_conditional | apple-security-review | A01 | False |
| G078 | Subscription disclosures/lifecycle if subscriptions added | apple_conditional | storekit-commerce | A35 | False |
| G079 | Native Mac sandbox or Developer ID/notarization if distributed | apple_conditional | macos-distribution | A26 | False |
| G080 | Alternative payments/distribution territory-specific terms if selected | apple_conditional | appstore-release | A01 | False |
| G081 | Children/regulated-content assessment if scope changes | apple_conditional | appstore-release | A23 | False |
| G082 | EULA choice and public terms reviewed by owner | apple_conditional | release-account-setup | A37 | True |
| G083 | Skill routing and requirement coverage validated | project_policy | evidence-traceability | E01, E02 | True |
| G084 | Independent native build without unreviewed macro/plugin bypass flags | project_policy | xcodebuildmcp | T02, T04 | True |
| G085 | Pinned dependencies, tools and licenses reviewed | project_policy | dependency-supply-chain | E09, A10 | True |
| G086 | Target repository and clean release revision confirmed | project_policy | repo-bootstrap | E08 | True |
| G087 | Engineering-loop evidence is current and independent review completed | project_policy | engineering-loop | E07, D13 | True |
| G088 | Recovery rehearsal and support retention/deletion rules documented | project_policy | support-operations | A09 | True |
| G089 | Fresh policy review is bound to this release candidate | project_policy | source-maintenance | A01, A02, A07, A08 | True |
| G090 | Coding-agent skill/tool discovery smoke test recorded | project_policy | agent-orchestration | E02, E03, T06 | True |
