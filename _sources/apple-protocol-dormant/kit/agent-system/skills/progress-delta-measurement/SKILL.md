---
name: progress-delta-measurement
description: "Use when deciding whether an agent loop or work cycle made real progress: comparing task states, merged code, test results, resolved findings and blockers between cycles, or stopping a stalled loop."
---

> Detailed compatibility reference. Start with `engineering-loop`; this retained card is not separately auto-discovered.

# Progress-delta measurement

## Purpose

Compare task states, accepted code, test outcomes, resolved findings, and blockers between cycles so prose-only activity cannot extend execution.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Compare task states, accepted code, test outcomes, resolved findings, and blockers between cycles so prose-only activity cannot extend execution.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Snapshot measurable state at the end of each cycle: task statuses, commit SHAs, test pass and fail counts, open finding ids and blocker list.
- Compute the delta from those snapshots only, for example new commits on the target branch, tests flipped from fail to pass, findings closed; narrative text in a report counts as zero.
- Require each claimed improvement to cite an artifact (SHA, test log line, finding id) that the next cycle can re-check.
- Treat regressions as negative progress: a test that went from pass to fail or a reopened finding subtracts from the delta.
- Stop or escalate after a fixed number of cycles (for example two) with zero or negative delta instead of extending execution.
- Test the measurement with a fixture where a cycle only rewrites a summary, and assert it records zero progress.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Progress-delta measurement** is checked.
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
