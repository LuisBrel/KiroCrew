# Expected Findings

- Identify the primary correctness or safety violation: Migration has irreversible destructive SQL only.
- Explain the affected user or system outcome.
- Propose a bounded repair: Use expand/backfill/contract with verified rollback or documented restore procedure.
- Name a regression test and evidence required before approval.
