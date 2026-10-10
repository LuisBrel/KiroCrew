# Premium frontend: design → render → inspect → repair

## Entry conditions
Identify KIT_ROOT, selected REPO_ROOT, trust boundary, exact task and implementation status. Read `design-system`, `swiftui-frontend`, `accessibility-localization` and `visual-quality`; add `liquid-glass` when navigation/materials change. Check current official source links. Review the task's actual states and unresolved data dependencies before designing a beautiful success screen.

## Bounded loop
1. **Specify.** Select screens/states from `design/screen-contracts.json`. State the primary action, user context, failure behavior, supported sizes and input modes. Set acceptance and scope; do not introduce new features to fill a design.
2. **Structure.** Use native navigation first. Sketch hierarchy in text, select semantic tokens, and identify any custom component that truly needs to exist. Read `docs/design/DESIGN_BRIEF.md` and `LIQUID_GLASS.md`.
3. **Implement.** Make the smallest complete interaction. Keep data/state ownership separate from presentation. Use generated tokens, accessible native controls, runtime API guards, localized text and cancellation/error handling.
4. **Verify code.** Run kit/static checks, native build and the relevant tests. Record the actual selected project, scheme, SDK, simulator and results. Passing Linux tests is not a SwiftUI compile. On a host without macOS and Xcode, record the native build, render and inspection steps NOT RUN and hand them back as Mac steps.
5. **Render and inspect.** Run the real candidate through the chosen screen/state matrix. Capture synthetic content, test settings, keyboard and VoiceOver, then review layout and interactions. A Debug gallery is useful but does not prove the product journey.
6. **Repair.** Rank observed defects by severity. Fix one coherent group, rerun relevant checks and replace stale captures. At most three bounded repair cycles per task unless the owner approves a new task; stop repeating identical failures.
7. **Independent review.** Validate the review manifest, inspect the artifacts, and record unresolved issues. An agent cannot self-certify an unrendered screen. Use `scripts/visual_review.py`; its pass certifies manifest coverage/integrity, not aesthetic truth.
8. **Handoff.** Report changes, actual test passes, unrun native work, open issues, source IDs and next smallest task. Product implementation statuses and release gates do not automatically advance after a gallery review.

## Tool selection
Use Xcode previews for quick geometry experiments; use simulator/device for behavior and actual environment settings. XcodeBuildMCP may build/run/capture after approved setup. Discover its installed tools rather than copying assumed tool names. The direct `xcodebuild` fallback remains required. No tool installation, remote image upload, public screenshot publication or account changes without appropriate authorization.

## Release boundary
Before release, cover every implemented product screen and all declared states, with no unfinished required target screens or unfixed major/critical issues. Verify App Store screenshots against the shipping build. A `ready_for_review` engineering checkpoint is not owner release authorization.
