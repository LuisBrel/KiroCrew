# Apple Engineering Agent Instructions

## Scope

Applies to platform guidance and generated Apple targets. Deeper platform `AGENTS.md` files take precedence within their directories.

## Boundaries

Use shared domain and data contracts from `packages/AppleProductCore`; UI components belong in `packages/AppleProductUI`. Keep transport, persistence, and domain models distinct. Never invent Xcode, simulator, signing, notarization, TestFlight, or App Store outcomes.

## Commands

Run `swift test` in independently buildable packages. Run XcodeGen and Xcode commands only on macOS with the documented pinned toolchain. Record unavailable Apple-only checks as `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.

## Tests and handoff

Include commands, exact results, unavailable checks and reasons, changed files, acceptance criteria, risks, and an independent reviewer. Avoid edits outside owned platform paths.
