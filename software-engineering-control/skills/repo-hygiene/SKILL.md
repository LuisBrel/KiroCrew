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

## Deliverables
Audit output; and, when approved, a recoverable move with a manifest (original path,
trash path, size, gate evidence) plus a restore script, and a receipt.

## Failure and stop conditions
Refuse to remove when: the session status is not terminal, its branch is not
merged/deleted, evidence paths point inside an unverified checkout, files are
referenced by queue state, or the target is protected (`workspace/checks`,
`production/`, `history/worktrees/verification-source`, active sessions, receipts).
Escalate the list to the owner instead of acting.
