---
name: swift-package-design
description: "Use when creating or changing a Swift package: Package.swift products and targets, resources, platform minimums, access levels, test support targets, plugins, or dependency pins in Package.resolved."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Swift Package design

## Purpose

Define products, targets, resources, platform constraints, visibility, test support, and dependency pins for reproducible reusable modules.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Define products, targets, resources, platform constraints, visibility, test support, and dependency pins for reproducible reusable modules.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Check `Package.swift` declares `swift-tools-version`, explicit `platforms` minimums, and only the products clients need; helper targets stay out of `products`.
- Pin dependencies with version ranges such as `from:` or `.upToNextMinor(from:)` and commit `Package.resolved` for apps; a branch or revision dependency in a released package is a finding.
- Declare resources with `.process` or `.copy` and load them through `Bundle.module`; code that reads package resources from `Bundle.main` breaks in other hosts.
- Run `swift package diagnose-api-breaking-changes <baseline>` before tagging a release and treat any unplanned break as a blocker.
- Put fakes and fixtures in a separate test-support target so client tests can depend on it while production targets do not.
- Build and test on every declared platform (`xcodebuild -scheme <name> -destination ...` for each Apple OS, `swift test` on the host) to catch platform-conditional code that does not compile.
- Review plugins for the permissions they request, and avoid `unsafeFlags`, which prevent the package from being used as a dependency.

## Apple guidance

- [Xcode Swift packages overview](https://developer.apple.com/documentation/xcode/swift-packages)
- [PackageDescription manifest API](https://developer.apple.com/documentation/packagedescription)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Swift Package design** is checked.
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
Responsible persona: `project-generator-maintainer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
