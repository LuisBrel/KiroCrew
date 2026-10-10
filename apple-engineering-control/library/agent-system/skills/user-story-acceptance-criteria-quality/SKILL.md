---
name: user-story-acceptance-criteria-quality
description: "Use when writing or reviewing user stories and acceptance criteria: vague requirements, Given/When/Then rewrites, negative and edge paths, data conditions, criterion ids, and test traceability."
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

## Concrete checks

- Rewrite each criterion as Given/When/Then with an observable outcome; words such as fast, intuitive, robust or properly with no measurable threshold are a fail.
- Give every criterion a stable id (for example AC-3) so tests, commits and review findings can cite it.
- Add at least one negative or error path per story (invalid input, no network, permission denied, empty data) alongside the happy path.
- State concrete data conditions and limits: field lengths, quantities, time zones, roles, and which existing records are affected.
- Check each criterion is testable by one automated or manual test and is independent of how it is implemented.
- Apply INVEST to the story and split it when criteria cover more than one user goal or cannot be delivered in one iteration.
- Mark open questions and assumptions explicitly instead of hiding them inside a criterion.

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
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `specification-agent`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
