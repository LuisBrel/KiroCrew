# Atlas — Golden Reference Apple Product

Atlas is a collaborative projects-and-tasks application used to demonstrate the repository's architecture, accessibility, offline, security, testing, and release contracts. The default local profile uses deterministic sample data and the reference backend; it does not need cloud credentials.

## Targets

The XcodeGen definition describes iPhone/iPad, macOS, Apple Watch, widgets, App Intents, and an optional visionOS profile. Reusable domain and UI behavior lives in `AppleProductCore` and `AppleProductUI`. Target-specific folders contain only lifecycle and platform-adaptation code.

## Generate and open

```bash
cd apps/golden-reference-product
xcodegen generate --spec project.yml
open Atlas.xcodeproj
```

XcodeGen 2.46.0 and Xcode 26.6 are the verified reference tools. The project deliberately supports local mock data and `http://127.0.0.1:8080` for development. Production transport must use TLS and an organization-approved host.

## Architecture rules

- UI models are `@MainActor`; repositories and queues are actors or `Sendable` values.
- Domain, transport, and persistence models are distinct.
- Network operations are cancellation-aware and never run synchronously on the main actor.
- Tokens are stored through `TokenStore`; the Apple target resolves it to Keychain.
- Mutations use idempotency keys and queue locally during recoverable outages.
- Every interactive control has a stable accessibility identifier and an accessible name.
- Sign in with Apple, APNs, universal links, StoreKit, signing, and submission are adapter boundaries with setup checklists. No real credential is included.

See `Documentation/Architecture.md`, `Documentation/ReleaseGuide.md`, and `Tests/Atlas.xctestplan`.
