# Testing and CI
## Layered evidence
Portable Swift tests cover domain invariants and deterministic pure functions; this kit runs them under Linux Swift 6.2.1. They cannot validate SwiftUI, SwiftData, UIKit, StoreKit, Apple signing or device permissions. Native prototype files must first compile under the selected released Xcode toolchain.

On Mac, add adapter unit tests, SwiftData migration fixtures, PDF golden tests, UI tests and StoreKit tests. On devices, test camera, photo/Files providers, background termination, storage pressure, accessibility, sharing, restore and offline operation. Record exact build/OS/device, not simply “tested on iPhone.”

## Required negative cases
Critical save fails; disk fills during media copy; user cancels import/purchase/share; unsupported archive version; corrupt hash; duplicate/unsafe archive path; missing photo; exceptionally long text; orientation/RTL; refund/revocation; offline launch; permission permanently denied; migration interrupted; rollback to last valid report.

## CI design
`scripts/verify_pack.py` validates text/config integrity; `swift test` tests the portable package. The supplied manual GitHub workflow runs Python tool tests and structural checks only; it does not provision Swift or Xcode. Portable Swift core tests are run separately. A separate Mac build script checks that Xcode is present, generates the project and performs an unsigned simulator compile. A compile is not a UI/device test.

Do not auto-publish from a push or from pull requests. Production signing secrets are not supplied. A release workflow must be configured by the owner, pinned/audited for dependencies, isolated from untrusted pull requests and manually approved. CI failure must block merging a release candidate, not be suppressed with `continue-on-error`.

## Release evidence
Each required row in `compliance/release-gates.json` needs a status, owner and build-specific evidence path. Passed requires an actual result; not-applicable requires a reason and review. `release_preflight.py` is fail-closed. It deliberately fails on this kit because the product is not release-ready. The separate kit-integrity check should pass.

## Maintenance
Test supported old OS versions before raising deployment minimums; release notes explain migrations and lost compatibility. Review support incidents for data loss first, not only crash count. Keep regression fixtures for every substantive field failure with customer data redacted or replaced synthetically.
