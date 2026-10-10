# AppleProductCore Agent Guidance

Scope: shared domain, networking, authentication, persistence abstractions, offline queue, conflicts, analytics, flags, uploads, and test support.

- Domain models must remain independent of transport and persistence models.
- Protocol boundaries must be Sendable; UI state belongs in app targets on the main actor.
- Cancellation, idempotency, token handling, and offline replay require tests.
- Run `swift test` in this package. Xcode-only adapters must be conditionally compiled.
- Do not introduce a global mutable singleton or log credentials.
