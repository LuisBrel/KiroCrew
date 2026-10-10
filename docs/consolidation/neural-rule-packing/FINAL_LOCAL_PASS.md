# Neural repository retirement — execute the final preservation/local pass

> **Historical (2026-09-20). Do not run.** The retirement this describes is complete: both
> repositories were deleted, and `capture_neural.py` and `audit_neural_local.py` were removed
> on 2026-10-02. See `docs/consolidation/retirement/STATUS.md`.

Target ONLY `nibelung-vault/neural-rule-packing-lab`, repository ID `1346771072`.
The selected source is consolidated into existing Venture Research. Unselected
research remains archive-only; no second app/runtime/dashboard is required.
This instruction authorizes preparation and verification, NOT deletion.

## Current evidence and remaining capability

The source repairs/capture implementation from d17a076 remain in kirocrew_apps.
Additional owner changes to main were observed during this continuation and must
be preserved. The new `audit_neural_local.py` is read-only for explicitly supplied
clones; it never discovers or deletes them. Fifty tests passed with real temporary
Git repositories. This is not a capture of the real 162-branch repository.

A fresh connector enumeration returned 100, then 62, then zero branch names on
2026-09-20. That is not a branch-hash snapshot or a history backup. No connected
Desktop Commander device was available, and the execution container could not
resolve GitHub or run an installed gh. Therefore the actual mirror/metadata capture
and the user's Mac audit remain outstanding. Stop writing new research features
as a substitute for doing those operations on the authorized machine.

## One owner-authorized KiroCrew job

1. Identify the actual kirocrew_apps working copy and read AGENTS.md. Obtain the
   current main without discarding any local changes. Review current diff/commits;
   do not overwrite simultaneous work. Run the existing selected migration tests
   plus the retirement tests in an already reviewed environment. Do not install
   packages, enable Actions or change credentials merely to force a green result.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -p no:cacheprovider \
  venture-research/research_improvement/tests/test_model_research_migration.py \
  venture-research/research_improvement/tests/test_neural_library_closure.py \
  tools/repository_retirement/tests
```

2. Preview `python tools/repository_retirement/capture_neural.py`. Execute that
   existing acquisition tool on the owner's authorized machine with a fresh,
   external location, actual source roots and a reviewed capacity/time ceiling.
   This uses existing Git/gh read access. delete_repo scope is not needed.

```bash
python tools/repository_retirement/capture_neural.py \
  --destination "${CAPTURE:?fresh external backup directory}" \
  --source-root "${APPS_ROOT:?actual apps source root}" \
  --max-bytes 2147483648 --seconds 1800 --execute
```

   Use a new directory under the owner's approved backup storage, outside every
   clone/experiment source root. Preserve incomplete attempts. Read capture.json,
   FILES.json, remote refs, metadata/asset findings and independent restore evidence.
   Resolve actual reported blockers (including LFS/submodule/wiki/attachments when
   present), not by changing a failed receipt to true. Do not download from an
   assumed ChatGPT attachment: this operation creates the backup directly on the
   authorized machine from the real source repository.

3. Within previously authorized project roots, identify exact Neural Rule Packing
   Lab clone/worktree locations by their Git remotes, not their folder names. No
   indiscriminate home/Trash/session scan. Supply each exact identified location
   to the new read-only audit, together with the actual capture paths:

```bash
python tools/repository_retirement/audit_neural_local.py \
  --clone "${NEURAL_CLONE:?exact verified local clone path}" \
  --backup "$CAPTURE/verified-backup" \
  --restored "$CAPTURE/independent-restore.git" \
  --output "${LOCAL_AUDIT_RECEIPT:?new external receipt path}"
```

   Repeat --clone for other known clones/worktrees (maximum 32). A missing explicit
   path is reported as absent, not proof no clones exist elsewhere. Do not pass a
   backup/mirror as a deletion candidate. If no clone is identified in the approved
   search scope, record that scope and the negative result without inventing a path.

   The audit rechecks archive file hashes, independent Git integrity/ref/HEAD
   equality, full nonincremental bundle format and declared LFS payloads. It checks
   staged/unstaged/untracked/ignored paths, local branch/tag/stash identities, shared
   worktrees, submodules, masked index flags, custom hooks and unreachable/reflog-only
   objects. It compares local ref objects to the independent archive. Local file
   contents, secret values and symlink targets are not copied into the report.
   Git writes, external diff/text conversion/fsmonitor and network are disabled.

4. Resolve LOCAL findings separately: preserve unique commits/stashes/reflog-only
   research and needed staged/unstaged/untracked/ignored files. Inspect local Git
   config, hooks, LFS caches, nested/shared storage and actual running jobs. The
   remote bundle is not a backup of those files or settings. Do not automatically
   classify every ignored file as disposable. Where the owner explicitly declines
   to keep a local-only item, record its precise disposition and accepted loss.
   No blanket AirMLX/AI-Venture waiver applies here.

5. Review actual KiroCrew projects, relevant tasks/skills/allocations and source
   dependencies for the old remote, numeric ID and local paths. Distinguish a
   historical citation from an active import, path, job or deployment. Resolve
   important GitHub App/Projects/settings dependencies with available owner access;
   inaccessible checks remain unresolved rather than silently empty. Do not alter
   other repos, tunnels, artifact/Knowledge stores or credentials.

6. Retain the complete archive and receipts outside all proposed removal paths.
   Recheck source ID/refs immediately before the owner decision. A changed remote
   needs capture/update verification; a valid older archive is not current coverage.

7. Return ONE final report with separate verdicts:
   - GitHub: READY FOR OWNER DELETION DECISION or BLOCKED, with exact evidence.
   - Each local absolute path: READY FOR OWNER DELETION DECISION or BLOCKED.
   - Backup location, hash and independent restore result.
   - Actual source/test revision and failures/skips.
   - Unique local content dispositions and active dependency findings.
   - Protected storage and other repositories that will not be removed.

Stop for the owner's separate deletion approval. Do not execute `gh repo delete`,
remove folders, clean worktrees or empty Trash in this job. A 404 alone is not
proof of deletion. There is no need to finish future GPU/LLM/RSI experiments or the
entire live Venture rollout to retire a fully preserved, dependency-free historical
source repo. Those unrelated projects must not become an endless retirement gate.

## Limits of the new audit

This is bounded maintenance, not an OS sandbox or authorization system. Paths,
source, archive and local state are owner-controlled and must be quiescent. A clean
clone result only means the inspected worktree is clean and its current Git ref
objects are in the supplied verified archive. It never grants deletion, reviews
live integrations, preserves file contents, proves full platform metadata coverage,
or establishes owner custody. It does not rewrite the capture receipt. The current
archive file-size cap is 2 GiB; larger inputs require a separately reviewed tool
limit, not removal of validation. Filesystem state can change after any audit.

Primary reference:
https://docs.github.com/en/repositories/archiving-a-github-repository/backing-up-a-repository
https://git-scm.com/docs/git-bundle
