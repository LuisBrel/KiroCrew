# lib — shared libraries

Moved here byte for byte on 2026-10-01 from the agents repository's `tools/`, so
no app needs an agents checkout. This is their only home; do not copy them into
another app or back into the agents repository.

| Folder | What | Used by |
|---|---|---|
| `agent-core/` | Shared agent runtime: config, credentials, LLM client, tool registry, executor and approvals, audit, policy, quarantine, bounded PDF extraction, managed mail sending | `skills/briefing` (via `scripts/app_paths.py`); learning-hub PDF intake (`LEARNING_PROTOCOL_AGENT_CORE`); managed mail sending |
| `sloplib/` | Dependency-free security primitives: URL, subprocess and media guards, sanitizer, injection heuristics | `agent-core/quarantine`; `skills/briefing` |
| `source_verification/` | Canonical source-verification helper | its generated copies, kept current by `sync_source_verification.py` |

`sync_source_verification.py` checks (`--check`) or refreshes the generated copies in
`skills/briefing` and `skills/date-planner`; pass `--extra <path>` for the copy in
software-engineering-control's `skills/documentation/scripts/_shared/` (that app's
owner refreshes it; it moved there from the agents repository in round 13).

Each library keeps its own tests: see `agent-core/README.md`,
`sloplib/README.md` and `source_verification/tests/`.
