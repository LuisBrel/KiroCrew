# Golden Product Agent Guide

Scope: `apps/golden-reference-product/**`. Read root policy and `packages/AppleProductCore/AGENTS.md` / `packages/AppleProductUI/AGENTS.md` before editing shared packages.

Use XcodeGen 2.46.0 to produce the project; do not commit user-specific signing. Preserve domain/transport/persistence boundaries and explicit main-actor state. Run `swift test` in both shared packages, schema checks, and Xcode tests when available. Do not alter entitlements, tracking behavior, StoreKit identifiers, universal links, APNs, signing, or submission without scoped approval. Handoffs must list target, scheme, simulator/device, command, exact result, and all tests not run.
