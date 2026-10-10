---
name: signing-ci
description: Configure reviewed build/signing/CI paths with least privilege, pinned tools and private credentials; never upload without authority.
---

# Signing Ci

## When to use
Automate reproducible validation while keeping publication under human control. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then docs/engineering/01_SETUP.md; docs/engineering/07_TESTING_AND_CI.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Record generated project/tool versions and build settings; choose an actually available runner/Xcode.
2. Keep signing identities only in the macOS Keychain on the owner's Mac (no CI signing secrets) and isolate untrusted pull-request code.
3. Run core, config, adapter and (after the owner's explicit yes) device checks appropriate to each environment; preserve test artifacts.
4. Require reviewed gates and explicit owner authorization before any archive upload/submission workflow.

## Deliverables
Auditable build scripts, minimal CI permissions, test artifacts and release authorization boundary. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Do not auto-publish on push, commit certificates, print private keys or claim an unsigned compile validates provisioning. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A02,A03,A25,T01. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Keep validation and distribution jobs separate. Do not expose signing credentials to untrusted pull requests or arbitrary self-hosted jobs. Pin dependencies/actions after review, inspect effective entitlements, and record Xcode/SDK plus exact artifact hash. Prefer per-command developer-directory selection over silent machine-wide changes. Build independently of optional MCP tooling. Expiring certificates or agreements are owner blockers, not reasons to bypass signing.

## Workflow
Use `workflows/09_RELEASE_CANDIDATE.md` from KIT_ROOT.

## v2.1 operational corrections

Use the manual native workflow only after owner approval of dependency downloads and synthetic diagnostic upload. Select Xcode explicitly; runner defaults are not our baseline. Keep a Release simulator build independent of MCP macro/plugin validation bypasses. Unsigned simulator success is not signing, TestFlight or App Review evidence.

See [repair ledger](../../FIXES.md), [native runbook](../../docs/engineering/NATIVE_VALIDATION.md) and [migration workflow](../../workflows/15_KIT_UPGRADE.md).

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G017 | Production signing and entitlements match | apple_requirement |
| G019 | No debug endpoints or secret credentials in archive | apple_requirement |
| G085 | Pinned dependencies, tools and licenses reviewed | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [A02 — Upcoming submission requirements](https://developer.apple.com/news/upcoming-requirements/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [A10 — Third-party SDK requirements](https://developer.apple.com/support/third-party-SDK-requirements/)
- [A25 — Register an App ID](https://developer.apple.com/help/account/identifiers/register-an-app-id/)
- [E09 — GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)
- [T01 — XcodeGen ProjectSpec](https://github.com/yonaskolb/XcodeGen/blob/2.46.0/Docs/ProjectSpec.md)
- [E10 — GitHub actions/checkout v7.0.1 immutable tag](https://api.github.com/repos/actions/checkout/git/ref/tags/v7.0.1)
- [T11 — XcodeGen 2.46.0 release and distribution checksum](https://api.github.com/repos/yonaskolb/XcodeGen/releases/tags/2.46.0)
- [E12 — GitHub macOS 15 runner image and installed Xcode versions](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)
- [E13 — actions/upload-artifact v4.6.2 immutable tag reference](https://api.github.com/repos/actions/upload-artifact/git/ref/tags/v4.6.2)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
