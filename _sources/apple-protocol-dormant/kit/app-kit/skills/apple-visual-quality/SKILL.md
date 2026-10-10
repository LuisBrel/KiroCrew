---
name: visual-quality
description: Require candidate-bound native render evidence, accessibility and responsive-state review before approving premium frontend work.
---

# Visual Quality

## Use and inputs
Use for every screen/material/interaction change, before marketing captures, and during release. Read [visual review runbook](../../docs/design/VISUAL_REVIEW.md), [matrix](../../design/review-matrix.json) and actual implementation status. Identify changed screens/states and the exact candidate.

## Procedure
1. Confirm a real native build and scene; no generated image may substitute for a capture. Use synthetic data to avoid leaking client photos or notes.
2. Inspect at natural device scale and enlarged for wrapping, spacing, clipping, overlays and content order. Exercise real interactions, keyboard, VoiceOver and environment settings.
3. Write a review record with exact repo/commit/build/fingerprint, screen, state, runtime, settings origin, artifacts/hashes and specific observations.
4. Log issues, severity and repair evidence. Critical/major open issues block acceptance. A screenshot comparison may detect change, never automatically call a change correct.
5. Run `visual_review.py` for manifest validation. An independent reviewer still needs to inspect the content and test evidence. Preserve incomplete statuses.
6. For token, component or screen-state changes also run `scripts/frontend_contract.py` and the design test
   suite `scripts/test_design.py` from KIT_ROOT; record either as NOT RUN with the reason when this host cannot run it.
7. Detail cards under `agent-system/skills/` for the review itself: dynamic-type, reduced-motion, increased-contrast, rtl-review, long-string-review, switch-control-keyboard-access, empty-loading-error-states, apple-hig-review, sf-symbols, screenshot-image-diff-review, snapshot-testing.

## Outputs and failure cases
Deliver captures, interaction evidence, rubric results, defects, rerun results and unrun work. A gallery or preview can inform design, but only system-setting runtime evidence counts in the acceptance matrix. Refuse fake screenshot assets, stale captures, reused artifacts for different states, unexplained audit exclusions and claims that Linux compilation proves SwiftUI.

## Practical boundary
The validator does not authenticate reviewers, decode every image, inspect screenshot semantics, run the simulator or verify the expected commit itself. Release preflight separately binds actual HEAD. Treat its pass as evidence organization—not visual certification.

## Verification
Run available native checks; record any Xcode, simulator, Instruments or device step this host cannot run as NOT RUN with the reason, and hand it back as a Mac step.

## Workflow
Use `workflows/16_PREMIUM_FRONTEND.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G060 | Native adapters and UI compile on supported Xcode | project_policy |
| G061 | Real-device camera/Files/share tests passed | project_policy |
| G062 | Low storage, background interruption and large job tested | project_policy |
| G063 | VoiceOver/Dynamic Type/contrast/RTL checks recorded | project_policy |
| G064 | Accessibility label claims reflect tests | apple_conditional |
| G065 | TestFlight field pilot completed; sandbox not sales | project_policy |
| G066 | Final screenshots represent actual device build | apple_requirement |
| G087 | Engineering-loop evidence is current and independent review completed | project_policy |

### Source links to recheck

- [A34 — Human Interface Guidelines: accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility)
- [D09 — Optimize SwiftUI performance with Instruments — WWDC25](https://developer.apple.com/videos/play/wwdc2025/306/)
- [D10 — Elevate the design of your iPad app — WWDC25](https://developer.apple.com/videos/play/wwdc2025/208/)
- [D13 — Create UI prototypes using agents in Xcode — WWDC26](https://developer.apple.com/videos/play/wwdc2026/227/)
- [D15 — Perform accessibility audits for your app — WWDC23](https://developer.apple.com/videos/play/wwdc2023/10035/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
