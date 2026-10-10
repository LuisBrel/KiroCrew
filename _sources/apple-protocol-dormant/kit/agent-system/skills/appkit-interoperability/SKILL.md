---
name: appkit-interoperability
description: "Use when wrapping NSView or NSViewController in SwiftUI, hosting SwiftUI in AppKit, or debugging responder chain, focus, sizing, or lifecycle sync across the bridge."
---

> Detailed compatibility reference. Start with `macos-distribution`; this retained card is not separately auto-discovered.

# AppKit interoperability

## Purpose

Bridge AppKit views or controllers with explicit ownership, responder-chain behavior, focus, sizing, and lifecycle synchronization.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Bridge AppKit views or controllers with explicit ownership, responder-chain behavior, focus, sizing, and lifecycle synchronization.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Wrap AppKit with NSViewRepresentable or NSViewControllerRepresentable; create the view once in makeNSView, apply state only in updateNSView, and verify updateNSView is idempotent when called repeatedly.
- Send AppKit events back through a Coordinator delegate or target-action, never by mutating SwiftUI state inside updateNSView; a "Modifying state during view update" runtime warning is a failure.
- Host SwiftUI in AppKit with NSHostingView or NSHostingController and check sizingOptions and intrinsicContentSize so the window resizes correctly; clipped or zero-size content is a failure.
- Verify first responder and keyboard focus: Tab and Shift-Tab move into and out of the bridged view, makeFirstResponder succeeds, and menu commands reach the right target.
- Release observers, timers and KVO in dismantleNSView or deinit; run the Memory Graph Debugger or the Leaks instrument after opening and closing the window several times.
- Check VoiceOver labels and roles on the bridged NSView, Dark Mode through effectiveAppearance, and behavior when the window moves between displays with different scale factors.

## Apple guidance

- [AppKit framework reference](https://developer.apple.com/documentation/appkit)
- [NSViewRepresentable protocol reference](https://developer.apple.com/documentation/swiftui/nsviewrepresentable)
- [NSHostingView class reference](https://developer.apple.com/documentation/swiftui/nshostingview)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **AppKit interoperability** is checked.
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
Responsible persona: `macos-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
