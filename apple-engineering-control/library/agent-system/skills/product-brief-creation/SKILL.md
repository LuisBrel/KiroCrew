---
name: product-brief-creation
description: "Use when turning research, requests or feedback into a product brief: stating the problem, target user and outcome, explicit exclusions, assumptions to test, and measurable success criteria before design."
---

> Detailed compatibility reference. Start with `product-specification`; this retained card is not separately auto-discovered.

# Product brief creation

## Purpose

Convert evidence into a bounded problem, user outcome, explicit exclusions, assumptions, and measurable success without prescribing implementation prematurely.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Convert evidence into a bounded problem, user outcome, explicit exclusions, assumptions, and measurable success without prescribing implementation prematurely.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- The problem statement names who has the problem and the evidence for it (support tickets, interview notes, usage data), not the proposed solution.
- The outcome is measurable with a baseline, a target and a timeframe, for example task completion rising from 60 to 80 percent within one release.
- Non-goals are written down; a brief with no exclusions invites scope creep and fails review.
- Each assumption is listed with how it will be tested and which result would change the plan.
- Accessibility, privacy, localization and platform constraints appear up front rather than as later polish.
- The brief does not prescribe UI or architecture; implementation detail moves to the specification unless it is a hard constraint.
- Test it on a reader outside the team: after one read they can state the problem and the success metric.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Product brief creation** is checked.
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
Responsible persona: `product-manager`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
