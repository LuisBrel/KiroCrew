# Liquid Glass: native, restrained, availability-safe

## Layer decisions
Apple separates the floating control/navigation layer from content. For FieldBrief, keep job evidence, notes, forms and report pages on calm standard surfaces. System navigation should adopt the current platform material; don't place a second glass background around an already glass-styled toolbar. [D01: Materials](https://developer.apple.com/design/human-interface-guidelines/materials) · [D07: Meet Liquid Glass](https://developer.apple.com/videos/play/wwdc2025/219/).

Start with a system Button, toolbar, NavigationStack, List and sheet. A custom visual effect is not necessary just because the deployment SDK supports it. In particular, never apply `glassEffect` to every photo tile, form section or table row.

## API and fallback contract
Custom Liquid Glass APIs are iOS 26+; the app's proposed minimum remains iOS 17. Build with the required modern SDK, use `if #available(iOS 26.0, *)` or an appropriately annotated implementation, and retain a useful older-system native style. Do not imitate unsupported Liquid Glass with translucent gradients. SDK availability and minimum deployment are different. [D03: API availability](https://developer.apple.com/documentation/swiftui/view/glasseffect(_:in:)).

The starter's `FBGlassActions` is a reference control cluster for a future media toolbar. On iOS 26 it uses the native glass Button style in one container. On older OS versions it uses bordered buttons. It is shown only in the Debug gallery, not added around existing system toolbars. The shipping prototype continues using native navigation.

## Custom effect exceptions
Use regular glass as the initial custom-control choice. Clear glass is an exception requiring media-specific legibility tests, not a premium theme toggle. Don't assume a white label works over every bright photo. Audit dimming, contrast, and live scrolling with real backgrounds. Account for user-selected glass appearance and accessibility settings rather than forcing your own translucency. [D01: Materials](https://developer.apple.com/design/human-interface-guidelines/materials).

When custom effects truly need to merge, put neighboring effects in a shared `GlassEffectContainer`; tune its spacing deliberately. Apply the glass effect after sizing/padding the custom content. Use stable identities for transitions, and don't create a container per list row. Native button styles already handle interaction; don't stack a second custom effect on them. [D02: Custom views](https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views) · [D08: SwiftUI design](https://developer.apple.com/videos/play/wwdc2025/323/).

## Rejection examples
- Transparent report paper, text fields over noisy photos, nested glass panels.
- `.clear` everywhere, custom toolbar backgrounds covering the system material, global tint on all content.
- Feature detection by device model or hard-coded screenshots instead of OS availability.
- Raising the minimum OS without an approved audience tradeoff.
- Calling a code sample visually approved before running it.

## Required verification
Render light/dark, reduced transparency, increased contrast, large text, bright/dark media and older-OS fallback. Scroll behind the real navigation. Test both touch and iPad pointer/keyboard. Record OS and SDK; an iOS 26 preview does not establish iOS 17 behavior. Profile custom effects if frame time or energy worsens. A native compilation and a human visual inspection are separate required evidence.
