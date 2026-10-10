# localization Engineering Agent Guide

## Scope

String catalogs, grammatical context, RTL mirroring, long strings, locale-aware formats, and pseudolocalization.

## Required workflow

1. Read the product acceptance criteria, platform availability policy, and architecture decision affecting the change.
2. Inspect existing module ownership before editing. Keep shared behavior in packages and platform behavior in this folder.
3. Use structured concurrency, explicit actor isolation, cancellation, typed errors, and dependency injection at external boundaries.
4. Add unit or UI tests plus accessibility identifiers and localized user-facing strings.
5. Record the exact Xcode/Swift toolchain, destination, command, and result. Mark unavailable validation as not run.

## Forbidden edits

Do not add production secrets, user-specific signing, nonapproved dependencies, synchronous main-thread I/O, unchecked force unwraps in production paths, or global mutable state. Do not weaken deployment, privacy, accessibility, or warning policies without an approved ADR.

## Handoff

List acceptance criteria, changed files, availability guards, platform adaptations, tests executed, tests not executed and why, privacy/accessibility impact, remaining risks, and an independent reviewer.
