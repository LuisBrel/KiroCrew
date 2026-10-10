---
name: repo-bootstrap
description: Inspect, create or attach this kit to an owner-selected repository without overwriting existing work.
---

# Repo Bootstrap

## When to use
Inspect, create or attach this kit to an owner-selected repository without overwriting existing work.

## Required context
Follow KIT_ROOT/REPO_ROOT definitions in AGENTS.md. Read core steering, current status, the task and its applicable gate/source IDs. Do not read unrelated credentials or all skills at once.

## Procedure
1. Resolve KIT_ROOT and the owner-selected local REPO_ROOT. Reject symlink traversal or ambiguous nested repositories. Inspect root/nested instructions and uncommitted status before writes.
2. Preview `bootstrap_repo.py new --target <empty-folder>` or `attach --target <existing-repo>`. Review the entire planned file set and any conflicts. A remote URL is a pointer, not permission to create/push/clone.
3. Apply only the reviewed plan. Preserve existing AGENTS.md and create a merge note instead of replacing it. Record a local target file and review any non-FieldBrief product mismatch.
4. Verify checksums, skill discovery, root paths and client instructions. Confirm the agent can name its primary skill, gate IDs and expected checks without executing a build.
5. On the Mac, discover the actual project/workspace, scheme and simulator; then configure build tooling. Never reuse an unrelated repository's signing team or MCP session defaults.

## Deliverables and stop conditions
Dry-run manifest, conflict list, target record and bootstrap smoke-test evidence. Stop on nonempty new target, an existing managed kit, unknown origin, unsafe path or conflicting policy.

## Verification
Run the appropriate checks with exact command/revision/exit evidence. Record blocked platform work as NOT RUN. Do not authorize publication, account actions or purchases from a skill.

## Workflow
Use `workflows/01_REPO_SETUP.md` from KIT_ROOT.

## v2.1 operational corrections

Default metadata inspection avoids Git status because repository configuration can name executable helpers. Request code trust before status/build. Do not overwrite customized v2: use workflows/15_KIT_UPGRADE.md and resolve three-way conflicts manually. Attach mode preserves existing steering and requires its adapter to be reviewed.

See [repair ledger](../../FIXES.md), [native runbook](../../docs/engineering/NATIVE_VALIDATION.md) and [migration workflow](../../workflows/15_KIT_UPGRADE.md).

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G086 | Target repository and clean release revision confirmed | project_policy |

### Source links to recheck

- [E02 — Codex AGENTS.md discovery](https://developers.openai.com/codex/guides/agents-md)
- [E03 — Codex skill discovery](https://developers.openai.com/codex/skills)
- [E08 — Git worktree manual](https://git-scm.com/docs/git-worktree)
- [E14 — Git configuration: filesystem monitors and command execution](https://git-scm.com/docs/git-config)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
