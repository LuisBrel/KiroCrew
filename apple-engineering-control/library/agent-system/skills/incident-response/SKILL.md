---
name: incident-response
description: "Use when handling a live production incident: detecting, triaging severity, containing, rolling back, communicating status, verifying recovery, and running the post-incident review."
---

> Detailed compatibility reference. Start with `support-operations`; this retained card is not separately auto-discovered.

# Incident response

## Purpose

Use detection, safety, triage, containment, recovery, validation, communication, rollback, integrity, and post-incident ownership in a time-stamped record.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Use detection, safety, triage, containment, recovery, validation, communication, rollback, integrity, and post-incident ownership in a time-stamped record.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Open a time-stamped incident record at detection with severity, impact scope, incident commander and the alarm or report that triggered it; add an entry for every action and decision.
- Contain before diagnosing: turn off the feature flag, pause the rollout or phased release, or roll back the deploy, and record which mitigation stopped the impact.
- Preserve evidence before changing state: logs, metric snapshots, crash reports, and the exact build and config versions in play.
- Send stakeholder updates on a fixed cadence with impact, current action and next update time, even when nothing has changed.
- Verify recovery with the signal that detected the incident (error rate, crash-free sessions, latency SLI) staying within threshold for a defined window, not just a successful deploy.
- Check data integrity after recovery: reconcile records written during the incident and repair or flag corrupted ones.
- Close with a blameless post-incident review naming root cause, contributing factors, and owned action items with due dates.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Incident response** is checked.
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
Responsible persona: `incident-commander`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
