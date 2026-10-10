# Architecture
## Shipping design proposed
```
SwiftUI screens / view models (@MainActor)
        | value snapshots + commands
FieldBriefCore (Foundation, portable, Sendable)
        | protocols
SwiftDataJobRepository   MediaStore actor   PDFExporter   PurchaseStore
    local DB             local files       native PDF    StoreKit 2
        \_____________ BackupService _______________/
                         |
                User-controlled Files/share
```
The portable starter implements domain validation, ordering, non-paid data access rules, page packing, lexical archive-path validation and an in-memory repository. It does not implement a production database, media pipeline, archive extractor or legal evidence system. Native source files provide a demonstration and a StoreKit adapter to integrate/test on Mac.

## Module boundaries
Core owns values/invariants only; no SwiftUI, UIKit, SwiftData or StoreKit imports. Repository adapters own persistence and migrations. View models receive services through dependency injection; never instantiate a network client in a View. Native UI stays on the main actor; decode/compress/IO operate on bounded workers or dedicated actors, returning Sendable value types. Do not pass a live SwiftData model context between actors.

## Persistence choice
Use SwiftData with a deliberately local-only configuration for V1 and UUID references into managed asset storage in Application Support. Put large binary assets outside the database, thumbnails in a recreatable cache. Persist schema version history from release one. The illustrative in-memory repository is a test/demo tool, never a silent fallback when disk storage fails. Sources A30, A31 explain supported migrations.

## Data ownership and sharing
The app does not create a remote copy by itself. OS-level backup, user-chosen iCloud Files destinations, Mail or support attachments may still move data off device. Do not claim “nothing ever leaves your device” without explaining these choices. Generated PDFs are user-directed disclosures, so preview sensitive client/address/photo content before sharing.

## Extensibility without speculative infrastructure
A later sync service consumes commands/events at the repository boundary, not direct UI mutations. Add a separate capability and ADR before enabling it. V1 needs no server, service-role key, push notification service, remote config or authentication. Optional architecture is in `optional-backend/`; it is not automatically included in the app project.

## Build/deployment distinction
The minimum deployment target is a product choice. The minimum upload SDK and accepted Xcode version are Apple release requirements (A02, A03). Building against iOS 26 does not force every customer to install iOS 26. Availability-check any API introduced after our deployment target.
