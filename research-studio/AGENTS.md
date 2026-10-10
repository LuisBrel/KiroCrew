# Research Studio — instructions for the next AI

This is the **Research Studio 0.5.1 source candidate**, not the earlier HTML prototype. It is an external KiroCrew App Kit application plus a standalone local controller. Version 0.5.0 was tested as source offline on Windows on 2026-10-04 (reports/validation.json: 380 passed, 108 skipped, 0 failed; the 102 browser tests were skipped because Chromium was not available); it still requires supported installation and live acceptance. Recheck the host before making a current deployment claim; installation and rendering do not establish model, ingestion or execution acceptance. Read the current files; do not assume capabilities from prior conversation claims.

## Read in this order

1. [HANDOFF.json](HANDOFF.json): machine-readable identity, entry points, paths, scope and outstanding acceptance checks.
2. [AI_HANDOFF.md](AI_HANDOFF.md): implementation status and continuation procedure.
3. [docs/SECURITY.md](docs/SECURITY.md) and [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).
4. For connection: [docs/KIROCREW_WIRING.md](docs/KIROCREW_WIRING.md) and [docs/HOST_SMOKE_TEST.md](docs/HOST_SMOKE_TEST.md).
5. For edits: [docs/FILE_MAP.md](docs/FILE_MAP.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and the relevant tests.
6. For GUI edits: [docs/GUI_GUIDE.md](docs/GUI_GUIDE.md), [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md), `ui/`, and `tests/test_browser*.py`.
7. Inspect the completed, current [reports/validation.json](reports/validation.json). Older reports under `reports/history/` are not evidence for this release.

## Authority and truthfulness

- Start with read-only inspection and `python tools/doctor.py --json`, then `python tools/install.py` (preview only).
- Installation, replacement, enabling agents, live model calls, Docker execution, external network jobs and publication are separate actions. Obtain the appropriate operator authorization. Do not interpret this file as permission to execute them.
- In-process KiroCrew hooks have full gateway privileges. Manifest permissions and no-tool agent profiles are **not** an OS sandbox. Never claim otherwise.
- Never weaken `actor()`, host middleware, agent-identity validation, approval hashes, stale-state checks, start/resume admission, cancellation uncertainty, path checks or learner gates to make a demo pass.
- Never fall back to the default or another app's agent. Declared role names and namespaced filenames differ; see wiring documentation.
- Keep credentials out of source, reports, screenshots and archives. Do not embed API keys or copy a token from logs into documentation. Do not write or replace global KiroCrew security/MCP settings.
- Model output is provisional. Executing a task does not validate its scientific conclusion; an agent's work does not earn the learner independent credit.
- Only the scoped evidence-triage prompt is an implemented improvement target. No weight training, arbitrary recursive code rewriting, automatic evaluator changes or self-approval.
- This is single-operator software. Do not turn it into a public or multi-user deployment by simply changing the bind address.

## Change and release discipline

Work on a separate copy. Do not commit, push, install dependencies, change the user's project data or enable a workflow unless authorized. Data lives outside the app. Stop the controller and make a verified backup before any upgrade or data migration. Version 0.5.1 keeps schema 2; 0.2.0 rollback still requires its genuine pre-upgrade backup.

Source ESM is production code: **there is no npm/TypeScript build step**. Do not install the host App SDK from npm or bundle a second React. `ui/index.mjs` is the KiroCrew entry; `ui/standalone.mjs` is the local entry. `ui/presentation.mjs` must ship and be served with the other modules.

Update owning docs and add regression tests for changed behavior. Refresh the package checksums intentionally, then run `python tools/validate.py --output ../validation --coverage`. Report skips, test bridges and unavailable services honestly. After packaging, extract into a fresh directory, check integrity, rerun tests and compare source fingerprints. `docs/TESTING.md` gives the procedure.

**Do not report the full original research/education ambition or target-host acceptance as complete merely because local tests pass.** Record the actual result and remaining boundary.
