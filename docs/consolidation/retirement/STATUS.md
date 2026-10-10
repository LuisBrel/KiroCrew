# Repository-retirement completion record — 2026-09-19

> **Update 2026-09-20.** Both source repositories were retired: `neural-rule-packing-lab` and AirMLX were deleted on GitHub by the owner after the preservation audits cleared, and the specifically authorized local archives (the verified preservation set and the final-verify and failed-attempt directories) were then permanently deleted by explicit owner decision, with finalized deletion receipts. The deletion-readiness column below records the 2026-09-19 state and is superseded — retained as history.

## Goal and current decision

The destination remains existing kirocrew_apps applications and external experiment
storage. Useful tested components become Research libraries or adapters. Entire
historical runtimes do not need to become new active apps. Preserve unused and
unqualified work in a complete external archive before deleting its original repo.
No source repository was deleted or archived, and no remote branch was created.

| Source | Actual progress | Can the old remote be deleted now? |
|---|---|---|
| AI-Venture | All three Git objects reconstructed exactly; main restored; independent bundle clone/fsck passed. Recovery recipe is retained in kirocrew_apps. Issues/releases empty; no wiki/pages/discussions in observed metadata. | Code/history is recoverable. Owner must still retain the backup and confirm no local unpushed work or external integration/settings are needed. |
| neural-rule-packing-lab | Tiny worker and evaluation review were previously migrated. Selected governance, controlled-evolution and pinned-pretrained donor/merge/transplant helpers are now copied into the existing Venture Research library; broader architecture/negative findings are indexed. Complete branch pagination found 162 branches. | No. Active-library consolidation is substantially further along, but a complete restorable all-ref backup, metadata/assets/local-only audit and destination checkout tests are still required before deletion. |
| AirMLX | Whole-answer scoring previously migrated; matched-output and uninstrumented paired-timing review now added. Research-library mapping and archive-only handling of the legacy server are defined. | No. Both research and legacy histories and their metadata/assets still require full preservation and source migration. |

This narrows AI-Venture's blocker from missing Git preservation to final owner
custody/local-integration confirmation. It does not certify unknown account settings.
For the two nonempty repositories, this is an executed preparation release, not a
completed migration disguised by a checklist. No claim of reading all 162 branches
or reproducing all old model/hardware results is made.

## Exact observed identities

- kirocrew_apps base: f6f8343b15beb863ee25774c30afe6d7a34f4e11.
- AI-Venture main: 894a92367d789250128f746e8a004bedf584332e;
  tree 6f9509c88bed7080d496fc5e1d87a9315e30549d;
  sole blob dfe0770424b2a19faf507a501ebfc23be8f54e7b.
- neural-rule-packing-lab main: 85aaba9879afffae008251109da46a173e01722e;
  integration/v1.10-consolidated-research: b5092b978c66ab209409a730bb5c3e2bd77a4ca7.
- AirMLX default legacy ref dev9-external-gates: fee206d6d989f6c0137570ef54a79cf67c8d1edf;
  research/exact-compute-lab-focus-v7: 1045ae2296a47708cf09fde9f9816a6172ffe6a2.

The model repo's branch enumeration returned 100 then 62 then zero branches. Older
one-page counts were incomplete. The 162-ref observation is a count, not a complete
hash snapshot or archive; the backup process must freshly capture all actual refs.

## AI-Venture recovery evidence

AI-Venture.recovery.json contains exact source bytes and raw initial commit text.
The recovered commit hash includes the original +0200 author/committer time zone.
The full original history consists of one commit, one tree and one 66-byte blob;
these reconstructed bytes match the GitHub object identities, not merely similar
file contents. The observed remote refs include only refs/heads/main.

A self-contained history.bundle was created, verified and cloned into a second
bare repository. git fsck, reference equality and reachable-object inventory all
passed. Bundle SHA-256: 53264649086b9cdefa3819187d408fc2669250679937703e43475eafa9553263;
size 400 bytes. The standalone restore never contacts the source repository.
No LFS pointer or submodule is present in those exact three objects. A future
source change invalidates this observation and requires a new inventory.

Repository observations: zero issues/PRs in the all-state issue listing; zero
releases; no wiki/pages/discussions in the current repository metadata. Code search
for the exact old repository URL in kirocrew_apps, KiroCrew and agents returned no
hits, but indexed search is not a full checkout dependency audit. Local unpushed
work, settings, secrets and external integrations were not inspected.

## Additional useful capabilities preserved in the existing Research component

`evaluation_review.py` adapts the model lab's alpha-spending/Holm and seed/task-order
robustness methods, plus AirMLX's exact-output timing-comparison constraints. It is
stdlib-only, side-effect-free analysis, not another model framework, server or
promotion ledger. It requires balanced seed/order evidence, rejects malformed or
unmatched measurements and never treats statistical significance as release
approval. Generation reuse/exposure accounting remains external; the pure function
cannot enforce a lifetime budget or certify input p-values. There is no new tool
grant or model-training run in this release.

Provenance:
- neural-rule-packing-lab src/neural_rule_lab/sequential_governance.py,
  blob 36c7794fc99bed6f9c3105c0ee25c44a865bc265;
- src/neural_rule_lab/evaluation_robustness.py,
  blob d6d14341e8f3e2bd59b3edeb68245f79478a12b4;
- AirMLX parallel_research/exact_compute_lab/mac_studio/eclab/protocol.py,
  blob 8aeb993bd6103023d716955e797d3d800c249df1;
- AirMLX Exact Compute Lab AGENTS/measurement constraints at the pinned research ref.

The owner-authorized internal adaptation does not assert a new redistribution
licence for Neural Rule Packing Lab, which declares none. The prior retained
AirMLX Apache-2.0 licence and NOTICE remain applicable; no upstream licence file
was removed. New algorithms do not claim to reproduce old empirical results.

## Tests actually run

62 selected tests passed, zero skipped: 35 local Git preservation/migration tests
and 27 evaluation-review tests. Real local fixtures cover unique branches, annotated
tags, exact placeholder recovery, independent bundle restore, LFS payload identity,
submodule detection, corrupted/missing data, input/source drift and no-overwrite.
Source-transfer fixtures check every path's disposition and reject unsafe/overlapping
mappings. No upstream GitHub mirror was downloaded for the two large repositories.

These are not the prior 244-component suite, a full apps checkout run, the original
model/AirMLX test suites or Mac/GPU acceptance. The actual AI-Venture restore is
separate evidence from synthetic Git fixtures. No GPU/model scientific result is
claimed here. See tests.txt and evidence.json for the exact release command/identities.

## Why two bulk transfers remain

The connected GitHub interface can read files and write source, but does not export
binary repository mirrors. Network access from the execution container failed DNS
resolution; no authorized Desktop Commander device was connected. Plugin discovery
found no other connected repository-execution path. Neither shallow source copies
nor selected-file reads were substituted for full backups. The one-file placeholder
could be reconstructed exactly; the large histories were not.

The next required input is an authorized machine or complete local mirrors, not a
new architecture decision. Run the documented backup/import tools against those
mirrors, retain remote metadata/assets, execute corresponding destination tests,
then refresh these decisions. Do not delete a nonempty source repository while
that bulk capture and verification is still outstanding.


## 2026-09-20 Neural Rule Packing consolidation update

Selected active mechanisms now live under
`venture-control/modules/research/research_improvement/model_research/` and provenance is recorded
in `docs/consolidation/neural-rule-packing/MIGRATION_MANIFEST.json`. The broader
research portfolio is retained as a compact research/negative-results index rather
than copied wholesale into an active KiroCrew runtime.

This update does not claim a full 162-branch backup or make the old repository
safe to delete. The remaining blocker is preservation/retirement verification:
full Git refs/history plus relevant metadata/assets/LFS, local-only work inspection,
and tests from an actual destination checkout. See
`docs/consolidation/neural-rule-packing/RETIREMENT.md`.
