# agent-core

Shared agent runtime, extracted from the retired monolithic agent (2026-08-12).
Since 2026-10-01 it lives in the Personal Crew app (`personal-crew/lib/agent-core`),
moved byte for byte from the agents repository's `tools/agent-core`; that copy is
gone, so no app needs an agents checkout.

## Contents

- `core/` — config, credentials, LLM client, tool registry, executor, approvals,
  audit, policy, runtime paths, bounded PDF extraction, the SQLite helper and its
  forward-only `db/migrations/`, and managed mail sending
  (`mail_provider.py`, `mail_provider_adapter.py`). Imports resolve as `from core.X`.
- `quarantine/` — injection detection + content safety (SI-1). Layers on the
  `sloplib` detection core: `quarantine/heuristics.py` is a **re-export shim**
  over `../sloplib/sloplib/heuristics.py` (single canonical source — add new
  detectors only in sloplib).
- `stack.py` — opens the shared approval/audit database (migrations + owner seed).

Removed on 2026-10-01 because nothing that still runs imported them (Git history in
the agents repository keeps them): the MCP stdio dispatcher (`core/server.py`), the
MCP compatibility facades (`core/facades.py`), the capability gateway, the research
artifact CLI and its stores (`research_artifacts.py`, `research_cli.py`,
`retirement_store.py`, `json_state.py`). Eight more modules of the retired
monolith had been removed the same day in an earlier pass.

## Who uses it

- `skills/briefing` (run_brief, render_brief_artifact, arxiv_triage and the
  engine) through `skills/briefing/scripts/app_paths.py`, which puts this
  directory and `../sloplib` on `sys.path`.
- learning-hub's PDF intake (`core.document_extraction` → `core.bounded_process`):
  point `LEARNING_PROTOCOL_AGENT_CORE` at this directory.
- Managed mail sending (`core/mail_provider_adapter.py`), which loads its providers
  only from the installed app's `skills/`. It is not registered by any host yet.

## Config and credentials

`core.config.Settings` reads the process environment and `./.env` (the working
directory) for non-secret settings. Credentials come from the environment, then the
macOS Keychain (service `STUDIO_CREDENTIALS`, one item per key), through
`core.credentials` only:

```sh
security add-generic-password -U -s STUDIO_CREDENTIALS -a MODEL_API_KEY -w
```

No credentials file is read. The former plaintext fallback
`~/Desktop/STUDIO_CREDENTIALS/credentials.env` is ignored even when it exists, and
`cred_require(key)` fails with a message naming the key. Secrets never enter logs or
LLM context (SI-6). Default `send_mode` is `dry`; `live` requires explicit sign-off.

## Runtime state

Generated data lives outside the source tree, under `AGENTS_RUNTIME_ROOT` (default
`~/Library/Application Support/AgentsRuntime` on macOS; see `core/runtime_paths.py`).
The location did not change with the move. `core.db.apply_migrations` runs
forward-only SQL from `db/migrations/`.

## Tests

```sh
cd lib/agent-core
python3 -m pip install -r requirements.txt -r requirements-test.txt
PYTHONPATH=.:../sloplib python3 -B -m pytest tests -q
```

`test_bounded_process.py` and `test_document_extraction.py` need Linux or macOS
(`resource`, a real PDF stack); the Keychain cases need macOS.
