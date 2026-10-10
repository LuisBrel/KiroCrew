# Native verification on the selected Mac

## Preconditions

Owner authorizes execution of reviewed repository/build code. Confirm macOS/Xcode compatibility, SDK and installation status against A02/A03; inspect Swift packages, macros, plugins and build scripts. Select `KIT_ROOT` and `REPO_ROOT` explicitly. Use Python 3.11+ and the reviewed local PyYAML pin. No command below enrolls an account, accepts a license or uploads an app.

The CI reference selects Xcode 26.3 on `macos-15` and XcodeGen 2.46.0. These are deliberate documented candidates, **not a combination tested here**, and hosted images can change. Local Xcode may be a newer compatible stable version. Record actual versions; do not silently change the system-wide selected Xcode. Set `DEVELOPER_DIR` per process where necessary.

## Discover and generate the supplied starter

```sh
python3 scripts/mac_validate.py doctor
# Preview above; run only after code review:
python3 scripts/mac_validate.py doctor --execute --trust-code
python3 scripts/mac_validate.py generate --execute --trust-code
```

Generation requires the already installed pinned XcodeGen. The helper never installs it. It generates only this kit's starter; it must not replace an existing application's project specification. Run `xcrun simctl list devices available --json` after authorization and choose an exact available UDID, or name plus runtime. Never guess an iPhone model, create/erase a simulator, accept an Xcode license or enable signing to suppress a failure.

## Build and test

```sh
python3 scripts/mac_validate.py build --configuration Release --execute --trust-code
python3 scripts/mac_validate.py test --simulator-id ACTUAL-AVAILABLE-UDID --execute --trust-code
```

The UDID is intentionally not prefilled. `mac_validate.py --help` documents repository/project overrides. Tests must exercise **FieldBriefTests and FieldBriefUITests**. The current intended native suite contains 37 core cases, four adapter cases and six UI cases. A successful command without a readable, nonempty passing result is blocked. Skipped or failed cases are not accepted by the provided native summary adapter.

Native logs/results live under target `.local/evidence/`; DerivedData is isolated. Preserve failed results. Inspect actual Xcode `xcresulttool` help when schema validation fails; do not fabricate result JSON or relax a gate merely to pass. The native summary parser is deliberately not certified against Xcode until the first Mac run.

## Existing app / attached kit

Use the selected app's project and scheme, not the kit demonstration. For portable tests the package must be named explicitly:

```sh
python3 .apple-kit/scripts/run_checks.py core --repo . --package Packages/MyCore --execute --trust-code
python3 .apple-kit/scripts/run_checks.py simulator-test --repo . --project MyApp.xcodeproj --scheme MyApp --simulator-id ACTUAL-AVAILABLE-UDID --execute --trust-code
```

These example app paths must be replaced by discovered paths. Generic app schemes require their own assertions that every required test bundle ran; the kit's named-bundle assertion is specifically for `FieldBrief`.

## CI and independent controls

`.github/workflows/native-ios.yml` is manual-only, contents-read and commit-pinned. Dispatching it explicitly authorizes its scoped dependency download and synthetic diagnostic upload. It verifies the XcodeGen archive SHA before execution, selects Xcode, builds Release without validation-skip flags, runs Debug native tests and retains result artifacts briefly. Never run fork code on a privileged/self-hosted runner with owner secrets. Do not use production data in screenshots or artifacts.

Passing this CI does not prove code signing, StoreKit sandbox, physical camera/files/privacy prompts, minimum supported OS, accessibility, backups, real-device memory use or App Review readiness. Add minimum/latest supported OS and iPad/phone device coverage before release. Native validation remains unrun in the delivered archive.

Sources: [T01 ProjectSpec](https://github.com/yonaskolb/XcodeGen/blob/2.46.0/Docs/ProjectSpec.md), [T11 release](https://github.com/yonaskolb/XcodeGen/releases/tag/2.46.0), [E12 runner image](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md), [A03 Xcode requirements](https://developer.apple.com/xcode/system-requirements). See [update protocol](../../research/UPDATE_PROTOCOL.md).

## Design reference and actual visual checks
After a Debug build, set the launch argument `--design-gallery` to inspect synthetic components. The argument is compiled out of the Release entry path. Four previews cover light, dark, largest text and RTL geometry; native system settings and product screen journeys still need separate testing. The two added gallery tests retain a screenshot and run `performAccessibilityAudit()`; do not silence findings merely to pass. See [premium frontend workflow](../../workflows/16_PREMIUM_FRONTEND.md).
