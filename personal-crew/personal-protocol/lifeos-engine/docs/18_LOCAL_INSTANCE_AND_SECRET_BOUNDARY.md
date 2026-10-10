# Local Instance and Secret Boundary

## Source package versus runtime state

The distributable LifeOS folder contains code, schemas, policies, prompts, documentation, and empty examples. A real user's canonical state belongs in a separate runtime directory.

Default layout:

```text
LifeOS package/                     code and immutable resources
~/.local/share/lifeos/             user-controlled runtime state
├── config/instance.json           non-secret instance metadata
├── state/lifeos.db                canonical personal state
├── backups/                       verified backups
├── agents/exports/                governed agent outputs only
└── logs/                          operational logs
```

Set `LIFEOS_HOME` or pass `--state-root` to choose another location.

## Secret handling

LifeOS configuration stores **secret references**, such as `OPENAI_API_KEY`, rather than literal credentials. The runtime resolves the value from the environment or a future external secret-store adapter. Secret values must never enter Luis-B, journal memory, traces, exports, package inventories, or prompts.

## Bootstrap

```bash
python tools/lifeos_instance.py init
python tools/lifeos_instance.py doctor
```

Initialization is idempotent. On POSIX systems, the runtime root is restricted to mode `0700` and instance metadata to `0600` where the filesystem supports those modes.

## Encryption limitation

The current SQLite foundation is not encrypted by itself. Until encrypted-at-rest storage is configured, the system should be treated as a development/runtime foundation and should not ingest highly sensitive production data on an untrusted device.
