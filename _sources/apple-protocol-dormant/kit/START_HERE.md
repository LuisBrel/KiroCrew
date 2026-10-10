# Start here — integrated Apple Protocol

Read `AGENTS.md` and `agent-system/CORE_CONTRACT.md`. The integrated capability
module is explained in `app-kit/PROTOCOL_ADAPTER.md`; it is not another active team.

Create and activate a Python virtual environment, then run `make bootstrap` and
`make integration-check`. On a Mac, also run `make swift-test app-kit-core-test`
and the documented native targets with a selected XcodeGen and simulator.

For a real app, explicitly select its repo, role, product profile, ownership scope
and criteria through `scripts/prepare_task.py`. A new app uses reviewed generator
scaffolding or the labeled starter; existing source/instructions are preserved.
Only the parent `.agents/skills` exposes the 34 entry skills. The 97 old cards are
references. Generated `.codex`, Claude and Cursor adapters defer to the same core.

The local dashboard is available through `make dashboard` after initializing or
creating a demo workspace. It distinguishes the integrated source library from
live execution and app-release evidence. Never treat a simulated run as an app.

Current source reviews and integration verification are recorded in parent
`provenance/`. The original archives and old receipts are not rewritten to imply
current success. Customer app release checks remain unresolved until real candidate
and owner evidence are supplied; importing this workspace cannot satisfy them.

## Readiness is now explicit

Run `make doctor` for required core prerequisites. For native work run
`python scripts/doctor.py --profile native --xcodegen /path/to/xcodegen`.
Doctor is read-only by default and fails when required prerequisites are missing.
It does not silently install tools, write historical receipts, or approve a build.

Verify a prepared task using `scripts/verify_task.py --repo /path/to/App
--packet /path/to/task.json` immediately before handing it to a coding client.
See [task handoff integrity](docs/operations/HANDOFF_INTEGRITY.md).
