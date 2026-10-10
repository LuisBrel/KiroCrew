---
name: state-management
description: "Use when choosing or fixing SwiftUI or UIKit state ownership, such as @State, @Binding, @Observable, @Bindable, @Environment, view models, derived state, async effects, persistence or scene restoration."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# State management

## Purpose

Separate durable domain state, transient view state, derived presentation, effects, and restoration so updates remain deterministic and testable.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Separate durable domain state, transient view state, derived presentation, effects, and restoration so updates remain deterministic and testable.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Every value has one owner: @State for view-local transient values, an @Observable model (or ObservableObject with @StateObject on older targets) for shared state, @Binding or @Bindable to hand write access down, and @Environment for app-wide dependencies. Failure looks like the same value held in two places that drift apart.
- A model a view creates is owned with @State (for @Observable) or @StateObject and is never rebuilt in init or body; models passed in arrive as plain properties, @Bindable or @ObservedObject. Failure looks like a model silently resetting whenever the parent re-renders.
- Derived values are computed from source state rather than stored copies kept in sync with onChange. Failure looks like onChange cascades, feedback loops or the runtime warning about modifying state during a view update.
- UI-facing models are @MainActor isolated, async work runs in .task or .task(id:) so it cancels with the view, and a result is applied only if it still matches the current request. Failure looks like Swift 6 strict-concurrency data-race errors or a late response overwriting newer state.
- Persisted and restorable state (@AppStorage, @SceneStorage, SwiftData or Core Data, NSUserActivity and UIScene restoration) is kept apart from transient UI state and never holds secrets. Failure looks like tokens in UserDefaults or selection and scroll position lost when a scene reconnects.
- State transitions are testable without rendering a view: model methods or reducers are covered in XCTest or Swift Testing, including cancellation and error paths. Failure looks like logic that can only be exercised through slow UI tests.
- View bodies read only the properties they display, verified with the SwiftUI Instruments template or Self._printChanges() while debugging. Failure looks like an entire screen re-rendering on every keystroke.

## Apple guidance

- Restoring state at launch: https://developer.apple.com/design/human-interface-guidelines/launching
- Undo and redo behavior: https://developer.apple.com/design/human-interface-guidelines/undo-and-redo

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **State management** is checked.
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
Responsible persona: `principal-apple-architect`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
