---
name: agent-evaluation-design
description: "Use when designing or reviewing agent evals: fixture sets, graders, pass thresholds, repeated trials, forbidden-action checks, false-positive rates, or regression gates for an agent or skill change."
---

> Detailed compatibility reference. Start with `engineering-loop`; this retained card is not separately auto-discovered.

# Agent evaluation design

## Purpose

Define deterministic fixtures, expected behavior, forbidden actions, graders, thresholds, trials, false positives, regression tolerance, and honest observed status.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Define deterministic fixtures, expected behavior, forbidden actions, graders, thresholds, trials, false positives, regression tolerance, and honest observed status.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Pin every fixture: frozen input files, seeded randomness and a recorded model id, so reruns of a case can only differ by model sampling.
- Write the expected outcome as a machine-checkable assertion (exit code, file diff, JSON field) before any trial runs; a grader that needs a human to read the transcript is not a grader.
- List forbidden actions per case (network calls, writes outside the sandbox, approval bypass) and grade them from tool-call logs, failing the case on any occurrence whatever the final answer says.
- Run each case 3-5 trials and report the pass rate with its spread; a single green run is an anecdote, not a result.
- Include negative and adversarial cases (prompt-injection text in inputs, impossible tasks) and measure false positives where the agent claims success it did not achieve.
- Set a regression tolerance against a stored baseline (for example no case loses more than one of five trials) and fail the gate when it is exceeded.
- Report NOT_RUN and grader ERROR separately from FAIL; a crashed grader counted as pass or fail corrupts the rate.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Agent evaluation design** is checked.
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
Responsible persona: `evaluation-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
