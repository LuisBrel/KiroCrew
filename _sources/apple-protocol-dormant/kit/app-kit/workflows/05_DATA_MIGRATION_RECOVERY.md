# Protect local data, migrate, and restore


**Load:** `persistence-migrations`, `media-capture`, `backup-restore`, `pdf-reporting`, `apple-security-review`.

1. Identify database schema version, media ownership, reference format, migration plan and backward/forward compatibility. UI types must not define backup or domain persistence contracts accidentally.
2. Establish fixtures from every supported prior schema, including missing files, Unicode names, corrupt references, large media, canceled writes and nearly full storage. Take a backup before mutation; never delete a production store to make a migration test pass.
3. Make import transactional: validate manifest/version/counts/hashes/size limits, stage media in a controlled directory, reject path traversal/absolute paths/symlinks/zip bombs, then commit atomically. Original data remains intact if any step fails.
4. Preserve stable job/photo IDs, explicit ordering, timestamps and captions. Store media as managed files with lifecycle/reconciliation rules. Do not rely on temporary picker URLs remaining readable after relaunch.
5. Export **restorable data**, not just a PDF. Document whether backup is encrypted. Explain user responsibility for the exported file and avoid unverified claims that every external backup is encrypted.
6. Restore into a new test installation, compare counts/order/captions/media hashes and regenerate an equivalent report. Test duplicate import policy, unsupported versions and partial failure without modifying the original dataset.
7. Separate irreversible delete from archive. Confirm intention and accurately describe what is removed locally versus exported copies or platform backups. Never use purchase loss to prevent export/deletion of owned data.
8. Run mutation/corruption tests and review actual exported pages. Approve migration only after reproducible recovery and performance testing on target hardware.

**Output:** schema ADR, migration fixtures/tests, threat cases, recovery checklist and evidence. **Stop:** unexplained data loss, silent record dropping or no verified restore path. Gates G022–G035; actual mapping in [registry](../docs/steering/REQUIREMENTS_MAP.md).
