# Review and pin dependency/tool updates


**Load:** `dependency-supply-chain`, `xcodebuildmcp`, `project-configuration`, `apple-security-review`.

1. Check official release notes and immutable tag/commit/package metadata. Do not equate a fresh version number with a safe update or silently use `latest` in checked-in automation.
2. Review license, transitive dependencies, install/build hooks, macros/plugins, network endpoints, requested permissions, minimum host/runtime versions and telemetry changes. Development tools and shipping app SDKs are separate inventories.
3. Pin selected version/commit; for downloaded release artifacts verify the vendor-published checksum. A valid checksum proves consistency with that publication, not independent audit or trustworthiness.
4. Test in an isolated worktree/local environment. Recheck MCP schemas, workflow defaults, opt-outs, client discovery and native independent build (Mac only; on another host record it NOT RUN). Do not import vendor skills over canonical project instructions.
5. Update lock/source metadata and regenerate catalogs if needed. For XcodeBuildMCP the conservative validated profile/version check intentionally blocks silent pin changes; update validation expectations and tests in the same reviewed change.
6. Test regressions, document rollback and compare API/config migration. Only after review change the active developer environment. No installer runs just because an agent reads a skill.
7. Before a release, recheck the actual dependency resolution and app archive privacy manifests, not just manifest declarations. Unresolved license or security issues block release.

**Output:** reviewed dependency ADR, immutable pin, test evidence and rollback record. Sources T02–T10/E09. G084/G085 distinguish tool convenience from native validation and supply-chain review.
