# File and responsibility map

## Entry points

| File | Responsibility |
|---|---|
| `app.json` | External App Kit identity, current version, declarations, hook paths, UI entry |
| `backend/hooks.py` | Gateway route/startup/shutdown hooks; code-independent data-home selection |
| `backend/server.py` | Authenticated loopback standalone server; static-file allowlist |
| `ui/index.mjs` | Host React wrapper, stable mount, host SDK transport and optional native ChatPanel |
| `ui/standalone.mjs` | Local bearer session and bounded HTTP transport, no automatic write retries |
| `ui/index.html` | Standalone HTML entry, not a double-clickable offline prototype |
| `ui/app.mjs` | Main UI state, views, forms, local draft lifecycle, focus and dialogs |
| `ui/extensions.mjs` | Practice, source-document, recovery and expanded improvement UI |
| `setup/session-folders.json` | KiroCrew sidebar folders an installer may create: `Research Studio`, its Conductor and one folder per role |
| `ui/presentation.mjs` | Glyphs, overview, navigation metadata, dates/statuses, safe reading and preferences |
| `ui/studio.css` | Namespaced responsive design and theme tokens |

## Controller and research core

| Module | Ownership |
|---|---|
| `api.py` | Route table, authenticated-operator requirement, Runtime, request/response bounds |
| `engine.py` | Typed command dispatch and domain mutation validation |
| `store.py`, `lock.py`, `common.py` | SQLite schema/transactions, instance exclusion, IDs/revisions/receipts and utilities |
| `admission.py`, `planning.py`, `jobs.py` | Shared start/resume checks, exact run approvals, launch/control/recovery |
| `providers.py`, `context.py` | Narrow loopback host model bridge, fixed-origin Crossref search, bounded context |
| `native.py` | Additive exact workspace/folder/session binding and role preflight |
| `campaign.py` | Bounded approved-inventory investigation, stalling and synthesis reservation |
| `execution.py` | Fixed workers and reviewed Docker execution contract |
| `learning.py` | Prerequisite graph, fixed exercises, assistance/outcomes and heuristic review |
| `documents.py`, `evidence.py` | Local text/PDF extraction, source/passage/support/screening provenance |
| `evaluation.py`, `improvement.py` | Fixed evaluation contract, repeated comparisons, scoped prompt/trial/rollback |
| `exports.py`, `importing.py` | Project/manuscript exports and inert historical import/adoption |
| `lifecycle.py`, `backup_crypto.py` | Archival/retention/erasure recovery and optional encrypted backups |
| `transport.py` | Bounded summaries and focused records for the client |

## Shipped materials

`agents/`: eight restricted profiles: seven controller roles, each carrying the research skills it uses as resources, and `research-studio-conductor`, the chat conductor that carries every app skill. `skills/`: twelve original skill guides. `curriculum/`: twelve project checkpoints and 24 modules. `method-packs/`: six methodological procedures. `policies/authority-contract.json`: machine-readable authority statement, not a host security-policy replacement. `workflows/one_step.py`: constrained host workflow source. `examples/`: fixed studies, pinned Iris data/provenance, learning guide and reproducibility materials. `research/`: dated 30-project design catalog, not installed integrations.

## Tools and verification

`tools/install.py`: preview by default; install/enable only with explicit flags. `doctor.py`: package/checksum/runtime diagnostics. `data.py`: stopped-controller backup/restore and recovery; use --help. `sampling_worker.py`, `iris_worker.py`: fixed actual computation. `document_worker.py`: bounded extraction subprocess. `example_iris.py`: isolated capstone preview/execute. `reproduce.py`: fixed-export verification. `validate.py`: tests, syntax and source fingerprint, reports outside code. `tutorial_doc.py`: regenerates or checks the reference half of docs/TUTORIAL.md from `TUTORIAL` in `ui/presentation.mjs`. `release.py`: deliberate checksum refresh and deterministic archive. `capture_ui.py`: isolated actual-UI screenshot capture via a disclosed HTTP test bridge.

`tests/` is executable evidence, including three GUI test files. `reports/validation.json` is the current measured outcome. `reports/history/0.3.0/` is historical only. `screenshots/` contains actual current UI captures. `docs/GUI_GALLERY.html` displays them offline. `SHA256SUMS.json` covers every packaged content file except itself; it verifies integrity, not publisher identity.

Root `AGENTS.md`, `AI_HANDOFF.md`, `HANDOFF.json`, `START_HERE.md` and the documentation index are the continuation route. No user database or credentials belong anywhere in this folder.
