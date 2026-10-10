---
name: file-ownership
description: "Use when assigning parallel agents or tasks exclusive or shared-read file scopes, detecting overlapping claims, blocking path escapes, or releasing claims at handoff."
---

> Detailed compatibility reference. Start with `agent-orchestration`; this retained card is not separately auto-discovered.

# File ownership

## Purpose

Canonicalize exclusive and shared-read patterns, detect overlap and case collisions, block root or symlink escape, and release claims at handoff.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Canonicalize exclusive and shared-read patterns, detect overlap and case collisions, block root or symlink escape, and release claims at handoff.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Canonicalize every claimed path before comparing: make it absolute, normalize separators, collapse '..', and resolve symlinks with realpath.
- Detect overlap between claims, including a directory claim that contains another agent's file claim and glob patterns that match the same file.
- Compare case-insensitively on default APFS and NTFS volumes so README.md and readme.md collide; test with both spellings.
- Reject any claim or write that resolves outside the repository root, including symlinks that point outside and absolute paths in the claim.
- Allow many shared-read claims but only one exclusive-write claim per path; a second exclusive claim is refused, not silently queued.
- Release claims at handoff or on task failure, expire claims whose owner session is gone, and check git status to confirm no agent wrote outside its claimed set.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **File ownership** is checked.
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
Responsible persona: `task-graph-planner`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
