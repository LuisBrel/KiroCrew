# Bounded source and local generated storage

Git source size and local working-folder size are different. Keeping an output
under this repository does not authorize tracking it. Generated DOCX/HTML, render
pages, archives, model files and learner records remain ignored or release assets.

`repository-budget.json` sets a 100 MiB combined tracked-source ceiling for Learning
Protocol and its portable adapter, and a 5 MiB ordinary-file ceiling. Two existing
large authored/audit JSON files have exact current-size exceptions; they cannot
silently grow. Four existing authored reference notes are retained explicitly,
not certified as factually complete. Budget changes require deliberate review.

The common local/CI check command now audits both staged blob sizes and live
tracked sizes. It rejects force-added generated/private artifact paths even when
Git ignore rules were bypassed. It does not install a hook or make an unlimited
promise about future contributors; run it before every commit. Hosted enforcement
also depends on a functioning CI account and applicable repository protection.

```bash
uv run --locked python tools/repository_budget.py --report output/_checks/source-budget.json
uv run --locked python tools/prune_render_cache.py
uv run --locked python tools/prune_render_cache.py --apply
```

The cleanup command defaults to a plan. An explicit application removes only
hash-unchanged, manifest-listed page PNGs from superseded renderer directories.
It preserves current and one prior snapshot, approved review snapshots, PDFs,
reports, releases, personal documents, sources and worktree-preservation archives.
Missing page rasters regenerate from their retained checked PDF when requested.
Never run it concurrently with a build. Never delete unique archives just to hit
a disk target, or rewrite/force-push Git history as routine cleanup.


## Legacy contact-sheet cleanup

Older renderers recorded overview filenames without hashes, and prior conservative
cleanup retained those sheets after pruning page rasters. The separate command
`tools/prune_legacy_contact_sheets.py --apply --authorize-legacy-overviews` requires
specific approval to discard obsolete diagnostic overviews. It verifies a current
matching Word/PDF, checks each listed sheet's path/format/dimensions, preserves
recorded manual-review images and changed known-hash files, and rechecks planning
hashes before removal. A retrospective hash is not presented as historical proof.
Nothing under source inputs, personal DOCX copies or current review PDFs is removed.
Normal builds continue to retain compact current evidence; they do not invoke
this legacy cleanup automatically. Preserve the compact recovery archive once,
not multiple worktree copies. Release binaries remain ignored Git assets.


## Default retention after a complete release bundle

`tools/release_bundle.py` now compacts the selected courses' verified render
caches automatically, but only after the entire final directory and ZIP exist.
It rechecks the exact released DOCX and current PDF identities under the render
lock. Changed sources, edited rasters, annotations and failed checks are retained
with an explicit warning; a cleanup failure does not discard the release.
Current PDFs, compact QA records, source documents, figure assets and personal
copies remain. Use `--keep-render-cache` for a continuing explicit visual review.
The local receipt is `output/_checks/latest-release-retention.json`.

This is not an unbounded promise about total disk use: compiling or visually
reviewing thousands of pages needs temporary space, and source originals and
unique personal copies must not be deleted to meet a quota. For non-exported
course variants, use the guarded compaction command after their review.

The common checker also gives each pytest invocation a fresh automatically
cleaned sandbox. It no longer walks the shared pytest-of-user directory used
by unrelated concurrent projects. This fixes the observed legacy cleanup-warning
noise without deleting another session's temporary files.
