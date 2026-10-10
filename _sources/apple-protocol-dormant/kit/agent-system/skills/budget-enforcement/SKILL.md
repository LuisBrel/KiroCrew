---
name: budget-enforcement
description: "Use when an agent run, task or workflow needs hard limits on tokens, credits, wall-clock time, tool calls or retries, including pre-flight estimates, mid-run checks, overrun handling and spend audit."
---

> Detailed compatibility reference. Start with `engineering-loop`; this retained card is not separately auto-discovered.

# Budget enforcement

## Purpose

Track reported tokens, cost, wall time, tool calls, and retries; preserve unknown values; stop before limits; and approval-gate increases.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Track reported tokens, cost, wall time, tool calls, and retries; preserve unknown values; stop before limits; and approval-gate increases.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Define each budget as a numeric cap with a unit and an owner (for example 200k tokens, 30 tool calls, 20 minutes wall clock) before the run starts, and record it in task state.
- Check spend before every costly step, not only at the end: the check runs before a model call or subagent spawn so an overrun is prevented, not merely reported.
- Count retries and subagent spend against the parent budget; a child that starts with a fresh counter is a bypass.
- Reserve headroom (around 10-15 percent) for writing the handoff, so a run that hits its cap still leaves a valid partial result.
- On breach, stop with a typed outcome such as BUDGET_EXHAUSTED plus the last safe checkpoint; continuing silently, or retrying on a cheaper tier without approval, is a fail.
- Test with a fixture whose cap sits below the known cost and assert the run halts at the cap with an audit record of actual versus allowed spend.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Budget enforcement** is checked.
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
