# Starter source status
`FieldBriefCore` is a portable tested module. `AppleApp` is an **uncompiled SwiftUI demonstration and unintegrated StoreKit adapter**. It is intentionally labeled Prototype and does not persist jobs, import photos, create PDFs, back up data or complete purchases from its UI. This is the agent's starting point, not a finished app.

Generate the Xcode project with `xcodegen generate --spec project.yml` in this directory. Requirements and owner configuration are in `docs/engineering/01_SETUP.md`. Build on Mac, fix any Apple API/concurrency diagnostics, then follow the backlog. No screenshots or privacy manifest should be treated as final App Store material.

The native adapter must be independently reviewed and tested under the actual deployment target/toolchain. Source references are A15–A17 for StoreKit and T01 for XcodeGen. Do not remove warnings until real persistence and the relevant functions exist.

## v2.1 native regression repair

`project.yml` again contains app unit/UI bundles and a shared test action. `Tests/FieldBriefTests` has four adapter tests; `Tests/FieldBriefUITests` has six UI cases (four product cases plus two new gallery/accessibility cases). The portable core test directory is included in the native unit target. `scripts/native_contract.py` (from KIT_ROOT) checks that these are neither removed nor skipped/selected away. These native cases have NOT run in this environment.

Follow [native validation](../docs/engineering/NATIVE_VALIDATION.md). The UI store intentionally remains in memory. The cancellation-state correction does not implement persistence, backup or the PDF workflow. Do not remove the visible prototype warning until real durability has been implemented and verified.

## Premium frontend reference (v2.2)
`AppleApp/DesignSystem` contains generated tokens and semantic components. `AppleApp/Debug/DesignGallery.swift` is included only in Debug, with `--design-gallery` as its launch argument and four preview variants. Neither its source nor its new screenshot/audit tests constitute a native render result. Follow the frontend workflow from KIT_ROOT, then implement the durable product states.
