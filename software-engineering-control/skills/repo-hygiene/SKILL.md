---
name: repo-hygiene
description: Keep the owned repos free of disk pollution — audit session clones, benchmark bodies, stray worktree clones, and prune recoverably using each repo's own retention tooling.
---

# Repo Hygiene

## When to use
Before or after any heavy repo task (especially session-harness, studio, or benchmark work),
when free space drops below ~100 GiB, and at task close whenever a session's work was
integrated (branch merged/deleted). Also when the owner reports disk pressure.

## Procedure
1. Run `scripts/hygiene-audit.sh` (bounded, read-only; from the installed app set
   `WORK_ROOT` to the folder that holds kirocrew_apps): free space, harness-session
   statuses, video-pipeline workspace counts, stray clones, registered worktrees.
   Then `python3 scripts/skill-hygiene.py report` (read-only): skill names with more
   than one real copy across the host skill roots, and KiroCrew update leftovers;
   `clean-leftovers --apply` moves the leftovers into a timestamped KiroCrew backup
   folder, only after the owner approves.
2. For each TERMINAL session clone holding heavy data (`session.json` status
   complete/closed/completed AND branch deleted): keep receipts + evidence, move heavy
   REGENERABLE data (model weights, hf-caches, benchmark bodies, render intermediates)
   to Trash with a manifest, and record the regeneration path in the report.
3. Prefer each repo's own tooling: video-pipeline (`docs/RETENTION_POLICY.md`,
   `docs/GIT_WORKSPACE_RETENTION.md`, `docs/REPOSITORY_STORAGE_RETENTION.md`,
   `pipeline.garbage_collector` dry-run first, `tools/git_workspace.py --retire`,
   `tools.production_queue purge-terminal`). Never broad-delete; never `rm -rf`;
   never empty the Trash (owner-only).
4. Debris you did not create: do not touch silently — list path / size / status /
   last activity / why it is safe, and propose the recoverable cleanup.
5. End the completion report with a footprint line (created / removed / remaining).

Tidying a folder or a repository root (not heavy session data): `references/recoverable-tidy.md`.

## Removing git worktrees
1. **Pre-check each one, read-only, right before removing it.** `git -C <wt> status --porcelain`
   is empty; its HEAD is on main (`git merge-base --is-ancestor HEAD main`), or its branch is kept
   and every commit of it is on main; `git worktree list --porcelain` shows it neither locked nor
   prunable; nothing in it changed in the last 6 hours; no running process names its path. Any
   failure is HOLD, with the reason.
2. **Size the ignored files first** (`git -C <wt> status --porcelain --ignored`): removal deletes
   them for good. Caches, build output and venvs are rebuildable; logs, local config, env files,
   test output and data files are not: HOLD, and copy them out only with the owner's yes. Name a
   credential or session file; never open it.
3. **Remove only the worktrees the owner named, one at a time:** `git -C <main> worktree remove <wt>`.
   Never `--force`, never `git worktree prune`, never delete the folder by hand, never delete the
   branch. When git refuses, record its message and skip that one.
4. **After each removal:** the path is gone from `git worktree list`; the branch still exists, or
   `git cat-file -t <sha>` prints `commit` for a detached HEAD; the main checkout's
   `status --porcelain` is unchanged; the worktree count fell by exactly one.
5. **Write the undo, do not run it:** `git -C <main> worktree add <path> <branch>`, or
   `--detach <path> <sha>`. It restores tracked files only, never the ignored ones.

## Deliverables
Audit output; and, when approved, a recoverable move with a manifest (original path,
trash path, size, gate evidence) plus a restore script, and a receipt.

## Failure and stop conditions
Refuse to remove when: the session status is not terminal, its branch is not
merged/deleted, evidence paths point inside an unverified checkout, files are
referenced by queue state, or the target is protected (`workspace/checks`,
`production/`, `history/worktrees/verification-source`, active sessions, receipts).
Escalate the list to the owner instead of acting.
