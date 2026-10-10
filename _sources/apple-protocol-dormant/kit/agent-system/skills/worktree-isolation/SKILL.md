---
name: worktree-isolation
description: "Use when several agents or writers work in one repo at once: one git worktree per writer, validated branch names, clean baselines, argument-array git calls, safe cleanup, and conflict escalation."
---

> Detailed compatibility reference. Start with `repo-bootstrap`; this retained card is not separately auto-discovered.

# Worktree isolation

## Purpose

Create one safe Git worktree per writer with validated branch names, clean baselines, argument arrays, bounded cleanup, and conflict escalation.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Create one safe Git worktree per writer with validated branch names, clean baselines, argument arrays, bounded cleanup, and conflict escalation.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Create each writer's tree with `git worktree add -b <branch> <path> <base-sha>` from a pinned base commit, one writer per worktree, and record the base SHA.
- Validate branch names with `git check-ref-format --branch <name>` plus an allowlist pattern; reject names starting with `-` or containing `..`.
- Confirm a clean baseline (`git -C <path> status --porcelain` is empty) and run the baseline tests once to record failures that already exist.
- Call git with argument arrays (`subprocess.run(["git", "-C", path, ...])`), never a shell string built from task input.
- The stash stack, hooks and config are shared by all worktrees of a repo, so isolation never relies on the stash; commit to the writer's branch instead.
- Remove trees with `git worktree remove <path>` (forcing only when verified disposable) and `git worktree prune`; never delete a path missing from `git worktree list --porcelain`.
- Detect overlapping edits before merging (`git merge-tree --write-tree <a> <b>`) and escalate instead of auto-resolving.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Worktree isolation** is checked.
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
