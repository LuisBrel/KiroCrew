---
name: source-maintenance
description: Recheck official rules and tool docs without confusing page fetching with semantic verification.
---

# Source Maintenance

## When to use
Recheck official rules and tool docs without confusing page fetching with semantic verification.

## Required context
Follow KIT_ROOT/REPO_ROOT definitions in AGENTS.md. Read core steering, current status, the task and its applicable gate/source IDs. Do not read unrelated credentials or all skills at once.

## Procedure
1. Resolve stable source IDs used by the task's gates. Check verification depth, last semantic review and scope, then consult the official source directly.
2. Run `check_sources.py` for age/status; use explicit `--fetch` only for permitted public HTTPS observations. Unreadable pages, failed requests and absent baselines stay unresolved.
3. Compare actual clauses/API contract with our stored decisions, including effective dates and territory. A 200 response or matching hash does not establish semantic validity.
4. Create a source-review note and update only actually reviewed entries. Map changed rules to requirements, skills, config, code and tests; invalidate affected release receipts.
5. Before release, record a fresh source-review attestation bound to the exact candidate and covering all applicable source IDs. Do not automatically accept terms, change app capabilities or upgrade tools.

## Deliverables and stop conditions
Dated review notes, registry diff, impacted-gate tasks and a source check report. Report inherited/index-only/JavaScript-only sources honestly.

## Verification
Run the appropriate checks with exact command/revision/exit evidence. Record blocked platform work as NOT RUN. Do not authorize publication, account actions or purchases from a skill.

## Workflow
Use `workflows/14_SOURCE_UPDATES.md` from KIT_ROOT.

## v2.1 operational corrections

Use bounded official endpoint observations and deliberate `review_source.py` review. Treat JS shells, challenge pages, inaccessible Markdown and failed HTTPS as unresolved. Full browser reading is not a standalone HTTP baseline; old WWDC guidance supplements but never silently substitutes a current API contract.

See [repair ledger](../../FIXES.md), [native runbook](../../docs/engineering/NATIVE_VALIDATION.md) and [migration workflow](../../workflows/15_KIT_UPGRADE.md).

## Structured Apple pages (v2.2)
An official DocC JSON endpoint may supply content when its HTML shell requires JavaScript. Explicitly register `fetch_url` and `content_profile: apple_docc_v1`; don't infer or approve unknown redirects. The normalizer retains availability, body, declarations and topics while excluding navigation/legal noise. Review hash baselines separately from semantic claims; source retrieval never approves code or closes release gates.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G070 | All policy/SDK/terms sources refreshed before submission | project_policy |
| G089 | Fresh policy review is bound to this release candidate | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A02 — Upcoming submission requirements](https://developer.apple.com/news/upcoming-requirements/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [A07 — Paid agreements](https://developer.apple.com/help/app-store-connect/manage-agreements/sign-and-update-agreements/)
- [A08 — EU Digital Services Act trader requirements](https://developer.apple.com/help/app-store-connect/manage-compliance-information/manage-european-union-digital-services-act-trader-requirements/)
- [E01 — Agent Skills specification](https://agentskills.io/specification)
- [T03 — XcodeBuildMCP latest release endpoint](https://api.github.com/repos/getsentry/XcodeBuildMCP/releases/latest)
- [A39 — Meet StoreKit 2 — official WWDC21 transcript](https://developer.apple.com/videos/play/wwdc2021/10114/)
- [A40 — Proactive purchase restoration — official WWDC22 transcript](https://developer.apple.com/videos/play/wwdc2022/110404/)
- [A41 — Privacy manifests — official WWDC23 transcript](https://developer.apple.com/videos/play/wwdc2023/10060/)
- [A42 — Photos picker data loading — official WWDC22 transcript](https://developer.apple.com/videos/play/wwdc2022/10023/)
- [D01 — HIG: Materials](https://developer.apple.com/design/human-interface-guidelines/materials)
- [D02 — Applying Liquid Glass to custom views](https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views)
- [D03 — SwiftUI glassEffect(_:in:) availability](https://developer.apple.com/documentation/swiftui/view/glasseffect(_:in:))
- [D04 — HIG: Typography](https://developer.apple.com/design/human-interface-guidelines/typography)
- [D05 — HIG: Buttons](https://developer.apple.com/design/human-interface-guidelines/buttons)
- [D06 — HIG: Color](https://developer.apple.com/design/human-interface-guidelines/color)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->

## Canonical concurrent-review protection

Within Apple Protocol, source reviews commit through the parent catalog API.
The receipt must bind the canonical URL, reviewer, scope, normalization, observation
and prior-review identity. A stale proposal must be regenerated. Do not bypass a
busy lock or update only a derived view. If canonical state commits but a view write
fails, retain the receipt and regenerate the views before continuing verification.
