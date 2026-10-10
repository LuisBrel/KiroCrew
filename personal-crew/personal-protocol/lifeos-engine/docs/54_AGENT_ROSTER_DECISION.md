# Agent Roster Decision — Research Crew Trust Model

**Decision (2026-08-22, Luis-B):** Keep all five research-side agents. No consolidation.

| Agent | Trust role |
|---|---|
| `research_director` | Orchestration only; no direct data writes |
| `deep_researcher` | Read-side fetch/analysis (6 skills, read-only) |
| `knowledge_scout` | Write-side knowledge creation (17 skills) — separate grant surface |
| `evidence_synthesizer` | Synthesis over existing records |
| `source_verifier` | **Only** agent permitted to apply scholarly observations (maker/checker capstone) |

## Rationale

1. **Least privilege is load-bearing.** Write capabilities are deliberately split from
   read capabilities (`knowledge_scout` vs `deep_researcher`) and application authority
   is isolated to `source_verifier`. Merging agents would silently expand trust.
2. **Boundaries are enforced, not decorative.** `runtime/dispatcher.py` hard-codes the
   research write-block set; adversarial cases in `runtime/evaluation.py` test these
   exact boundaries (blocked submissions, non-verifier observation attempts).
3. **Auditor-facing clarity.** Five narrow agents are easier to review than three
   broader ones; each grant maps to a single accountable identity.

## When to revisit

Only if a future capability genuinely cannot be expressed within the current split.
Any change requires: boundary updates in dispatcher, evaluation-case rewrites, registry +
grant/boundary config updates, and a fresh adversarial pass before release.
