> Historical **0.3.0 backend repair record**, retained in 0.4.0. For the current GUI release and outstanding acceptance, use FEATURE_MATRIX.md, KNOWN_LIMITATIONS.md and current reports/validation.json.

# 0.2.0 audit disposition — release 0.3.0

This is a closure map, not a declaration that no undiscovered defect remains. The original0.2 archive is unchanged. See tests, source and the generated validation report for evidence.

## Confirmed defects repaired

**RS-AUDIT-001:** resume omitted the unresolved-execution check. Start and resume now use backend/admission.py inside the authoritative transaction. Resumption retains scope, mode, policy and executor checks. tests/test_audit_regressions.py reproduces the unsafe sequence using actual controller states and fixture provider uncertainty; the new implementation refuses it.

**RS-AUDIT-002:** identical text after a question/scope change reused a stale attempt. Deduplication now includes scope identity. Resubmission in a revised scope creates a new attempt; stale feedback is not transferable. The regression checks new identity/current scope and fresh review progression.

**Adjacent recovery hardening:** pre-entry cancellation and shutdown settle a job before its coroutine starts; controller locks refuse symlinks/special files; source fingerprints include the relevant code/agent/curriculum paths; admission refuses unresolved work on all scheduling paths. Uncertainty is never cleared just to make a button work.

**Backup-upgrade defect caught during this release:** constructing the new Store while creating a backup could migrate the old database before capturing rollback state. Backup now uses a locked read-only SQLite source and shared integrity verification without migration. A schema 1 test verifies both the source and backup remain schema 1. Entire symlinked workspace roots also refuse, not just symlinked leaves.

**UI/history corrections:** form drafts have immutable project/module/document keys, preventing blur from filing an old answer into a newly selected task. Bounded snapshots retain the specifically selected older attempt/feedback/practice. Protocol amendments and scope changes stale prior screening/support reviews. These have dedicated regression tests.

## Scope gaps addressed with working features

| Audit gap | Added implementation | What the evidence does not establish |
|---|---|---|
| Very short teaching |24 original prerequisite modules, expanded12-step lessons, checked exercises, help/review/transfer records | Complete doctoral curriculum or measured educational effectiveness |
| Checklist-only methods |6 developed packs with method-specific examples, procedures, failures and exercises | Exhaustive domain expertise, ethics approval or formal proof checking |
| Weak adaptive record |Module-hash-aware outcomes, prerequisite readiness, recurring-error/confidence feedback, heuristic spacing, cross-project portfolio | Validated psychometrics, FSRS or automatic mastery transfer |
| No source documents |Authorized local text/Markdown and optional PDF-text versions, exact quotes, human input-bound support review | Automatic lawful access, OCR/figures or machine-certified entailment |
| No screening workflow |Reviewer decisions, protocol binding, conflicts and amendment invalidation | Exhaustive systematic search or independent reviewer identity |
| Fixed report-only research |Approved page/experiment campaign, iterative evidence-producing selection, stalls/limits, reserve synthesis | General autonomous scientific discovery or arbitrary tool procurement |
| Only synthetic example |Actual pinned Iris study with train-only preprocessing, protocol, records, export, rerun and HTML manuscript | Novel research, external review or a real learner passing a transfer task |
| Public-only prompt tests |Prospective operator challenge cases, paired repetitions, suite consumption, recomputed strict promotion | Proven test-set independence, live model gain or model-weight learning |
| Format-only trial check |Explicit semantic acceptance before each trial use counts, wrong→rollback, uncertain→no credit | An omniscient semantic judge; accurate human review still matters |
| No deletion/protected backup |Archive/restore, previewed erasure/recovery, receipt attribution/retirement, optional authenticated encryption | Secure media/cloud/native-session deletion or cryptographic audit |
| Inert-only continuation |Reviewed transactional adoption and reference remapping; full new-home backup restore | Restoration of historical authority or replay of old jobs |
| Unbounded UI histories |Per-kind windows, focused active records, exact reads, revision-bound keyset pages | Large sustained-workload or distributed-store performance |

## Checks still requiring real external evidence

The implementation environment had no KiroCrew installation, Docker/Podman daemon, Quarto executable or connected user computer. A read-only remote-device availability attempt returned no devices. No user's installation, folders, models, settings or data were touched. Native authentication/import-map/ChatPanel/folder/session/model/cancellation acceptance is not reported as passed.

The browser ran real UI/controller interactions through a declared bridge because normal localhost navigation was blocked. Model responses in automated comparisons were fixtures. Live provider output quality, paid usage, scientific generalization, specialist review, learning retention/transfer and macOS/Windows execution are unverified. Actual fixed numerical experiments and HTML generation did run. Dependency pins and source reviews do not replace a current advisory scan or independent security review.

## Intentional limits, not hidden implementations

No automatic publication or tool installation; no unrestricted harness/code/evaluator rewrite; no weight training; no arbitrary source crawling; no claim of doctoral certification. Thirty repository reviews remain reference material; selected concepts were implemented without bulk installing those projects. There is no promise that all future project types work without new method/tool validation.

## Next acceptance decision

Use a disposable project, complete HOST_SMOKE_TEST.md, inspect actual evidence and then approve only the capabilities that passed. Begin with guided practice and the fixed study. Keep optional runtimes/model automation disabled when their checks are unavailable. Record failed checks explicitly; do not convert a missing environment into a simulated pass. A passing release suite supports the tested boundaries, not a “100% best possible” assertion.
