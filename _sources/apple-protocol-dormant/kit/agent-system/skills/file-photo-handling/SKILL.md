---
name: file-photo-handling
description: "Use when importing, exporting or editing user files and photos, such as PhotosPicker, PHPickerViewController, .fileImporter, .fileExporter, security-scoped URLs, large media, temp files or EXIF metadata."
---

> Detailed compatibility reference. Start with `media-capture`; this retained card is not separately auto-discovered.

# File and photo handling

## Purpose

Use security-scoped or picker-provided access, stream bounded data, validate type and size, cancel work, remove temporary files, and protect metadata.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Use security-scoped or picker-provided access, stream bounded data, validate type and size, cancel work, remove temporary files, and protect metadata.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Photo selection uses PhotosPicker or PHPickerViewController, which run out of process and need no library permission; PHPhotoLibrary authorization and its Info.plist usage string are added only when library-wide access is truly required, and the .limited status is handled. Failure looks like a full-access prompt for picking one image.
- Picked items load asynchronously with loadTransferable(type:) or NSItemProvider, with progress, cancellation and per-item failure handling, and large video uses a Transferable file representation instead of Data in memory. Failure looks like a memory spike or crash on a multi-gigabyte video.
- URLs from .fileImporter or UIDocumentPickerViewController are used between startAccessingSecurityScopedResource() and a deferred stopAccessingSecurityScopedResource(), bookmark data is stored only when later access is needed, and NSFileCoordinator is used for iCloud or shared files. Failure looks like a permission error on the next launch or a leaked access grant.
- Type and size are checked with UTType conformance and file attributes before decoding, never by extension alone, and images are downsampled with CGImageSourceCreateThumbnailAtIndex rather than decoded at full size. Failure looks like a renamed file crashing the decoder or a huge image exhausting memory.
- Export uses .fileExporter, ShareLink or UIActivityViewController with the correct UTType and file name, writing to a temporary location first and moving atomically into place. Failure looks like a half-written file left behind after a cancel.
- Temporary copies under FileManager.default.temporaryDirectory are removed after use and on cancel, caches go in the Caches directory, and an appropriate data protection class is set. Failure looks like storage growing with every import.
- GPS location and other sensitive EXIF or device metadata is stripped, or left under user control, before sharing or upload. Failure looks like an uploaded photo revealing the user's home location.
- Tests cover cancel, unsupported type, oversized file, denied or limited permission and an offline iCloud file, on iOS and on a sandboxed macOS target with the user-selected file entitlement. Failure looks like the Mac build denied access because the entitlement is missing.

## Apple guidance

- File management guidance: https://developer.apple.com/design/human-interface-guidelines/file-management
- Editing photos in place: https://developer.apple.com/design/human-interface-guidelines/photo-editing
- Privacy and permission requests: https://developer.apple.com/design/human-interface-guidelines/privacy

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **File and photo handling** is checked.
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
Responsible persona: `ios-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
