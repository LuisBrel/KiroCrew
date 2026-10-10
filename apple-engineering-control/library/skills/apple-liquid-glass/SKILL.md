---
name: liquid-glass
description: Apply Apple Liquid Glass appropriately to native controls/navigation with availability guards, older-OS fallback and accessibility/performance review.
---

# Liquid Glass

## Use and inputs
Use when adopting or changing navigation materials, system/tool bars, floating controls or custom glass. Confirm actual SDK, minimum deployment and platform. Read [Liquid Glass guidance](../../docs/design/LIQUID_GLASS.md).

## Procedure
1. Determine whether this is control/navigation or content. Native system components first. Photos, observations and reports are content, not a glass gallery.
2. Keep custom iOS 26 APIs behind runtime availability. Preserve a native older-OS experience. Don't raise deployment solely to avoid writing a fallback.
3. For custom standalone controls, start with regular native styles. Use a shared effect container only where the interactions require it; do not double-wrap system toolbar glass.
4. Clear glass requires explicit media contrast evidence. Test bright/dark changing backgrounds, reduced transparency, increased contrast, large text and preferred glass appearance.
5. Inspect scrolling, transitions and actual Instruments data for costly effects. Stable state/identity and fewer custom layers are preferred to decorative morphing.

## Required outputs and negative cases
Supply the layer decision, guarded implementation, fallback, captures and relevant tests. Reject repeated glass content cards, fixed opaque toolbar overrides, unguarded APIs, opacity-only imitation, or unmeasured claims of perfect performance.

## Scope
The starter control cluster is a Debug-gallery reference only. It does not replace the real app's existing native toolbar. Code/schema checks are not native visual verification.

## Verification
Run available native checks; record any Xcode, simulator, Instruments or device step this host cannot run as NOT RUN with the reason, and hand it back as a Mac step.

## Workflow
Use `workflows/16_PREMIUM_FRONTEND.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G015 | Deployment target and API availability tested | apple_requirement |
| G021 | Supported device families/orientations tested | apple_requirement |
| G060 | Native adapters and UI compile on supported Xcode | project_policy |
| G062 | Low storage, background interruption and large job tested | project_policy |
| G063 | VoiceOver/Dynamic Type/contrast/RTL checks recorded | project_policy |
| G064 | Accessibility label claims reflect tests | apple_conditional |

### Source links to recheck

- [D01 — HIG: Materials](https://developer.apple.com/design/human-interface-guidelines/materials)
- [D02 — Applying Liquid Glass to custom views](https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views)
- [D03 — SwiftUI glassEffect(_:in:) availability](https://developer.apple.com/documentation/swiftui/view/glasseffect(_:in:))
- [D07 — Meet Liquid Glass — WWDC25](https://developer.apple.com/videos/play/wwdc2025/219/)
- [D08 — Build a SwiftUI app with the new design — WWDC25](https://developer.apple.com/videos/play/wwdc2025/323/)
- [D09 — Optimize SwiftUI performance with Instruments — WWDC25](https://developer.apple.com/videos/play/wwdc2025/306/)
- [A34 — Human Interface Guidelines: accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
