---
name: checkpoint-resume
description: "Use when long-running agent or batch work must survive interruption: writing checkpoints, resuming after a crash or timeout, clearing stale locks, or reconciling worktrees."
---

> Detailed compatibility reference. Start with `engineering-loop`; this retained card is not separately auto-discovered.

# Checkpoint and resume

## Purpose

Atomically snapshot durable state and repository references, detect stale locks and interrupted tools, reconcile worktrees, and never mark interrupted tasks successful.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Atomically snapshot durable state and repository references, detect stale locks and interrupted tools, reconcile worktrees, and never mark interrupted tasks successful.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Write checkpoints atomically: write a temp file in the same directory, fsync it, then rename it over the old checkpoint; a torn or half-written file after a forced termination is a failure.
- Store the repository HEAD SHA, branch, dirty-file list and step index in each checkpoint, and refuse to resume when HEAD or the tracked files no longer match.
- Give each lock an owner PID, host and timestamp; treat it as stale only when the owner process is gone and the lease has expired, and test both a live and a dead owner.
- Mark a step done only after its output is verified on disk; a step interrupted mid-tool-call resumes as pending or failed, never as succeeded.
- Make each step idempotent or record an operation ID, so a replay after resume does not double-apply commits, uploads or messages.
- Test resume by terminating the process at each step boundary and mid-step, then compare the final state with an uninterrupted run.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Checkpoint and resume** is checked.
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
