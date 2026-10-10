---
name: persistence-migration
description: "Use when changing a stored schema or on-disk format: SwiftData VersionedSchema and migration plans, Core Data model versions and mapping models, file formats, or UserDefaults keys existing users hold."
---

> Detailed compatibility reference. Start with `persistence-migrations`; this retained card is not separately auto-discovered.

# Persistence and migration

## Purpose

Version local storage, migrate transactionally, preserve user data, test representative old stores, define recovery, and avoid silent destructive fallback.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Version local storage, migrate transactionally, preserve user data, test representative old stores, define recovery, and avoid silent destructive fallback.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Version every schema change: a SwiftData `VersionedSchema` in a `SchemaMigrationPlan`, or a new Core Data model version with lightweight migration or a mapping model; editing a shipped model in place is a finding.
- Keep fixture stores from each shipped version in the test bundle, open each one with the new code, and assert the migrated values match expectations.
- Migrate in a transaction or on a copy and swap only after success, so a crash midway leaves the original store readable.
- Never answer a migration failure by deleting the store silently; surface the error, keep the original file, and offer a recovery path.
- Test large and awkward stores: many thousands of rows, nulls in newly required fields, and duplicates that violate a new unique constraint.
- Check custom migration stages for idempotency: running a stage twice must not duplicate or corrupt data.
- Define downgrade behavior: an older app version opening a newer store must fail safely rather than corrupt it.

## Apple guidance

- [SwiftData framework reference](https://developer.apple.com/documentation/swiftdata)
- [Core Data framework reference](https://developer.apple.com/documentation/coredata)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Persistence and migration** is checked.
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
Responsible persona: `database-migration-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
