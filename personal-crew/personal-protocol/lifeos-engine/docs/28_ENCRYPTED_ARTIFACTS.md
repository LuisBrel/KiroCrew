# Authenticated Encrypted Backups and Exports

## Purpose

LifeOS keeps canonical state in inspectable SQLite, while allowing user-created portable copies to be protected outside the active runtime. The encrypted-artifact layer covers:

- verified database backups;
- portable JSONL state exports;
- authenticated decryption;
- SQLite verification and atomic restore.

It does not encrypt the active database in place. Active-database encryption depends on the final deployment environment and key-management choice.

## Envelope

Version 1 uses:

```text
fixed LifeOS magic
→ bounded JSON metadata header
→ AES-256-GCM ciphertext
→ authentication tag
```

The key is derived with scrypt from a user-supplied passphrase and a random salt. The random nonce, KDF parameters, artifact kind, original size, original SHA-256 and creation time are authenticated. Unsupported KDF parameters are rejected before expensive derivation, preventing a hostile header from selecting unbounded work factors.

## Privacy boundary

- The passphrase is never written to canonical state.
- Dispatcher traces retain only argument names, not argument values.
- The CLI reads the passphrase from a named environment variable or a private TTY prompt; it never accepts a passphrase argument.
- Temporary plaintext backup/export files are held in a temporary directory and removed before return.
- Metadata records contain artifact paths and integrity data, not keys.

## Fail-closed behavior

Decryption fails without producing a target when:

- the passphrase is wrong;
- ciphertext, tag or authenticated metadata was modified;
- the envelope version/algorithm/KDF is unsupported;
- the original size or checksum does not match;
- a database fails SQLite integrity;
- the artifact kind is wrong;
- an output exists and overwrite was not explicitly permitted.

## CLI

```bash
export LIFEOS_PASSPHRASE='use a strong deployment-specific secret'
lifeos secure backup /secure/location/lifeos.db.enc
lifeos secure restore /secure/location/lifeos.db.enc /new/location/lifeos.db
lifeos secure export /secure/location/lifeos.jsonl.enc
lifeos secure decrypt-export /secure/location/lifeos.jsonl.enc /new/location/lifeos.jsonl
unset LIFEOS_PASSPHRASE
```

For automation, use a deployment-owned secret manager to inject a short-lived environment variable. Do not place the passphrase in source files, configuration catalogs, shell history, or agent prompts.

## Recovery discipline

- Encrypted artifacts still require redundant copies and periodic test restores; encryption is not backup replication.
- A valid old artifact may contain obsolete or subsequently erased state. Restore is therefore explicit, goes to an explicit target, and should be followed by inspection/migration rather than silent replacement.
- Active SQLite files, swap, crash dumps, shell environments and decrypted exports need deployment-specific controls such as operating-system disk encryption and a credential store.
- Losing the passphrase makes the artifact unrecoverable; LifeOS has no recovery key or escrow.

## Limits

- This layer protects portable copies, not a running process, compromised host, unlocked session, or active database.
- Python cannot guarantee immediate zeroization of immutable passphrase/key objects.
- The first release has no key escrow, hardware-backed key storage, multi-user key hierarchy, or passphrase recovery.
- A deployment security review must select how the active database, backups and secrets are protected on the target operating system.

## Validation

Primary coverage:

- `runtime/encryption.py`
- `schemas/encrypted_artifact.schema.json`
- `tests/test_encrypted_artifacts.py`
- encrypted-artifact adversarial evaluations
