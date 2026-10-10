# Learning recovery rehearsal

Owner-only expanded recovery includes an explicit file plan, SHA256/size manifest, current Learning source and selected course originals, guides, registered media, six consistent StateStore snapshots, publication receipts, six member-memory ZIPs and six course-bound transcript exports. No credentials or global Knowledge database are included.

Required acceptance procedure: restore only into a previously absent sandbox, verify every payload hash, read all six restored StateStore current objects, and require quick_check to return ok for each extracted private member SQLite database. The 2026-09-14 rehearsal completed successfully: all 2,612 payload hashes matched, all 71 registered source files matched their archived mappings, all six restored StateStore snapshots loaded, and all six private member SQLite checks returned ok. Native ZIP internal manifest hashes and owner identities were also checked. No live paths were overwritten. This does not activate host memory or restore over any live path. Native member ZIP activation must use the supported KiroCrew startup restore workflow; provider-internal resumable ACP state is not included.

Snapshots of different systems are separately consistent, not one global transaction. Media remains candidate until the stated review is complete. Model weights, software environments and machine binaries must be installed separately. Local backup and rehearsal do not provide off-device redundancy.

The selected private plan and final receipt are retained under the owned session output/recovery directory. The receipt supplies exact archive path/hash, coverage/gaps and restored sandbox path. Do not upload the private recovery bundle to Git.

## Completed local recovery bundle

- Canonical private archive: `output/backups/learning-expanded-20260914-8886ef19.zip`
- SHA256: `8886ef19e6fc55aebb28e69cc7262fa7737821d75d6fffcc9d5dadc73af0eeca`
- Size: 459,486,188 bytes; 2,612 files.
- Canonical receipt: `output/backups/learning-expanded-20260914-8886ef19-receipt.json`
- Sandbox: owned session `learning-finish-82e0d769d4/repo/learning-protocol/output/recovery/restored-sandbox`.
- The source-ID mapping in `state/registered-source-map.json` binds all 71 registered records to restored archive files. It includes German’s 14 large-contract parts.

Source, native memory and transcript snapshots were captured at different instants; this is not a simultaneous whole-system transaction. The private member snapshots precede the final curriculum-source registration. The archive preserves source bytes captured before this final receipt documentation update; its recorded hashes identify exactly what was restored.
