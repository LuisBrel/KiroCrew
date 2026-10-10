# Database Migration, Backup and Recovery

## Canonical state

LifeOS stores canonical state in SQLite outside the distributable source tree. The database includes versioned objects, lineage edges, audit events, tombstones, derived full-text search and migration metadata.

## Migration discipline

Migrations are ordered, contiguous and checksummed. The current storage series is:

```text
1 — initial canonical schema initialization
2 — restoration integrity guard
3 — checksummed migration ledger
```

Before migration, LifeOS verifies:

- SQLite integrity;
- foreign-key integrity;
- storage-version consistency;
- contiguous ledger entries;
- immutable checksum matches for every previously applied migration;
- target validity;
- no downgrade request.

When existing state is being upgraded, a verified pre-migration backup can be created before mutation.

Each migration executes inside `BEGIN IMMEDIATE`. The storage version and migration ledger update in the same transaction. A failure before commit rolls back the complete migration rather than leaving a partially promoted version.

## Corruption and tampering detection

LifeOS rejects:

- edited historical migration checksums;
- unknown ledger versions;
- missing/non-contiguous ledger entries;
- a ledger ahead of the recorded storage version;
- unsupported migration targets;
- downgrade requests;
- corrupt SQLite sources;
- injected failure before migration commit.

These are exercised in deterministic and adversarial tests.

## Verified backup

`BackupManager.create()` uses SQLite’s backup API, writes to a temporary file, runs `PRAGMA integrity_check`, atomically replaces the destination and returns a SHA-256 digest.

Backup rotation can retain a bounded number of timestamped database backups.

## Restore

Restore is fail-closed:

1. Validate source SQLite integrity.
2. Optionally compare an expected SHA-256 digest.
3. Refuse an existing target unless overwrite was explicit.
4. Copy to a temporary restore path.
5. Recheck checksum and SQLite integrity.
6. Atomically replace the final target.

A corrupt source or checksum mismatch never produces a final restored database.

## Restore rehearsal

A rehearsal creates a backup, restores it into an isolated directory, opens it read-only, checks SQLite integrity and compares canonical object counts against the source snapshot. The live database is not replaced.

Migration and backup adversarial coverage includes:

- checksum corruption;
- unknown/missing/ahead ledger state;
- simulated power-loss rollback;
- corrupt database detection;
- successful restore rehearsal;
- corrupt backup rejection;
- checksum-mismatch rejection;
- existing-target overwrite rejection.

## Encrypted portable artifacts

Portable backups and JSONL exports can be wrapped using AES-256-GCM with scrypt key derivation. The envelope authenticates metadata, ciphertext, original size and original digest.

This protects portable copies, not the running SQLite database. Live sensitive deployment still requires a verified encrypted volume or a future tested encrypted-database backend.

## Recovery archive

The temporary source recovery archive is separate from personal runtime backups. It contains package-safe project files plus `MANIFEST.sha256`, excludes live databases/logs/credentials/caches, permits one top-level directory, rejects symlinks and path traversal, and is extracted into an isolated directory for manifest verification.

It is not the final LifeOS product ZIP.
