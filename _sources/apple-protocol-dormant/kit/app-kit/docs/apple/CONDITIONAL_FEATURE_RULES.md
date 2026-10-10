# Conditional feature rules
Default V1 is narrow. Revisit this table whenever agents add a feature. These are trigger checks; source A01 controls exact App Review wording, with specific sources below.

| Added feature | New decisions, implementation and evidence needed |
|---|---|
| User account | Why needed; auth security; data retention/export; in-app account deletion; logout/session tests (A13) |
| Third-party primary social login | Assess equivalent privacy-preserving sign-in under guideline 4.8; Sign in with Apple often fulfills it; verify exceptions, not universalize |
| Cloud sync/team sharing | Region, processor contracts, tenant authorization, deletion propagation, backup, quotas, privacy labels and operational funding (A09, A29) |
| Third-party AI personal-data transfer | Explicit informed permission before sharing; payload/provider/retention disclosure; non-AI fallback; cost cap and output review |
| In-app audio recording/transcription | Relevant microphone/speech explanations, actual processing location, recording indication and permission-denied flow |
| Tracking/ads | Assess ATT, SDK collection and consent; ATT is not required for every kind of local analytics (A14) |
| Public social/UGC service | Content handling, reporting/blocking/contact, moderation operations and abuse response; private offline job notes do not automatically create a public network |
| Dating | Saturated-category differentiation, age/safety/privacy/moderation and sensitive-data considerations; not suitable as an incidental V1 addition |
| Health or regulated conclusions | Relevant professional/legal review, evidence and safety constraints; no unsupported diagnosis/certification claims |
| Children/Kids Category | Child privacy, parent controls, content, ads/SDK and external-action requirements; age rating alone is not the whole assessment |
| Subscription | Real recurring value; price/period/trial/renewal disclosure; restore/manage states; billing lifecycle tests (A35) |
| External checkout/link | Exact storefront/program/entitlement and current terms; legal review as appropriate; never infer globally allowed/forbidden |
| Live location/background work | Actual justified use, precise/coarse permission behavior, battery and lifecycle tests; no perpetual background assumption |
| Cloud photo portal | Access control, signed/revocable links, retention and accidental recipient disclosure tests |
| Model/executable downloads | License/size/network/storage audit; distinguish data/model assets from prohibited executable behavior |
| Native Mac distribution | Choose Mac App Store sandbox vs direct Developer ID/notarization; user-selected folders and public API constraints (A26–A28) |
| iOS alternate distribution | Separate eligibility, jurisdiction and Apple program requirements; not the same procedure as Mac notarization |
| Third-party content/API imports | Permission/license/API terms; rate limits; account access and copyright; no unauthorized scraping or media downloading |

Do not add all possible purpose strings or entitlements preemptively. A capability expands the review, security and operational surface. The owner must approve changes with external cost or user-data implications.
