---
name: uikit-interoperability
description: "Use when wrapping UIKit or AppKit views in SwiftUI with UIViewRepresentable, UIViewControllerRepresentable or NSViewRepresentable plus a Coordinator, or hosting SwiftUI via UIHostingController."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# UIKit interoperability

## Purpose

Wrap UIKit only for justified capabilities, synchronize state without feedback loops, manage coordinators and lifetimes, and preserve accessibility.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Wrap UIKit only for justified capabilities, synchronize state without feedback loops, manage coordinators and lifetimes, and preserve accessibility.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- A wrapper exists only for a capability SwiftUI lacks on the minimum deployment target, and the justification (API and OS version) is recorded. Failure looks like wrapping UITextField for something TextField already does.
- makeUIView or makeUIViewController builds the view once, and updateUIView(_:context:) applies only changed values after comparing them, so an update can never trigger itself. Failure looks like a jumping cursor, an infinite update loop or the runtime warning about modifying state during a view update.
- Delegates, targets and data sources live in the Coordinator from makeCoordinator(), which writes back through a @Binding or closure, deferring the write when it would land mid-update. Failure looks like a delegate held by a short-lived object so callbacks never arrive, or a retain cycle between coordinator and parent.
- Teardown happens in dismantleUIView(_:coordinator:) or dismantleUIViewController (observers, timers, KVO and display links removed), and the Xcode memory graph is checked after repeated present and dismiss. Failure looks like instance counts that grow with each presentation.
- Sizing is explicit: sizeThatFits(_:uiView:context:) on iOS 16 and later, or intrinsicContentSize and hugging priorities; UIHostingController embedded in UIKit sets sizingOptions to .intrinsicContentSize. Failure looks like a zero-height or clipped wrapped view.
- Color scheme, Dynamic Type, layout direction and locale propagate across the boundary in both directions, and the UIKit view's accessibility labels, traits and focus order match the surrounding SwiftUI. Failure looks like a wrapped view that ignores dark mode or is invisible to VoiceOver.
- macOS equivalents (NSViewRepresentable, NSViewControllerRepresentable, NSHostingController and NSHostingView) follow the same rules and are built and tested on the Mac target. Failure looks like a wrapper that is compiled out or behaves differently on macOS without anyone noticing.

## Apple guidance

- Layout and sizing rules: https://developer.apple.com/design/human-interface-guidelines/layout
- Accessibility across frameworks: https://developer.apple.com/design/human-interface-guidelines/accessibility

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **UIKit interoperability** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `ios-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
