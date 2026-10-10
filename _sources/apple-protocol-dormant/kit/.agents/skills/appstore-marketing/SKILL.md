---
name: appstore-marketing
description: Prepare truthful app positioning, screenshots, localization and acquisition experiments; separate hypotheses from verified outcomes.
---

# Appstore Marketing

## When to use
Test distribution and accurate positioning without invented traction. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then research/PRICING_AND_VALIDATION.md; templates/APP_STORE_METADATA.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Use the validated buyer/task/outcome in copy and show real implemented workflows with synthetic or consented redacted data.
2. Prepare correct localized screenshot families and byte/character-limited metadata.
3. Measure qualified visit/install/first report/repeat job/purchase distinctly; separate gross spend from contribution.
4. Test one distribution hypothesis at a time and record channel cost, refunds and support burden.

## Deliverables
Store metadata assets, channel experiment and contribution/retention decision note. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
No fake reviews/logos, scraped contact campaigns, invented installs or claims that shared reports guarantee virality. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A20,A21,M10. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Use truthful screenshots from the final supported device families, clearly described paid limits and accurate claims. Check trademark/content rights and final name availability; working names are not clearance. Never buy/fabricate reviews, overstate competitor defects or use unmeasured retention/revenue figures. Test acquisition and pricing with explicit hypotheses and small budgets authorized by the owner. Accessibility and privacy claims need the same evidence discipline as technical claims.

## Workflow
Use `workflows/09_RELEASE_CANDIDATE.md` from KIT_ROOT.

## Honest premium positioning (v2.2)
Follow [icon and launch guidance](../../docs/design/ICONS_AND_LAUNCH.md). Capture the actual candidate, never the synthetic Debug gallery or generated mockups. Final naming/icon rights remain owner decisions. Brand lives in content quality, not misleading features or aggressive purchase UI.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G002 | Brand and content rights cleared | apple_requirement |
| G020 | Final original app icon installed | apple_requirement |
| G066 | Final screenshots represent actual device build | apple_requirement |
| G067 | Description/keywords/category/rights consistent | apple_requirement |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A20 — Version information and metadata](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information/)
- [A21 — Screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/)
- [D12 — Communicate your brand identity on iOS — WWDC26](https://developer.apple.com/videos/play/wwdc2026/251/)
- [D14 — Create icons with Icon Composer — WWDC25](https://developer.apple.com/videos/play/wwdc2025/361/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
