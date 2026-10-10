# Neural Rule Packing Lab: remaining retirement work

> **Historical (2026-09-20). Do not run.** The retirement this describes is complete: both
> repositories were deleted, and `capture_neural.py` and `audit_neural_local.py` were removed
> on 2026-10-02. See `docs/consolidation/retirement/STATUS.md`.

Updated 2026-09-20. Exact retirement target:
`nibelung-vault/neural-rule-packing-lab`, repository ID `1346771072`.

> **Superseded 2026-09-20 (later the same day).** The repository was deleted on GitHub by the owner after this audit's prerequisites completed, and the specifically authorized local archives were then permanently deleted by explicit owner decision. The steps below were executed (see the readiness, finalization and deletion receipts); this file is retained as history. No deleted archive remains recoverable.

**GitHub deletion: NOT CLEARED. Local deletion: NOT CLEARED.**
The selected library's dependency/safety corrections are tested locally and retained
in kirocrew_apps. The ACTUAL complete remote archive and Mac/local-only audit remain.
Neither a package of repaired source nor a list of commit hashes is that archive.

## Finish in this order

1. Obtain current kirocrew_apps/main without discarding local work. Run the selected
   tests in VERIFICATION_20260920.md in a reviewed environment. The original library
   transplant import was incomplete; do not rely on the earlier six-file copy alone.
2. Preview `python tools/repository_retirement/capture_neural.py`.
3. On the owner's authorized machine, use a fresh external backup destination and
   explicit source roots. This uses existing gh/Git read access; delete_repo scope
   is neither required nor requested. Example (APPS_ROOT is the actual checkout):

```bash
python tools/repository_retirement/capture_neural.py \
  --destination "$HOME/StudioData/repo-backups/neural-rule-packing-lab-$(date -u +%Y%m%dT%H%M%SZ)" \
  --source-root "${APPS_ROOT:?actual apps checkout}" \
  --max-bytes 2147483648 --seconds 1800 --execute
```

4. Read capture.json and FILES.json, the preserved all-ref inventory and the real
   independent restore receipt. Resolve reported attachment/wiki/submodule/metadata
   blockers. Do not edit receipts or waive a mismatch to get a passing status.
   Retain all historical encoded research and branch alternatives in the archive;
   do not execute extraction scripts or activate old runtimes. Archive-only is an
   intentional disposition, not disposal or scientific endorsement.
5. Audit explicitly identified local neural clones/worktrees read-only. Preserve
   unique commits/stashes, staged and unstaged changes, untracked/ignored research
   and large experiments separately. Check shared Git storage and nested repos.
   A remote mirror does not cover local-only content. Never remove a parent folder,
   experiment store, backup, native artifact or similarly named project.
6. Review actual KiroCrew projects/tasks/skills and other code for live imports,
   remotes, paths or allocations bound to the old repo. Historical provenance links
   are not runtime dependencies. Resolve GitHub Projects/App/integration settings
   that matter; the capture does not export secrets or unlisted platform services.
7. Confirm owner custody of the archive outside every proposed local deletion path.
   Immediately refresh remote ID and refs and compare them with the capture.
8. Return SEPARATE GitHub and exact-local-path retirement verdicts with evidence.
   Stop for owner deletion approval. No tool in this process deletes repositories.

## Scope exclusions

Do not modify/delete any other repository, GitHub credential scope, Actions setting,
tunnel, live model baseline, KiroCrew stores or unrelated workspace. The name
'Nibelung' is not a repository target. AI-Venture/AirMLX decisions do not authorize
loss of this repository's unpreserved work.

The future native agent rollout, pretrained-model qualification, GPU experiments
and new RSI studies are not mandatory prerequisites to archive a dependency-free
historical source repo. Complete preservation and destination compatibility are.
See KIROCREW_FINALIZE.md for the execution handoff, not another design exercise.
