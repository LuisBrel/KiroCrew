---
name: release-account-setup
description: Prepare owner-controlled Apple membership, seller, agreement, payment, trader and EULA decisions.
---

# Release Account Setup

## When to use
Prepare owner-controlled Apple membership, seller, agreement, payment, trader and EULA decisions.

## Required context
Follow KIT_ROOT/REPO_ROOT definitions in AGENTS.md. Read core steering, current status, the task and its applicable gate/source IDs. Do not read unrelated credentials or all skills at once.

## Procedure
1. Have the owner choose legal seller type and understand public seller/contact details. Individual and organization enrollment differ; organization is not universally mandatory.
2. Recheck current enrollment/security requirements and membership price. The checked standard is US$99 per membership year with regional pricing; do not purchase or enroll on behalf of the owner.
3. Prepare an owner checklist for Paid Apps Agreement, banking, tax and commission-program status. The Account Holder accepts agreements; the agent only prepares non-sensitive instructions and status records.
4. Decide distribution territories, EU trader assessment, relevant verification/public contacts and local legal advice needs. Do not infer nationality/residence/entity from timezone or language.
5. Match App ID, bundle ID, Connect record and product IDs. Decide Apple standard EULA versus a reviewed custom agreement. Resolve support/privacy URLs and final rights/name clearance.
6. Store only status, reviewer/date and approved redacted evidence pointers. Bank details, identity documents, contracts with private information and signing keys are not coding-agent context.

## Deliverables and stop conditions
OWNER_DECISIONS.md updates and redacted owner attestations. Stops: unresolved authority, missing membership/paid setup, unsupported declarations or any request to fabricate owner approval.

## Verification
Run the appropriate checks with exact command/revision/exit evidence. Record blocked platform work as NOT RUN. Do not authorize publication, account actions or purchases from a skill.

## Workflow
Use `workflows/02_MAC_CONFIGURATION.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G001 | Seller identity and public-name choice | apple_requirement |
| G003 | Target territory/legal obligations reviewed | apple_conditional |
| G004 | Owner authorizes chosen scope and price | project_policy |
| G006 | Support/update funding decision recorded | project_policy |
| G007 | Developer membership active | apple_requirement |
| G008 | Account security and least-privilege roles checked | project_policy |
| G009 | Bundle ID and Connect app record match | apple_requirement |
| G010 | Paid agreement accepted by authorized human | apple_requirement |
| G011 | Banking and tax information complete | apple_requirement |
| G012 | Commission program status known; not assumed | apple_conditional |
| G013 | Trader declaration/verification reviewed for territories | apple_conditional |
| G082 | EULA choice and public terms reviewed by owner | apple_conditional |

### Source links to recheck

- [A04 — Developer Program enrollment](https://developer.apple.com/programs/enroll/)
- [A05 — Membership pricing and program details](https://developer.apple.com/programs/whats-included/)
- [A06 — App Store Small Business Program](https://developer.apple.com/app-store/small-business-program/)
- [A07 — Paid agreements](https://developer.apple.com/help/app-store-connect/manage-agreements/sign-and-update-agreements/)
- [A08 — EU Digital Services Act trader requirements](https://developer.apple.com/help/app-store-connect/manage-compliance-information/manage-european-union-digital-services-act-trader-requirements/)
- [A25 — Register an App ID](https://developer.apple.com/help/account/identifiers/register-an-app-id/)
- [A37 — App Store Connect: standard and custom end-user license agreements](https://developer.apple.com/help/app-store-connect/manage-app-information/provide-a-custom-license-agreement/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
