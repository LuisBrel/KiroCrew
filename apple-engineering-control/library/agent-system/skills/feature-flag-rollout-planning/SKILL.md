---
name: feature-flag-rollout-planning
description: "Use when shipping behind a feature flag or staged rollout: flag naming and defaults, percentage or cohort ramps, kill switches, guardrail metrics, phased release, and flag cleanup after launch."
---

> Detailed compatibility reference. Start with `product-specification`; this retained card is not separately auto-discovered.

# Feature flag and rollout planning

## Purpose

Define safe defaults, cohorts, health metrics, kill switches, data compatibility, rollback authority, and flag removal deadlines.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Define safe defaults, cohorts, health metrics, kill switches, data compatibility, rollback authority, and flag removal deadlines.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Give every flag an owner, a safe default (off) used when the flag service is unreachable, and a removal date stored with the flag.
- Define the ramp as explicit steps (for example 1, 5, 25, 50, 100 percent) with a minimum soak time and the guardrail metrics checked at each step: crash-free sessions, error rate, p95 latency.
- Write automatic rollback thresholds before the ramp starts; choosing the threshold after seeing the data is a fail.
- Bucket users stably (hash of user or install id) so nobody flips between variants across launches.
- Test both flag states and the unreachable-service default in CI; a path that only ever ran with the flag on is untested.
- For client apps a shipped binary cannot be rolled back: pair the remote flag with App Store phased release and prove the kill switch on the oldest supported app version.
- Remove the flag and its dead branch once at 100 percent; a flag past its removal date is a finding.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Feature flag and rollout planning** is checked.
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
Responsible persona: `technical-product-manager`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
