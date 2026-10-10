# FieldBriefCore
Portable Swift 6 package with no external dependency. Run `swift test` in this directory.

Implemented: Codable/Sendable domain values and validation; identity-safe observation ordering; test-only actor repository with revision conflicts; pure paid-feature policy; immutable report snapshots; measured-block page packing; lexical relative-path checks.

Not implemented: production SwiftData database, media IO, archive extraction, cryptographic signing, native PDF rendering, StoreKit proof verification, account/server authorization, UI or camera. The repository is explicitly in-memory and must never be the production fallback. Constructors allow unfinished drafts; repository and snapshot boundaries call validation, and importers must also validate decoded values.

Paths are an ASCII allowlist suitable for app-generated opaque names; the helper is not sufficient for secure extraction. Page packing expects already measured/split blocks and deliberately rejects oversized blocks. The native adapter must handle text measurement, line splitting, image loading and pagination errors.

Tests and evidence cover exactly these boundaries. They do not prove approval, user demand or production app readiness.
