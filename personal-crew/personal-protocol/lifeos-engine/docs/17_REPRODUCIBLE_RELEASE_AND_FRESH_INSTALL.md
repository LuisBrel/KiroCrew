# Reproducible Release and Fresh-Install Boundary

## Current boundary

LifeOS is still under active construction. Release tooling prepares and verifies a package-safe folder but does **not** create the final ZIP.

## Package inventory

The inventory is deterministic and records each approved file's relative path, byte count, and SHA-256 digest. The aggregate digest is calculated over the sorted inventory.

Excluded from a distributable package:

- live SQLite databases;
- exports and backups;
- caches and bytecode;
- prior archives;
- `.env` files, private keys, credentials, and detected token-shaped values;
- source-control internals;
- temporary iteration markers.

## Fresh-install checks

A package candidate must:

1. parse every JSON configuration/schema/policy document;
2. compile runtime and tool Python sources;
3. import the core runtime modules;
4. initialize a clean SQLite instance and pass `PRAGMA integrity_check`;
5. reproduce an exact package-tree inventory in a temporary staging directory.

## Operational limitation

Plain SQLite provides transactional integrity and can be protected with operating-system access controls, but it is not encrypted at rest by default. Production deployment of sensitive Luis-B data therefore requires either an encrypted storage layer or a documented encrypted-volume strategy before real private data is ingested.

## Command

```bash
python tools/lifeos_release_preflight.py --output reports/release_preflight.json
```

Optional package-safe folder staging:

```bash
python tools/lifeos_release_preflight.py --stage /tmp/lifeos-package
```

Neither command creates an archive.
