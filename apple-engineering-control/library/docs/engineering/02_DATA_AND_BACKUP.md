# Durable data, migrations and backup
## Data model
`Job`: UUID, title, optional client/site, business date, created/updated dates, archived flag, revision, ordered observations. `Observation`: UUID, title/note, state, ordered photo references. `PhotoAsset`: UUID, relative filename, user phase (before/work/after), optional caption, media metadata. Display numbering is derived from array order and never used as identity. Keep imported asset capture metadata separate from user-entered job dates.

## Write protocol
Copy incoming media into a bounded staging directory; validate type and dimensions; generate a thumbnail; finalize an app-owned relative filename; persist its reference in one repository command. If the DB save fails, retain a recoverable staged asset or clean only known unreferenced staging files. Keep a repair journal to reconcile crash interruptions. Never point a stored record to a temporary picker URL that can disappear.

Explicitly save before reporting success. On failure, show the user what remains unsaved. Background termination, protected-data unavailability and disk-full scenarios are ordinary test cases. Do not use `try?` on critical saves. Do not switch to an empty in-memory store after a persistent-store error.

## Schema policy
Define VersionedSchema and SchemaMigrationPlan before the first public release (A30, A31). Store migrations with fixtures from every previously shipped version. Back up before migration; make migration transactional and retry-safe. Test old → new, missing assets, interrupted migration and insufficient storage. Rollback is a compatible app/recovery plan, not a blind downgrade of data schema.

## Backup format design
Use a user-exported `.fieldbrief` package/archive: `manifest.json`, `jobs.json`, `assets/<opaque UUID>.<approved extension>`, optional preview. Manifest contains format/schema versions, counts, original relative paths, byte lengths and SHA-256 hashes. It is an integrity check, NOT proof against deliberate tampering or a certified signature. No absolute device paths or secrets.

Before import: enforce a supported version, per-file and total uncompressed limits, entry count/depth limits, supported content types, duplicate name rejection and case/Unicode collision handling. Reject absolute paths, `..`, symlinks/hardlinks, encoded separator tricks and destinations outside a newly created staging root. The portable `ArchivePath` helper handles lexical checks only; it is not a full safe extractor. Inspect symlinks and canonical containment using platform file APIs at extraction time. Reject compression bombs before allocation.

Validate every hash, decode records, validate asset references, preview counts and only then apply. Import as a new copy by default with a defined UUID remap; never overwrite unrelated jobs on ID collision. Keep the previous store intact until commit. One-click replace-all import is not V1.

## Recovery UX and tests
Show last user export time, not “backup guaranteed.” Explain uninstall/device loss risk and OS backup limitations. Provide export all, restore, export one job and delete with confirmation. Pro status cannot block data retrieval. Verify round trips after reinstall on a second device, zero/corrupt/missing media, stale duplicate backups and cancelled Files dialogs. Backend sync later is not itself a backup.
