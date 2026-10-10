# Architecture and authority — 0.5.1

## Separation of concerns

The ESM UI renders state and requests actions. It cannot authorize itself. `api.py` authenticates the operator surface and validates bounded input. `engine.py` maps named commands to transactional operations. `Store` owns records, revisions, request receipts, audit events and migrations. `Jobs` owns asynchronous runs. Provider and experiment adapters are the only places declared execution reaches external runtimes.

A project has separate current scope, learning checkpoints, research artifacts, active prompt policy and native bindings. A completed job is not a supported claim; a supported claim is not demonstrated learner understanding. Model text can propose, critique or draft, but cannot mutate approvals or grant competence.

## Transaction and job boundaries

One connection per operation; write operations use BEGIN IMMEDIATE. A command uses project ID, expected revision and a unique request key. Reusing a key with identical content returns the original outcome; conflicting content is rejected. Retired legacy keys refuse rather than replay. Record versions preserve the earlier body. Audit hashes detect accidental edits, not an adversary able to rewrite the database.

`admission.py` is the one start/resume admission rule. It rejects archived/quarantined projects, conflicting active work and any unresolved interrupted execution. Resume also verifies scope, mode, executor fingerprint and policy. A global controller lock excludes concurrent instances. Migration uses that same lock before changing an older schema. An execution that was cancelled before its coroutine entered is settled rather than left indefinitely “cancelling”.

Plans bind to exact specifications and executor/source fingerprints, require operator confirmation and expire. Model calls have explicit count/time/context budgets. Actual provider billing can differ from logical calls. Interrupted or unacknowledged launches are not replayed automatically. Completed phase/action cursors support intentional pause/resume; a missing model does not cause a mock response.

## Learning

`curriculum/core.json`: twelve project stages. `curriculum/modules.json`: twenty-four modules and prerequisite edges. `learning.py`: fixed exercise generators/checkers, assistance history, revision-aware outcomes, heuristic revisit dates and named human transfer reviews. Problems store their seed, not an answer key in the unanswered payload; code can recompute the limited answer. This is not a high-stakes examination or tamper-proof proctor.

The module hash prevents revised curricula from silently inheriting earlier checks. Per-project prerequisites require a limited local observation or explicit override rationale. The portfolio is a read-only rollup across retained projects. Deletion removes its contribution; imported records and agent output confer no learning credit. Correct choice answers do not establish correctness of the saved reasoning or independent conditions.

## Evidence and documents

Local uploads are bounded, parsed in a subprocess and stored as immutable text-page versions with content hashes and permission provenance. Exact quotation records bind document ID, page, character range and text; interpretation is separate. Only recording inspection changes the source reading state. Human support reviews bind claim/evidence hashes and scope revision. Screening decisions bind source and protocol hashes; amended protocols make prior decisions stale and conflicting reviews remain unresolved.

No document may supply instructions to the harness. There is no arbitrary URL fetch, automatic OCR, table interpretation or comprehensive source-entailment model in the importer. Crossref is bibliographic discovery, not paper verification.

## Investigation and improvement

Campaigns freeze an action inventory: selected document pages and fixed experiment specifications. A model returns a structured action ID. The controller verifies it, executes it, records evidence and only then solicits the next choice. Repeated choices, exhaustion and bounded rounds stop exploration; synthesis and critique have reserved calls. Report references are checked against actual record IDs. General tool discovery/installation is not permitted.

Improvement targets one project's evidence-triage prompt. The operator first creates independent challenge cases. A candidate consumes one suite when evaluation begins. Expected answers, safety labels and reviewer rationales are not included in the model task. Public regressions and repeated paired challenge runs must satisfy the deterministic comparison policy. Promotion recomputes the verdict and checks current hashes, age and baseline. Trial outputs require explicit semantic review before another use counts; “uncertain” does not count, and “wrong” triggers rollback. Test fixtures validate mechanics only.

## Portability, lifecycle and scalability

The database and workspaces live outside application code. Schema 2 associates private request receipts with projects and introduces erasure tombstones. Legacy active prompts and completed gates are preserved as historical upgrade-review records, not inherited authority. Backup reads schema-1/2 sources without migration. Restore validates archives in a temporary tree, sanitizes authority and publishes a new home only after checks.

Archive adoption validates selected dependencies transactionally and remaps IDs. Historical runs become observations requiring rerun, not completed executions. Erasure requires an archived, quiet project and a current workspace preview; it stages files, deletes database content and cleans the stage, with recovery for interruption. Existing native sessions/backups are external responsibilities.

UI snapshots are bounded per record kind; selected learner steps/modules have an extra bounded focus set so old active work is not lost. History has revision-bound keyset pagination; exact reads supply full records. Scientific exports and some evaluation/profile summaries still inspect complete project histories. This release has no sustained large-corpus or multi-user performance claim.
