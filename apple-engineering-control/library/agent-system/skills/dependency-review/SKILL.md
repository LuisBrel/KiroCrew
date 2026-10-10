---
name: dependency-review
description: "Use when adding, upgrading, or auditing a Swift package, CocoaPod, or vendored SDK: license, pinning, Package.resolved changes, transitive graph, CVEs, privacy manifests, and binary size."
---

> Detailed compatibility reference. Start with `dependency-supply-chain`; this retained card is not separately auto-discovered.

# Dependency review

## Purpose

Assess necessity, maintenance, license, provenance, pinning, transitive graph, vulnerabilities, privacy, size, platform compatibility, and removal strategy.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Assess necessity, maintenance, license, provenance, pinning, transitive graph, vulnerabilities, privacy, size, platform compatibility, and removal strategy.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Justify the dependency against writing the code or using a system framework, and record the removal path (the wrapper its call sites go through).
- Pin exact versions or a narrow range, commit `Package.resolved`, and review its diff for unexpected transitive additions or a changed revision under the same version tag.
- Check the license of the package and every transitive dependency; MIT/Apache/BSD pass, GPL/AGPL or no license escalate.
- Look up advisories (GitHub Security Advisories, OSV) for the resolved versions and check maintenance: last release, open security issues, number of maintainers.
- A `.binaryTarget` needs a checksum in Package.swift; SDKs on Apple's commonly used list must ship a signature and their own `PrivacyInfo.xcprivacy`.
- Measure size impact with the App Thinning Size Report and confirm the minimum deployment target and platforms match ours.
- CI resolves reproducibly with `xcodebuild -disableAutomaticPackageResolution` or SwiftPM `--force-resolved-versions`.

## Apple guidance

- [Xcode Swift packages guide](https://developer.apple.com/documentation/xcode/swift-packages)
- [Privacy manifest files reference](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Dependency review** is checked.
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
Responsible persona: `security-privacy-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
