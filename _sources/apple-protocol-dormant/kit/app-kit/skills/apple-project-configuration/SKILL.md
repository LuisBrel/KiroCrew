---
name: project-configuration
description: Set up or change Xcode targets, bundle IDs, SDK/deployment settings, entitlements and project generation; never invent owner identifiers.
---

# Project Configuration

## When to use
Configure Xcode, identities, settings and least-privilege capabilities. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/01_SETUP.md; config/; starter/project.yml. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Inspect macOS, Xcode, SDK and Swift; record actual versions and confirm current Apple upload requirement.
2. Review XcodeGen spec; generate a local project. Replace identifiers only with owner-provided values.
3. Keep signing identities and App Store Connect keys only in the macOS Keychain (never CI secrets, env files, files or logs); separate development from release settings without committing keys.
4. Compile a simulator target; launch on a real device only after the owner's explicit yes for the device and build. Report unsupported tooling rather than inventing success.

## Deliverables
Reproducible project generation, configuration decision record and exact compile/device evidence. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Fail on wrong team/bundle IDs, unsupported SDK, unnecessary entitlements, placeholder URLs or missing privacy/encryption audit. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A02,A03,A25,T01. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Inspect available Xcode, SDK, runtimes and schemes before setting defaults. A generic simulator compile does not verify deployment-target behavior on an older runtime. Do not set real team or product IDs from examples. Generate the project from the maintained spec; never edit both generated files and spec without a source-of-truth decision. Run configuration audits before and after capability changes. Keep code-signing secrets only in the macOS Keychain.

## Workflow
Use `workflows/02_MAC_CONFIGURATION.md` from KIT_ROOT.

## v2.1 operational corrections

Preserve the native unit/UI targets AND scheme test action. Run `scripts/native_contract.py` after spec edits, then generate with reviewed XcodeGen 2.46.0 and actually build on Mac. Use the native runbook; do not recreate the v2 app-only test regression.

See [repair ledger](../../FIXES.md), [native runbook](../../docs/engineering/NATIVE_VALIDATION.md) and [migration workflow](../../workflows/15_KIT_UPGRADE.md).

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G014 | Released toolchain and upload SDK meet current minimum | apple_requirement |
| G015 | Deployment target and API availability tested | apple_requirement |
| G016 | Version/build/commit uniquely recorded | apple_requirement |
| G018 | No unnecessary capabilities/background modes | apple_requirement |
| G021 | Supported device families/orientations tested | apple_requirement |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A02 — Upcoming submission requirements](https://developer.apple.com/news/upcoming-requirements/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [A20 — Version information and metadata](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information/)
- [A21 — Screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/)
- [A25 — Register an App ID](https://developer.apple.com/help/account/identifiers/register-an-app-id/)
- [T01 — XcodeGen ProjectSpec](https://github.com/yonaskolb/XcodeGen/blob/2.46.0/Docs/ProjectSpec.md)
- [T11 — XcodeGen 2.46.0 release and distribution checksum](https://api.github.com/repos/yonaskolb/XcodeGen/releases/tags/2.46.0)
- [E12 — GitHub macOS 15 runner image and installed Xcode versions](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
