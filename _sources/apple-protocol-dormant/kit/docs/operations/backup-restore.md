# Backup and restore

Checkpoint SQLite atomically, verify hashes and permissions, copy only from a consistent snapshot, test restore in a clean directory, and reconcile commits/worktrees before resume.

## Procedure

1. Read root `AGENTS.md` and the nearest nested guide.
2. Run `make doctor` and inspect environment-specific limitations.
3. Use dry-run/read-only commands before mutations; retain structured output.
4. Execute the narrowest relevant tests, then integration/security/quality gates.
5. Record exact commands, exit codes, artifacts, not-run reasons, decisions, risks, and the independent reviewer.

## Safety and rollback

Do not access production, secrets, signing, external writes, deployment, or destructive operations without scoped approval. Prefer reversible changes, bounded retries, atomic writes, and a tested checkpoint/rollback path.

## Evidence

The required evidence is a machine-readable result plus a concise human report linked to acceptance criteria. A missing tool or credential is `NOT_RUN_ENVIRONMENT_UNAVAILABLE`, not a pass.
