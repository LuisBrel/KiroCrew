# Maintenance 1.2.2 — 2026-09-14 (follow-up)

- Fixed the Python style gate scope: `scripts/check_python_style.py` now skips `.venv`,
  `.pytest_cache`, `.mypy_cache`, `.ruff_cache` and `.local`, matching the sibling
  validators. It previously scanned the bootstrap venv's site-packages, so
  `make integration-check` failed on vendored files whenever the environment existed.
- Re-verified the full gate green on Python 3.13.14 / Xcode 26.6: `make integration-check`
  (171 pytest + 1 integration + 16 node + typecheck + lint + validate + 185 app-kit tests)
  and the Swift suites (57 tests: AppleProductCore 8, AppleProductUI 5, reference-backend 7,
  app-kit/starter/FieldBriefCore 37). In a sandboxed invoking session SwiftPM required
  `--disable-sandbox`; commands are unmodified for normal terminals.

# Maintenance 1.2.2 — 2026-09-07

- Verified the actual merged app-kit state rather than repeating the interrupted transfer.
- Fixed stale handoffs after changes to repository skill resources, nested rules and subagents.
- Bound contained instruction aliases to their target and bytes; unsafe/unreadable aliases fail.
- Extended credential exclusions to case variants and tracked all executable permission bits.
- Added focused regressions without changing the app-kit architecture or activating live agents.

# Maintenance 1.2.1 — 2026-09-07

- Confirmed the v2.2 integration already exists on main; no duplicate reimport.
- Corrected prerequisite reporting, stale task bindings and canonical source-review races.
- Migrated JSON Schema references to bounded local-only resolution without deprecated APIs.
- Replaced conflicting current/historical status tables with classified current requirements.
- Added negative regression tests; exact fresh-checkout results are in the completion receipt.

# Repair 1.1.0 — 2026-09-07

- Consolidated the canonical role/skill contract without retiring role or skill IDs.
- Rebuilt the local GUI and its authenticated, run-bound snapshot/action contract.
- Restricted the Python engine and live provider entry points to honest simulation.
- Repaired approvals, checkpoint recovery, budgets, file access and inactive installation.
- Added negative regression tests, real API/browser checks and native Apple verification.
- Repaired SwiftUI/reference application build defects and generated real test-plan IDs.
- Replaced prefilled component validation packages with one integrity-verified source archive.
- Kept app-kit adoption and external activation gated; preserved historical receipts.

Current evidence and remaining limitations: `../provenance/REPAIR_REVIEW_2026-09-07.md`.

## Historical changelog

# Changelog

## 1.0.0 — 2026-07-30

Initial public reference release. It includes the bounded orchestration control
plane, local API and dashboard, secure MCP gateway core, Apple project
generator, knowledge updater, deterministic evaluation laboratory, device
matrix runner, Apple domain/UI Swift packages, reference backend, Atlas project
definitions, layered policy, documentation, and deterministic packaging.
