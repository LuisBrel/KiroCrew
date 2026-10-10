# Integrated upgrades

Upgrade Apple Protocol through a reviewed Git change and the combined
`make integration-check` gate. Compare parent canonical registries and the import
custody manifest. Do not use the historical standalone v2/v2.1 delivery-manifest
migration tool to detach this module or rewrite host-app source. The procedure
below is retained for standalone archives with their actual original manifests.
In the KiroCrew app package, upgrade by editing `_sources/apple-protocol-dormant/` and re-running the
app's `tools/import_apple_protocol.py`, then `python3 tests/verify_package.py`.
This package ships no v2.0.0/v2.1.0 baseline manifests (`migration/v*-SHA256SUMS.txt`),
so `scripts/upgrade_report.py` exits 3 and says so. Restoring them from the upstream
release is an owner network step.

## Historical standalone migration procedure

# Workflow 15 — migrate v2/v2.1 without losing project work

1. Stop concurrent edits, retain a separate backup and extract the new kit into a different directory. Verify checksums; never unzip over a customized app.
2. From the new kit run `python3 scripts/upgrade_report.py --old-kit "/absolute/path/to/OldKit"`. An attached kit's old root is the app's `.apple-kit` folder. The command is read-only.
3. The report reads the old PACKAGE.json version and selects the actual v2.0.0 or v2.1.0 delivery manifest. For missing metadata it defaults to v2.0.0 for backward compatibility; verify this assumption. Use `--baseline-version 2.1.0` only after confirming origin. Unknown versions require deliberate review, not guessed overwrites.
4. Review `replace_unmodified_v2_file` (legacy label covering either supported baseline), `add`, `already_current`, `retire_after_review`, and conflicts. Local deletions are changes. Preserve owner decisions, identifiers, source, client settings, captures, task state and Git history.
5. Apply only reviewed file changes on a branch. Merge registry/steering changes deliberately. Regenerate catalogs and design tokens; run checks plus native tests on the actual selected app.
6. Changed sources invalidate old task/visual receipts. Retain them as history, do not relabel them as new proof. Do not auto-approve source baselines or release checks.
7. Recheck client skill discovery and companion routing. New frontend expectations govern new tasks, not a claim that existing screens have already passed them.

A manifest comparison prevents accidental overwrites; it is not download authentication. No automatic merge, delete, install or publish is provided.
