# Persistence Architecture

## Decision

Canonical LifeOS state uses **local-first SQLite** plus portable JSON/JSONL exports. Model/provider state is never the only copy of personal data.

## Why

- one self-contained transactional database is appropriate for a single-user local application;
- structured indexes and foreign-key relations support provenance, lineage, permissions, and deletion;
- JSON payloads retain schema flexibility while top-level columns support deterministic filtering;
- the database can be backed up atomically and exported to open text formats;
- search indexes are derived and rebuildable, never authoritative.

## Storage layers

1. `objects` — canonical schema-validated JSON objects with collection/type, version, sensitivity, timestamps, and tombstone state.
2. `edges` — typed object relationships/derivation links.
3. `audit_log` — append-oriented event metadata for canonical writes and policy decisions.
4. `schema_meta` — database/application schema versions.
5. derived indexes/search — disposable and rebuildable.

## Invariants

- Every canonical write is transactional.
- Canonical object IDs are globally unique.
- Updates increment object version.
- Deletes default to tombstones plus lineage invalidation; a purge workflow can physically remove payloads when policy requires it.
- Derived indexes cannot resurrect tombstoned/purged data.
- Sensitivity is persisted outside the JSON payload for permission-aware filtering.
- Search returns only records allowed by the caller's sensitivity/domain permission.
- Export excludes secrets/credentials and records format/schema versions.
- Backup is verified by reopening and integrity checking before it is considered valid.
- Migrations are ordered and never silently downgrade.

## Recovery

Recovery order:
1. stop writes;
2. verify current DB with SQLite integrity checks;
3. restore last verified backup if needed;
4. replay portable journal/export deltas if available;
5. rebuild derived indexes;
6. run referential/lineage/schema validation;
7. only then return to service.

SQLite salvage/recovery tools are a last resort. Recovered content is considered suspect until revalidated.
