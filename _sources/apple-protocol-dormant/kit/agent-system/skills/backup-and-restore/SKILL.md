---
name: backup-and-restore
description: "Use when designing, auditing or drilling backups: setting RPO and RTO, retention and encryption, restoring into an isolated environment, verifying restored data, or recovering keys and credentials."
---

> Detailed compatibility reference. Start with `backup-restore`; this retained card is not separately auto-discovered.

# Backup and restore

## Purpose

Define recovery point and time objectives, encrypted backups, retention, restore isolation, integrity checks, credential recovery, and regular drills.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Define recovery point and time objectives, encrypted backups, retention, restore isolation, integrity checks, credential recovery, and regular drills.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Write the RPO and RTO for each data class, then check that the backup schedule and the measured restore time actually meet them.
- Perform a real restore into an isolated environment (separate account or namespace, no production credentials) and time it end to end; a backup that has never been restored counts as no backup.
- Verify the restored data, not the exit code: compare row counts, checksums or application invariants with the source snapshot.
- Confirm backups are encrypted at rest with keys held outside the backed-up system, and that the key recovery procedure is documented and has been drilled.
- Check retention and immutability: object lock or write-once storage, deletion that requires separate privileges, and expiry that matches the written policy.
- Test the bad cases: a corrupted or partial backup, a restore across a schema version change, and a restore while the primary system is unavailable.
- Record each drill with date, operator, duration and outcome; a drill overdue against its interval is a finding.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Backup and restore** is checked.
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
