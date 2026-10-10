---
name: architecture-decision-records
description: "Use when a significant design choice must be recorded or revisited: writing a new ADR, superseding or deprecating one, comparing options, or tracing why a boundary, dependency or pattern was chosen."
---

> Detailed compatibility reference. Start with `swift-architecture`; this retained card is not separately auto-discovered.

# Architecture decision records

## Purpose

Capture context, options, decision drivers, consequences, validation, supersession, and rejected alternatives without rewriting history.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Capture context, options, decision drivers, consequences, validation, supersession, and rejected alternatives without rewriting history.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Each ADR has a unique sequential number, a date, and a Status limited to Proposed, Accepted, Deprecated or Superseded; any other status value is a review finding.
- Accepted ADRs are not rewritten: a change of mind is a new ADR marked `Supersedes ADR-N`, and the old record is edited only to add `Superseded by ADR-M`.
- The Context section states the forces with evidence (measurements, incidents, requirement IDs) rather than restating the conclusion.
- At least two real options are compared with their trade-offs, including doing nothing where that is viable; a single-option ADR is a justification, not a decision.
- Consequences include the negative ones and say how the decision will be validated: a metric, a test, or a review date.
- Cross-check the code: an implementation that contradicts an Accepted ADR, or an ADR naming a module that no longer exists, means one of the two must be updated.
- Keep ADRs in the repository (for example `docs/adr/`) so a decision is reviewed in the same change as the code it governs.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Architecture decision records** is checked.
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
Responsible persona: `principal-apple-architect`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
