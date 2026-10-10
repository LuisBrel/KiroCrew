---
name: user-story-acceptance-criteria-quality
description: Use when a task requires user story and acceptance criteria quality; it provides a bounded, evidence-based procedure and explicit stop conditions.
---

> Detailed compatibility reference. Start with `product-specification`; this retained card is not separately auto-discovered.

# User story and acceptance criteria quality

## Purpose

Rewrite vague behavior into observable Given/When/Then outcomes, negative paths, data conditions, and criterion identifiers suitable for traceability.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Locate the accepted evidence and decision owner.
2. Write observable outcomes before solution language.
3. Apply this skill's central rule: Rewrite vague behavior into observable Given/When/Then outcomes, negative paths, data conditions, and criterion identifiers suitable for traceability.
4. Cross-check state, accessibility, privacy, analytics, and rollback implications.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **User story and acceptance criteria quality** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `docs/sources/source-index.yaml` — official-source provenance and verification dates.
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `specification-agent`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
