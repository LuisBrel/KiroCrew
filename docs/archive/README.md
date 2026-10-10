# Archive — dated records

Records kept as history, not current instructions. Each was true on its date;
the current state is in the repository [README](../../README.md), [AGENTS.md](../../AGENTS.md)
and the live documents indexed in [`../INDEX.md`](../INDEX.md). Moved here on
2026-10-08 (round 2); text unchanged except a one-line archive note and
relative links rewritten for this folder.

| Record | Date | What it records |
|---|---|---|
| [DRAFT_RECONCILIATION_20260918.md](DRAFT_RECONCILIATION_20260918.md) | 2026-09-18 | Disposition of the old draft structures; read it before reviving any of them (AGENTS.md rule). Its three-app topology is superseded by the single Venture package. |
| [BRANCH_AND_ACCEPTANCE_AUDIT_20260918.md](BRANCH_AND_ACCEPTANCE_AUDIT_20260918.md) | 2026-09-18 | Branch and acceptance audit of the three repositories of that time. |
| [VENTURE_OPERATING_STATUS.md](VENTURE_OPERATING_STATUS.md) | 2026-09-19 | Pre-consolidation split-package Venture state; superseded 2026-09-21. |
| [AI_HANDOFF.md](AI_HANDOFF.md) | 2026-09-19, notes to 09-20 | Research/model bridge and Venture rollout handoff; names the model repository deleted on 2026-09-20. |
| [SINGLE_VENTURE_LOCAL_HANDOFF.md](SINGLE_VENTURE_LOCAL_HANDOFF.md) | 2026-09-22 to 09-24 | How the single-package conversion kit was pulled, built, published and migrated; v0.7.1 readback. |
| [BRIEFINGS_RETIREMENT_20260924.md](BRIEFINGS_RETIREMENT_20260924.md) | 2026-09-24 | Retirement of the `briefings` reader app (Keep app data). |
| [candidate-apps.md](candidate-apps.md) | before 2026-09-24, note added then | Historical app-candidate ideation inventory. |
| [LOCAL_TEST_RUNS_2026-09-28_journal.md](LOCAL_TEST_RUNS_2026-09-28_journal.md) | 2026-09-28 to 10-02 | Session journal of local suite runs (mostly Research Studio and Learning), split from `docs/LOCAL_TEST_RUNS.md` lines 118-2031. |
| [README_HISTORY.md](README_HISTORY.md) | 2026-09-19 to 09-24 | The repository README's dated sections (single-package implementation, neural research continuation, storage-release evidence, repository retirement) and AGENTS.md's 2026-09-24 install status. |

## Kept at its own path: `docs/consolidation/`

The 2026-09-19 to 09-21 consolidation and repository-retirement records stay in
[`../consolidation/`](../consolidation/retirement/STATUS.md), because code reads
them by path: venture-control's `test_consolidated_sources.py` and
`test_model_research_migration.py`, and `tools/repository_retirement/` (its
`restore-placeholder` recipe and tests). Treat them as archived records too.

| Record | Date | What it records |
|---|---|---|
| [retirement/STATUS.md](../consolidation/retirement/STATUS.md) | 2026-09-19, updated 09-20 | Repository-retirement completion record; both source repositories deleted. |
| [RELEASE_VERIFICATION_20260919.md](../consolidation/RELEASE_VERIFICATION_20260919.md) | 2026-09-19 | Research storage release verification. |
| [REPOSITORY_REVIEW.md](../consolidation/REPOSITORY_REVIEW.md) | 2026-09-19 | Repository consolidation review. |
| [RESEARCH_STORAGE_HANDOFF.md](../consolidation/RESEARCH_STORAGE_HANDOFF.md) | 2026-09-19 | Research/storage continuation handoff. |
| [VENTURE_RESEARCH_MILESTONE_20260920.md](../consolidation/VENTURE_RESEARCH_MILESTONE_20260920.md) | 2026-09-20 | First end-to-end Venture research run. |
| [neural-rule-packing/RESEARCH_INDEX.md](../consolidation/neural-rule-packing/RESEARCH_INDEX.md) | 2026-09-20 | Retained Neural Rule Packing research index; with `LATE_RESEARCH_FINDINGS.md`, `VERIFICATION_20260920.md`, `RETIREMENT.md`, `KIROCREW_FINALIZE.md` and `FINAL_LOCAL_PASS.md` (historical, do not run). |
| JSON and text receipts | 2026-09-19 to 09-21 | `component-provenance.json`, `storage-release-v3.json`, `storage-resource-v2.json`, `venture-single-package-publication-20260921.json`, `neural-rule-packing/*.json`, `retirement/*.json`, `retirement/*.txt`, `AI-Venture.gitattributes.txt`. |
