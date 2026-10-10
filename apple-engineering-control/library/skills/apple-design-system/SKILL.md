---
name: design-system
description: Define a coherent premium native design system, component contracts, token generation, screen hierarchy and brand boundaries.
---

# Design System

## Use and inputs
Use before adding or revising screens/components, branded styles, icons or token values. Read PROJECT_CONTEXT, the design brief, token and screen-state contracts. Identify actual user task, feature status and target OS before copying visual references.

## Procedure
1. Define primary information, action and state. Prefer a native structure with a purposeful content layer over a generic dashboard.
2. Select existing tokens and components. Introduce a new token only for a repeated justified need; update JSON then run the generator.
3. Define native behavior, long-text reflow, semantics, dark/contrast appearance, failure/cancellation and input. Brand details must not obscure evidence or standard navigation.
4. Add synthetic previews and meaningful state fixtures. Distinguish target product screens from reference gallery elements and incomplete code.
5. Run the design/static contract, native tests, and the visual matrix. Check the real report separately from the UI.

## Required outputs and stop conditions
Deliver updated design contract, implementation and evidence, not only a mood board. Stop if a screenshot promises unimplemented capabilities, fonts/assets are unlicensed, large text is hidden by scaling, or an aesthetic request would violate clear data/privacy warnings.

## Core reading
- [Design brief](../../docs/design/DESIGN_BRIEF.md)
- [Design system](../../docs/design/DESIGN_SYSTEM.md)
- [Icon and launch](../../docs/design/ICONS_AND_LAUNCH.md)
- [Canonical tokens](../../design/tokens.json)

The exact dimensions/palette choices are project policy. Follow generated source links below to recheck Apple's conventions.

## Verification
Run available native checks; record any Xcode, simulator, Instruments or device step this host cannot run as NOT RUN with the reason, and hand it back as a Mac step.

## Workflow
Use `workflows/16_PREMIUM_FRONTEND.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G020 | Final original app icon installed | apple_requirement |
| G021 | Supported device families/orientations tested | apple_requirement |
| G023 | Create/edit/archive/reorder works after relaunch | project_policy |
| G030 | PDF long-text/image/Unicode layout verified | project_policy |
| G063 | VoiceOver/Dynamic Type/contrast/RTL checks recorded | project_policy |
| G064 | Accessibility label claims reflect tests | apple_conditional |
| G066 | Final screenshots represent actual device build | apple_requirement |
| G067 | Description/keywords/category/rights consistent | apple_requirement |

### Source links to recheck

- [D04 — HIG: Typography](https://developer.apple.com/design/human-interface-guidelines/typography)
- [D05 — HIG: Buttons](https://developer.apple.com/design/human-interface-guidelines/buttons)
- [D06 — HIG: Color](https://developer.apple.com/design/human-interface-guidelines/color)
- [D10 — Elevate the design of your iPad app — WWDC25](https://developer.apple.com/videos/play/wwdc2025/208/)
- [D11 — Principles of great design — WWDC26](https://developer.apple.com/videos/play/wwdc2026/250/)
- [D12 — Communicate your brand identity on iOS — WWDC26](https://developer.apple.com/videos/play/wwdc2026/251/)
- [D14 — Create icons with Icon Composer — WWDC25](https://developer.apple.com/videos/play/wwdc2025/361/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
