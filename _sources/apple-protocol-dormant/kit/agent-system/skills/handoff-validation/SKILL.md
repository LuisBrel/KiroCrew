---
name: handoff-validation
description: "Use when checking a worker's or agent's handoff before accepting it: verifying claimed commits, changed files, test outcomes, criteria coverage, unrun checks, decisions and remaining risks."
---

> Detailed compatibility reference. Start with `evidence-traceability`; this retained card is not separately auto-discovered.

# Handoff validation

## Purpose

Require commits, files, criteria, commands, exact test outcomes, unrun reasons, decisions, risks, remaining work, and independent reviewer suggestion.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Require commits, files, criteria, commands, exact test outcomes, unrun reasons, decisions, risks, remaining work, and independent reviewer suggestion.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Resolve every claimed commit (`git cat-file -e <sha>`) and confirm its diff touches the listed files and nothing undeclared.
- Re-run at least one claimed test command and compare its summary line with the handoff; a pass reported without command output is unverified.
- Map each acceptance criterion to evidence in the handoff; a criterion with no evidence stays open whatever the overall status says.
- Require a specific reason for every skipped or unrun check (for example `NOT_RUN_ENVIRONMENT_UNAVAILABLE`), not a bare 'not needed'.
- Confirm decisions say who made them and why, and that risks and remaining work are concrete enough for someone else to pick up.
- Validate the handoff against its schema and reject it when required fields are empty or hold placeholders such as TBD.
- Name a reviewer who did not do the work and confirm they can reproduce the main conclusion from the handoff alone.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Handoff validation** is checked.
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
