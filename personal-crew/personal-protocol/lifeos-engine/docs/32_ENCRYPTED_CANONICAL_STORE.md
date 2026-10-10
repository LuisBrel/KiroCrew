# Authenticated Encrypted Canonical Store

## Purpose

LifeOS can run its canonical SQLite state through `EncryptedLifeStore`, a local,
single-process backend that keeps SQLite in process memory and writes only an
authenticated encrypted snapshot to the runtime-state directory.

This closes the earlier gap where backups and exports were encrypted but the
live database could still be a plaintext SQLite file.

## Storage path

```text
LifeOS services
  → in-memory SQLite transaction
  → serialize committed database
  → AES-256-GCM authenticated envelope
  → fsync temporary file
  → atomic replacement
  → fsync parent directory
```

The durable file does not contain a SQLite header, WAL file, shared-memory
file, raw journal text, or ordinary canonical plaintext. Temporary SQLite
storage is configured for memory.

## Cryptographic envelope

The encrypted snapshot uses:

- AES-256-GCM authenticated encryption;
- a random per-database salt;
- scrypt passphrase derivation with bounded parameters;
- a random nonce for each durable generation;
- authenticated metadata including format, generation, creation time, KDF
  parameters, plaintext size, and plaintext digest;
- strict format and size limits before decryption.

A wrong passphrase, modified ciphertext, malformed header, unsupported format,
or hostile KDF parameters fail closed.

## Durability semantics

A public write does not report success until the new encrypted snapshot has
been authenticated, flushed, and atomically installed. If persistence fails
before the atomic replacement, LifeOS reloads the last durable snapshot and
raises an error.

The atomic replacement is the irreversible commit point. There is no
post-replacement failure-injection hook that could report a successful durable
commit as a failed operation.

## Process and concurrency boundary

The backend is intentionally local and single-process:

- one non-blocking exclusive lock protects the encrypted file;
- a second writer fails closed;
- the Control Center receives a non-persistent, query-only reader snapshot;
- command writes are serialized by the Control Center command lock;
- no network database protocol is exposed.

This is not a multi-user or distributed database design.

## Backup, migration, and recovery

`EncryptedLifeStore` supports:

- authenticated encrypted snapshot backup;
- snapshot verification by decryption plus SQLite integrity checks;
- restore rehearsal into a temporary encrypted store;
- encrypted pre-migration backups;
- migration-ledger validation and transactional migration execution;
- encrypted portable backup/export artifacts without plaintext temporary
  database files.

Sensitive markers are tested to remain absent from the encrypted canonical
file and encrypted portable artifacts.

## Secret handling

The CLI accepts only the *name* of an environment variable containing the
database passphrase, or a private interactive prompt. Passphrase values are not
accepted as CLI arguments. The caller's passphrase is not retained; the derived
key is kept only in process memory and overwritten on close on a best-effort
basis.

## Activation

The encrypted backend is explicit:

```bash
export LIFEOS_DB_PASSPHRASE='deployment-owned secret'
lifeos \
  --storage-backend encrypted_memory \
  --db-passphrase-env LIFEOS_DB_PASSPHRASE \
  status
unset LIFEOS_DB_PASSPHRASE
```

Production ingestion of private Luis-B information should use this backend or
another independently verified encrypted-at-rest deployment.

## Current limitations

- The design is single-process.
- The encryption key exists in process memory while the store is open.
- It does not protect a compromised running process or unlocked user account.
- OS swap, crash-dump, endpoint-security, and full-device threats remain
  deployment responsibilities.
- The source distribution does not provision a system keychain, hardware key,
  or remote key-management service.
