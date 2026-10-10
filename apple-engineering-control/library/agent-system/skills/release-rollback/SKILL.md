---
name: release-rollback
description: "Use when planning how to undo a release: feature-flag kill switches, phased release pauses, backend redeploys, reversible migrations, data repair, or rollback triggers and owners."
---

> Detailed compatibility reference. Start with `appstore-release`; this retained card is not separately auto-discovered.

# Release rollback

## Purpose

Define flag, app, backend, migration, and data rollback paths with triggers, authority, compatibility windows, integrity validation, and communication.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Define flag, app, backend, migration, and data rollback paths with triggers, authority, compatibility windows, integrity validation, and communication.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Put risky behavior behind a remote feature flag with a tested kill switch, and verify the app falls back to safe defaults when the flag service is unreachable.
- For App Store builds, use phased release so the rollout can be paused, and plan a fix-forward build plus server-side mitigation, because a shipped binary cannot be pulled back from devices.
- Keep backend APIs compatible with every app version still in the field for the compatibility window; test the previous app build against the new backend and the new build against the old backend.
- Use expand-and-contract migrations: add new columns or tables, move readers and writers, and drop old structures only after rollback is no longer needed; rehearse the down path on a copy of production data.
- Write rollback triggers as measurable thresholds (crash-free sessions, error rate, latency) with a named person authorised to act, and time a rollback rehearsal.
- After a rollback, validate the integrity of records written by the new version and send the prepared customer and support communication.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Release rollback** is checked.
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
Responsible persona: `release-coordinator`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
