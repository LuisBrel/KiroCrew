---
name: dependency-supply-chain
description: Review and pin build tools, package dependencies, licenses, executable plugins and CI actions.
---

# Dependency Supply Chain

## When to use
Review and pin build tools, package dependencies, licenses, executable plugins and CI actions.

## Required context
Follow KIT_ROOT/REPO_ROOT definitions in AGENTS.md. Read core steering, current status, the task and its applicable gate/source IDs. Do not read unrelated credentials or all skills at once.

## Procedure
1. Inventory every runtime SDK, development tool, transitive package, macro/plugin and CI action separately. A development MCP server is not an app SDK.
2. Before install/build, check official source, exact release, license, maintenance/security notices, binary origin and supported platform. Store selected versions and immutable hashes where available.
3. Inspect install hooks and build scripts; compiling a dependency can execute code. Do not let an untrusted PR trigger secret-bearing self-hosted Mac jobs.
4. Update a single coherent dependency set in a reviewable change. Run generated-config checks, unit/native tests, binary-size/performance checks and privacy-manifest review as applicable.
5. Preserve lockfiles, attribution requirements and rollback instructions. No unattended latest-version installer or automatic production deployment is part of this kit.

## Deliverables and stop conditions
Dependency decision/lock/inventory, license notes, changed privacy flows and test receipts. Pinning is not a guarantee of safety; maintain an update review process.

## Verification
Run the appropriate checks with exact command/revision/exit evidence. Record blocked platform work as NOT RUN. Do not authorize publication, account actions or purchases from a skill.

## Workflow
Use `workflows/13_DEPENDENCY_UPDATES.md` from KIT_ROOT.

## v2.1 operational corrections

XcodeGen is pinned to 2.46.0 with a reviewed official archive hash; the native CI selects explicit Xcode 26.3 on a documented macOS image. These are not claimed executed here. Review and update pin, checksum, registry, workflow and smoke evidence together. Exact top-level npm pins do not lock all transitive packages.

See [repair ledger](../../FIXES.md), [native runbook](../../docs/engineering/NATIVE_VALIDATION.md) and [migration workflow](../../workflows/15_KIT_UPGRADE.md).

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G085 | Pinned dependencies, tools and licenses reviewed | project_policy |

### Source links to recheck

- [A10 — Third-party SDK requirements](https://developer.apple.com/support/third-party-SDK-requirements/)
- [E09 — GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)
- [T02 — XcodeBuildMCP repository / pinned README](https://github.com/getsentry/XcodeBuildMCP/blob/v2.7.0/README.md)
- [E10 — GitHub actions/checkout v7.0.1 immutable tag](https://api.github.com/repos/actions/checkout/git/ref/tags/v7.0.1)
- [E11 — PyYAML 6.0.3 package metadata](https://pypi.org/project/PyYAML/6.0.3/)
- [T11 — XcodeGen 2.46.0 release and distribution checksum](https://api.github.com/repos/yonaskolb/XcodeGen/releases/tags/2.46.0)
- [E12 — GitHub macOS 15 runner image and installed Xcode versions](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)
- [E13 — actions/upload-artifact v4.6.2 immutable tag reference](https://api.github.com/repos/actions/upload-artifact/git/ref/tags/v4.6.2)
- [E14 — Git configuration: filesystem monitors and command execution](https://git-scm.com/docs/git-config)
- [T12 — jsonschema: explicit local reference resolution and Registry migration](https://python-jsonschema.readthedocs.io/en/stable/referencing/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
