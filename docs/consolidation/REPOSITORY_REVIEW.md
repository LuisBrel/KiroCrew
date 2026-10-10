# Repository consolidation review — 2026-09-19

## Decision and actual review depth

Consolidate useful capabilities into existing KiroCrew applications, not additional
apps, dashboards, servers, schedulers or approval stores. The reviewed imports in
this change live in Venture Research. No source repository or branch is deleted,
archived, renamed, rebased or force-pushed by this work. Actions are unchanged.

This was an inventory plus a substantive review of selected source, execution,
evaluation and preservation contracts. It was NOT a line-by-line audit of every
file on every branch, nor an independent subagent review or a full upstream test
run. Large repository/tree responses were truncated; those are not represented
as completely read. This limitation is material to the retirement decisions.

## Exact observed sources

| Repository | Observed ref | Commit |
|---|---|---|
| kirocrew_apps | main before this change | 098006aa3310c3bd63c4a59b327b04ed572ca6db |
| neural-rule-packing-lab | main | 85aaba9879afffae008251109da46a173e01722e |
| neural-rule-packing-lab | integration/v1.10-consolidated-research | b5092b978c66ab209409a730bb5c3e2bd77a4ca7 |
| AirMLX | dev9-external-gates (default) | fee206d6d989f6c0137570ef54a79cf67c8d1edf |
| AirMLX | research/exact-compute-lab-focus-v7 | 1045ae2296a47708cf09fde9f9816a6172ffe6a2 |
| AI-Venture | main | 894a92367d789250128f746e8a004bedf584332e |

Remote names alone do not identify the right version. AirMLX's default branch is
the legacy runtime, while its later focused research exists on the other branch.
The model lab's integration README is stale relative to its much newer source
history. Comparing that branch to the model main returned **475 unique commits
ahead and 1 behind**, with merge base 64f929575aa7e0f90255310f70335265c4ebaafe.
It is unsafe to infer consolidation from the main README or delete that history.

## What was useful and what actually moved

### Neural Rule Packing Lab

Useful: protected-baseline governance, donor integration, training/evaluation,
retention tests, matched-budget controls, structural-model research and hardware
qualification. Reviewed the main README, protected-core policy, worker/test source,
integration README, commit comparison and consolidation-completion contract.
The integration line includes scratch models, curricula, readouts, operator work,
measurement archives and tests beyond the visible main. Some material is encoded
in retained archives; it must be reconstructed and tested, not ignored or executed
blindly. No archive payload was decoded or validated in this review.

**Moved now:** the small venture_cycle_worker.py and its targeted tests, preserving
its exact original implementation as backends/tiny_context.py in kirocrew_apps.
The managed model runner now uses this bundled backend by default; it no longer
requires a separate model-repository checkout for the tiny reference experiment.
The upstream commit/blob/hash remain in worker.lock.json and component-provenance.
This is an ownership transfer of that small portable backend only. Future changes
to this copy are reviewed in kirocrew_apps; do not silently maintain two authors.

**Not moved:** protected architectures, donor/training framework, broader governance,
475-commit integration line, archives, all branch histories, issues/releases and
hardware evidence. They cannot be replaced by the tiny synthetic worker. An
intentional migration must preserve their tests, legal/source provenance, protected
baseline constraints and ability to reconstruct the exact former experiment.

**Deletion verdict: NO.** Unique, unreconciled research and protected baseline
history remain. Do not delete branches merely because their names contain archive,
integration or release. A complete restore-tested backup and migration audit are
required first. Archiving is safer than deletion after verified migration.

### AirMLX / Exact Compute Lab

Useful: strict whole-answer scoring, exact checkpoint/runtime identities, serial
resource-limited work, cgroup headroom, failure retention, paired timing/noise
controls, native MLX qualification and honest separation of model quality from
conditional operator speed. Reviewed active README, AGENTS, MEASUREMENT, RESULTS_V7,
quality.py, common.py, runner.py and the active source inventory. The recorded
upstream 236-test results were read, not rerun here. No actual Mac/GPU was available.

**Adapted now:** its 20-case exact-answer smoke scorer, with original case/scoring
behavior retained, legacy imports removed and whole-response-set checks added.
Attribution, original source identity and the complete Apache-2.0 licence are
retained. This is public development smoke, not protected benchmark quality and
not proof that an LLM passed it. Only scorer logic tests ran here.

**Incorporated as design constraints:** sampled process-tree RSS/CPU/headroom,
serial bounded jobs, immutable sealed evidence, source identity and no energy or
speed claim inferred from weak proxy measures. New observer/storage implementations
use these principles without importing the legacy runner/server or its broad
inherited environment. NVIDIA code is optional and read-only; MLX allocator data
still needs an in-worker implementation and actual hardware qualification.

**Not moved:** legacy inference servers, Metal/GGUF runtime, exact-compute operators,
local-model baseline/tracing, full measurement archive, all tests and branch history.
They may yield additional adapters after package/interface and hardware review.
Blindly importing them would add another inference/control plane, not consolidation.

**Deletion verdict: NO.** The two branches contain different retained purposes.
The current remote is not archived. Preserve both heads and the legacy/archive
notices. Migrate and restore-test before deciding whether to archive the host.

### AI-Venture

The observed main branch tree contains exactly one 66-byte .gitattributes file,
with no application, agents, model or research implementation. Its exact content
is preserved as AI-Venture.gitattributes.txt in this directory. The observed branch
list contains main only; issues (all states) and releases returned empty. Repository
metadata reports no wiki/pages. The tags endpoint was unavailable through the
connector; remote integrations, secrets/settings and local unpushed work were not
inspected. No claim of a complete administration or backup audit is made.

**Deletion verdict: retirement candidate, not an unconditional delete approval.**
No unique app source needs integration. Preserve the small Git history and check
external references/local work first. Then the owner may archive or delete this
placeholder. It is not a dependency of the new experiment runner.

## Migration completion / safe retirement checklist

For EACH nonempty repository: freeze and inventory all refs, commits, Git LFS
objects, submodules, releases/assets, issues/PR discussions and external dependencies;
make a restore-tested mirror plus metadata/asset backup OUTSIDE source; classify
all unique components; retain licence/NOTICE and source hashes; reconstruct relevant
archives with safe extraction; run existing suites in a pinned reviewed environment;
move selected modules into explicit backends/libraries within existing apps; change
imports and worker locks; verify real workflows and the preserved scientific claims;
search for old remote/path dependencies; keep a rollback/archive retention period.
Only then request an owner retirement decision. A source copy or a recorded SHA
is not a substitute for a complete backup. Do not copy opaque binary archives or
base64 model/evidence dumps into kirocrew_apps just to make a migration look complete.

Current policy does not enable upstream CI/Actions even if old consolidation docs
mention CI activation. Run only approved local checks. No repository setting or
branch protection was changed. See GitHub's official backup guidance for Git/LFS
versus separate metadata/asset preservation:
https://docs.github.com/en/repositories/archiving-a-github-repository/backing-up-a-repository

## Remaining integration work

Expand the tested component/library interfaces incrementally. Do not build a new
app for AirMLX or the model lab. The current scope closes external data management,
reference-backend packaging and an evaluation reuse opportunity. It does not claim
all three repositories are fully consolidated, scientifically validated, or safe
to delete. Live KiroCrew Task/Artifact/Knowledge publication and the one-dashboard
migration still need their previously documented host/build acceptance.
