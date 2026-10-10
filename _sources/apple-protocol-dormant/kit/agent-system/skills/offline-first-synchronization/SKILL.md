---
name: offline-first-synchronization
description: "Use when an app must work offline and sync later: local-first reads, a durable outbox of writes, idempotency keys on replay, ETag/version conflict detection, ordering, and visible sync status."
---

> Detailed compatibility reference. Start with `auth-and-sync`; this retained card is not separately auto-discovered.

# Offline-first synchronization

## Purpose

Maintain local read availability, durable write intent, idempotent replay, conflict detection, explicit resolution, ordering, and observable sync status.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Inspect module boundaries and compiler mode.
2. Model ownership, isolation, cancellation, errors, and public API impact.
3. Apply this skill's central rule: Maintain local read availability, durable write intent, idempotent replay, conflict detection, explicit resolution, ordering, and observable sync status.
4. Add focused tests and compile the smallest affected package.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Reads come from the local store (SwiftData, Core Data or SQLite) first; launching in Airplane Mode shows the last synced data, not a spinner or an error.
- Writes go to a durable outbox in the same local transaction as the optimistic change, so termination between saving and sending loses nothing.
- Each outbox entry carries a client-generated UUID sent as an `Idempotency-Key` header; replaying the same entry twice yields one server change.
- Updates send the known version (`If-Match` with the ETag, or a version field); a 412 or 409 triggers explicit conflict resolution, never silent last-write-wins on user data.
- Replay keeps per-entity order and retries with exponential backoff plus jitter; permanent 4xx failures move the entry to a failed state the user can see.
- `NWPathMonitor` is only a hint to retry sooner; the client always attempts and handles failure.
- The UI shows pending, failed and synced state per item; test with Network Link Conditioner (100% loss, high latency) and app termination mid-sync.

## Apple guidance

- [Network framework reference](https://developer.apple.com/documentation/network)
- [SwiftData framework reference](https://developer.apple.com/documentation/swiftdata)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Offline-first synchronization** is checked.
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
Responsible persona: `integration-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
