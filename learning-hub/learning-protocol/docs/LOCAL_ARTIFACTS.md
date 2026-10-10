# Local artifact ownership — user preference and enforced export policy

The user's standing preference is a clean Desktop and repository-owned outputs.
Keep files for a project inside that project's repository and, in this monorepo,
inside the owning component. Never use Desktop, Documents, Downloads or an
unrelated checkout as an assistant-created export/staging/screenshot directory
unless the user explicitly asks for that destination. A prior one-off Desktop
handoff is not continuing permission to repeat it.

## Learning Protocol layout

- `output/<course>/Study_Guide.docx`: generated canonical course document.
- `output/<course>/assets/`: manifests, checked renders, source-bound records.
- `output/exports/`: versioned final exports and optional complete HTML editions.
- `output/exports/releases/`: relocated, previously delivered release files.
- `output/exports/archive/`: retained older exports and historical personal copies.
- `output/_cleanup/`: local relocation receipts, file hashes and recovery records.
- `output/_retired_worktrees/`: verified local preservation archives from retirement.
- `output/_<task>/`: local staging, logs, snapshots and temporary working files.

These output paths are ignored by Git. Commit generator code and review reports;
upload only reviewed, authorized release assets. Keeping a file inside the
repository directory does not mean automatically putting private data in Git.
Do not replace a personal guide with saved checkmarks or annotations.

System-managed caches and short-lived, automatically cleaned test/browser
sandboxes are not deliverables. Do not move system caches or modify unrelated
applications to enforce this convention. A user's browser Save dialog remains
under the user's control; the assistant must not silently redirect it.

## Export commands

From `learning-protocol/`, this uses a fresh timestamped directory automatically:

```bash
uv run --locked python tools/export_guides.py
```

Or name a version explicitly (relative to the Learning Protocol root, not CWD):

```bash
uv run --locked python tools/export_guides.py output/exports/my-review
```

The optional `--allow-external-output` flag is only for a destination that the user
specifically requested. Do not add the flag merely to bypass the normal boundary.
The canonical exporter and compatibility ZIP exporter both enforce this policy.
Symlink escapes and existing output/archive collisions are rejected.

## Desktop cleanup completed 2026-09-07

Twelve explicitly inventoried exports (five folders and seven ZIP files),
containing 44 files and 97,169,276 bytes, were moved into the local layout above.
Every file's checksum and every empty directory were preserved. No unique files,
annotations or saved progress were deleted. No unrelated Desktop item moved.
The original Desktop locations no longer contain these exports.

The cleanup tool defaults to a plan. It permits only selected Learning Protocol
artifacts directly on the Desktop, refuses repositories, symlinks, collisions,
changed sources and cross-volume moves, and verifies all bytes after relocation.
No source documents or local archival copies were uploaded by the cleanup.
Exact original/destination paths and hashes are in the ignored cleanup receipts.

## Prevent growth, not just Desktop clutter

Repository-local placement does not mean unlimited retention or Git tracking. Follow `STORAGE_BUDGET.md`: validate staged sizes before committing and prune only verified obsolete render rasters. Source originals, personal copies and unique preserved archives require a separate retention decision.
