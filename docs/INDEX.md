# docs

Repository-level documents for kirocrew_apps. App-specific documents live in each
app's own folder. Dated records are in [`archive/`](archive/README.md).

## Live

| Document | What it is |
|---|---|
| SINGLE_VENTURE_MIGRATION.md (retired) | The single Venture package's migration and acceptance contract. |
| [TEAM_MODE_ROLLOUT.md](TEAM_MODE_ROLLOUT.md) | How the five specialist apps get the shared three-mode contract. |
| [shared-team-working-modes.md](shared-team-working-modes.md) | That contract (Teach me / Build with me / Execute and report); canonical input to `tools/prepare_team_modes.py`. |
| [github-public-skills.md](github-public-skills.md) | Where third-party and vendor-managed skills live, and how to add one. |
| [CONSOLIDATION_20261111.md](CONSOLIDATION_20261111.md) | Personal Crew mail/calendar/drive consolidation: what was broken, what changed, how each claim was verified, and what is still open ([mail write path](MAIL_WRITE_PATH.md), [travel gaps](TRAVEL_GAPS_20261111.md)). |
| [LOCAL_TEST_RUNS.md](LOCAL_TEST_RUNS.md) | How to run the app suites locally, with the last observed results. |
| [CLAUDE_ONLY_HARNESS_20261029.md](CLAUDE_ONLY_HARNESS_20261029.md) | Claude-only harness migration, Local Models policy repair, observed speeds, cleanup evidence, and rollback. |
| [research/EXPERIMENT_LAYERS.md](research/EXPERIMENT_LAYERS.md) | Model versus agent research guidance ([evidence](research/evidence/model-cycle-v1.json)). |
| [schemas/](schemas/README.md) | JSON Schemas: `session-folders.schema.json` (the contract `session_folders.py` enforces in code and `tests/test_session_folders.py` reads), plus `app-manifest.schema.json` and `agent.schema.json`, documentation of what the ten manifests and their agent files use, checked by hand. |

## Vendored KiroCrew Core text

Left exactly as Core wrote it (decision D-L1, enforced by `tests/test_cross_app.py`).
Links that only resolve inside Core are counted in each folder's `CORE_LINKS.md`.

- [kirocrew-app-kit/](kirocrew-app-kit/README.md): App Kit guides, manifest and API reference, examples, and the canonical [session-folders skill](kirocrew-app-kit/session-folders/SKILL.md) every app copies byte for byte.
- [kirocrew-specs/](kirocrew-specs/CORE_LINKS.md): platform specs (`app-kit-platform.md`, `desktop-app.md`, `mcp-apps.md`).
- [kirocrew-rfcs/](kirocrew-rfcs/CORE_LINKS.md): Core RFCs.

## Dated records

- [archive/](archive/README.md): dated records moved out of `docs/` on 2026-10-08.
- [consolidation/](consolidation/retirement/STATUS.md): the 2026-09-19 to 09-21 consolidation and repository-retirement records, kept at this path because code reads them (indexed from the archive).
