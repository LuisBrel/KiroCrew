# Dependency-ordered implementation backlog
Each row is a bounded task, not a promise of a completion date. Use `templates/TASK_HANDOFF.md`.

| Milestone | Tasks | Completion evidence | Stop/next gate |
|---|---|---|---|
| M0 Buyer validation | Interviews, current-tool comparison, paid-offer test plan | Redacted notes and objections, no fabricated sales | Owner chooses whether to invest |
| M1 Configuration | Toolchain, real IDs, generated project, basic screen, core test target | Clean Mac build and real device launch | Resolve signing before adding services |
| M2 Data/capture | Versioned SwiftData adapter, media actor, picker/camera, batch/reorder | Relaunch/termination, denied access, disk-full tests | No data-loss failures |
| M3 Report/backup | Native PDF layout, snapshot, preview/share, archive and restore | Golden PDFs, Unicode/long text, round-trip asset hashes | Not merely a screenshots-only demo |
| M4 Commerce/quality | StoreKit products, live entitlement handling, accessibility, localization | Sandbox purchase/revoke/restore matrix, device audit | No hidden test unlock in release |
| M5 Pilot | TestFlight, observed real jobs, support/recovery rehearsal | Repeat-use and paid-intent/real-payment distinction | Product gate before paid acquisition |
| M6 Publication | Metadata, policy, manifests, encryption, screenshots, IAP, review notes | All applicable release gates passed with evidence | Owner explicitly authorizes submission |

## First coding tasks
1. Run the portable tests; record the available Swift/Xcode toolchain. Do not claim the iOS prototype has been compiled elsewhere.
2. Generate the Xcode project, resolve any SwiftUI/Swift 6 diagnostics, launch on a test device; keep prototype banner.
3. Replace demo-only UI state with a local SwiftData store through `JobRepository`; add a versioned schema before first production release.
4. Implement a media import vertical slice with stable asset files, thumbnails and interruption recovery. Only then connect report rendering.

## Post-V1 candidates (gated by observed demand)
Nondestructive annotation, multi-language templates, fuller text formatting, macOS native editing, optional CloudKit sync, team backend, optional transcription. Every one needs an ADR, updated data-map and cost/test plan. AI is not a prerequisite for any initial milestone.
