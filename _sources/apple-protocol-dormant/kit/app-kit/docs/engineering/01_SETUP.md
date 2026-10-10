# Configuration and Mac setup
Sources: A02, A03, A04, A25, T01. Commands below are owner-run instructions, not proof they ran here.

## Inspect before changing
```sh
sw_vers
uname -m
xcodebuild -version
xcode-select -p
xcrun --sdk iphoneos --show-sdk-version
swift --version
```
Confirm macOS compatibility using A03. As checked, the table lists released Xcode 26.6 as well as Xcode 27 betas; do not select a beta solely because it sorts first. Apple's April 28, 2026 upload minimum for iOS/iPadOS uses the 26 SDK or later (A02). Re-check at setup and submission.

Install an appropriate production Xcode from Apple, launch it, install the required simulator runtime and accept licenses as the owner. Choosing a different active developer directory is a machine-wide change; ask first. A free Personal Team can support limited development testing; normal App Store distribution needs the appropriate program membership. Verify A04 for enrollment.

## Project creation
The kit includes `starter/project.yml`, a declarative XcodeGen input, not a pre-generated or compiled `.xcodeproj`. Obtain XcodeGen via its official project/distribution and record its version. Do not install packages blindly inside an agent task.
```sh
xcodegen --version
cd starter
xcodegen generate --spec project.yml
open FieldBrief.xcodeproj
```
Select your team in Xcode. Replace `example.fieldbrief.prototype` and the product identifier with identifiers belonging to your seller account; do not use someone else's company domain. The app's local Swift package is `FieldBriefCore`.

## Signing and configuration
Keep local `config/Local.xcconfig` ignored by Git; it may hold non-secret team IDs, never private keys. Xcode manages development provisioning during testing. Enable capabilities only when the implementation actually needs them and their signed entitlements match the provisioning profile. V1 has no iCloud, push, location, tracking or Sign in with Apple entitlement.

`PrivacyInfo.example.xcprivacy` and the Info.plist example are audit inputs, not certified declarations. Final privacy/encryption answers must match the archived build. The app icon and screenshots are intentionally not supplied. Finish those before submission.

## Build/test
Use the exact simulator identifiers available from `xcrun simctl list devices available`; do not assume a device model/runtime exists. `scripts/mac_build.sh` uses a generic simulator destination for a compile check only. Run real UI tests separately with a selected destination. Record Xcode, SDK, OS, device and command in the handoff.

## Mac app later
Do not label an iOS app running on Apple silicon as a purpose-built native Mac app. Decide native Mac UI vs allowed iPhone/iPad app availability; test all offered platforms and set App Store availability accordingly. See `docs/apple/MAC_DISTRIBUTION.md`.
