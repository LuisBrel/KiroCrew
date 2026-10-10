# Apple Protocol repair review — 2026-09-07

## Scope and status

Only `apple-protocol-dormant/` in `nibelung-vault/agents` was changed. The work used an
isolated sparse checkout, not the user's existing desktop repository. Historical
provenance receipts were preserved. No company-layer installation, external
activation, live model run, signing or submission was performed.

The repair is a review candidate, not a production-readiness certificate. App kit
v2.2 has not been imported. A clean-source verification receipt is appended after
the implementation commit; passing local tests does not waive the remaining gates.

## Repairs

| Area | Correction |
|---|---|
| GUI | One authenticated snapshot; correct scope/retry/budget fields; usable guarded actions. |
| GUI safety | Memory-only token, same-origin API, escaped content, disconnect clearing, focus and responsive themes. |
| Simulation | No invented files, commits, executed tests, acceptance completion or independent approval. |
| Live adapters | Disabled at both engine and direct provider boundaries until an enforcing integration exists. |
| Approval | Scope/workspace/feature/policy binding, use-time expiry, run-bound mutations and restore invalidation. |
| Execution | Serialized workspace mutations, persistent iteration/tool-call limits, explicit paused safety stops. |
| Checkpoints | Stored-digest validation, no replacement of existing checkpoints, SQLite-safe restoration. |
| Catalog | Single shared contract, complete generated role context, deterministic adapters and contained skill aliases. |
| Coverage | All 32 role IDs and 97 skill IDs retained; four default responsibilities; specialists on demand. |
| Gateway | Parent-symlink checks, protected credential paths, bounded reads, real atomic writes, pre-effect audit and scoped approvals. |
| Audit | Described accurately as an append-oriented local journal, not owner-proof immutable storage. |
| Installer | Exact preview hash, customization/concurrency checks, explicit external validator, rollback/recovery, nonzero failures. |
| Evaluations | Fixture plumbing remains explicitly separate from agent competence; test runs no longer rewrite baselines. |
| Sources | Offline hashing is not semantic review; explicit allowlists and redirect-before-fetch validation. |
| Native UI | Valid SwiftUI button construction and destructive semantics; fixed reference view/API mismatches. |
| Native project | Complete bundle metadata, reproducible fixture icon, App Intent/Widget fixes, generated real test-target IDs. |
| Native verification | Reproducible unsigned simulator pipeline rejects zero, failed and skipped tests. |
| Packaging | One canonical, deterministic source archive; no prior-output deletion or prefilled runtime PASS reports. |
| Setup | Fresh virtual-environment installation and locally pinned TypeScript compiler. |

The five consolidated common persona sections each had exactly one original
variant across all 32 roles. Distinct role missions and required skills were not
removed. Registry coverage tests replace a minimum file-count requirement.

## Executed checks before the implementation commit

| Check | Observed result |
|---|---|
| Fresh Python dependency installation | PASS in a separate virtual environment. |
| Kit Python tests | 81 passed, including negative regression tests. |
| Company installer fixture tests | 7 passed; no real company target modified. |
| CLI integration | 1 passed; this test is already included in the 81 kit tests. |
| TypeScript tests | 2 dashboard and 14 gateway tests passed. |
| TypeScript build/check | Both packages passed strict compilation. |
| Python syntax/undefined names | Compilation and focused Ruff F821/E9 checks passed. |
| Swift packages on macOS | AppleProductCore 8, AppleProductUI 5, reference backend 7 tests passed. |
| Native iOS pipeline | 3 tests passed: two model tests and the offline add-task UI flow. |
| macOS app | Unsigned AtlasMac build passed. |
| Real API/browser integration | Two successful runs; eight checked scenarios, zero page errors. |
| Catalog and repository validation | PASS; generated adapters and 97 canonical aliases consistent. |
| Fixture evaluator | 30 passed; this is evaluator plumbing, not agent competence. |
| Secret scan and gateway adversarial checks | PASS in the documented local scope. |
| Source archive | Integrity verification and negative/determinism tests passed. |

The native checks reproduced and repaired actual SwiftUI, App Intent, widget,
reference API, bundle-metadata, icon and test-plan defects. Earlier failing runs
were not treated as passing evidence. The browser checks cover connection,
approval, execution, ownership display, credential handling, responsive themes,
export and disconnect. They are not a VoiceOver or physical-device audit.

## Gates not passed or not run

WatchOS and visionOS builds returned destination-unavailable errors because their
26.5 platform components are not installed. No compilation claim is made for them.
Docker service integration, physical-device tests, live coding-client execution,
model-based agent evaluations, signing, distribution and company activation were
not run. Existing dependency deprecation warnings do not represent test failures,
but remain maintenance work rather than being silently suppressed.

Critical source references remain overdue for semantic review. Offline fixture
hashes do not renew them. The Apple app kit also requires its own source/evidence
review before import; this repair does not override that requirement.

## Committed-source second verification

Implementation commit: `c81a3d3a5ce86248c90ac997866c738125f64e51`. A fresh export of that exact commit
passed the same core, installer, TypeScript, Swift, iOS simulator and real-browser
checks. The macOS app also built successfully from that export. Canonical tracked
source bytes remained unchanged; only expected generated validation reports changed.
Two source archives were byte-identical: `5dfc3c106b54b92922ff29697f9198c960beec86ca4dc57dffde27788ca2b5a7`.

Machine-readable results, scope, source-tree identity and local evidence hashes:
[REPAIR_VERIFICATION_2026-09-07.json](REPAIR_VERIFICATION_2026-09-07.json).
This repeated check was performed by the implementer, not presented as independent
review. GitHub-hosted CI has not been claimed; the nested workflow templates were
not activated through changes outside the authorized folder.

**Assessment:** the repaired local GUI and engineering foundation passed their
executed checks. Full-stack readiness and app-kit adoption are not yet established.
Four source references are overdue, including two marked critical. Keep the app kit
separate until those source reviews and the relevant live-client/evidence gate are
resolved. Do not convert unavailable platform checks into a PASS.

## Final packaging edge-case review

Follow-up code commit: `5be1ab8f293fa4bb292ac77809fdf09daac08a87`. Source packaging now rejects private
environment/key material and unreviewed nested archives, and reads source bytes
with an explicit upper bound. Eight added regressions bring the kit suite to
**89 passing tests**; the installer suite remains **7 passing tests**. A fresh
export of this follow-up commit also passed the 16 Node tests, strict TypeScript,
Python compilation, lint and catalog/repository checks. Two fresh archives matched:
`7bbbe1ff88112e3b2f474b777618f0515b4ac5931409dc8457119c1f707f812d`.

Only the package module, its tests and these receipts changed after the full
native/browser verification. Native, GUI and runtime source bytes remain identical
to the fully verified implementation commit. The source-freshness and live-client
adoption boundaries above remain unchanged; the app kit is still not imported.
