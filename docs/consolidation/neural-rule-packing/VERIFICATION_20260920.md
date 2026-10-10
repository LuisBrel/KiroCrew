# Neural research migration: dependency closure and retirement capture

> **Historical (2026-09-20). Do not run.** The retirement this describes is complete: both
> repositories were deleted, and `capture_neural.py` and `audit_neural_local.py` were removed
> on 2026-10-02. See `docs/consolidation/retirement/STATUS.md`.

Date: 2026-09-20. Source baseline: kirocrew_apps
`18f3855034b8aec96921d234c0d8eec375b670b1`.

## What the review actually found

The previous six-file transfer was a source copy, not a complete working-library
migration. `pretrained/transplant.py` imported `..hybrid_model`, but that module
was absent from kirocrew_apps. The donor loader defaulted to network access; the
pretrained pipeline could reuse an existing output directory; `plan_lora` changed
trainability while only preparing a plan. The selector's caller-supplied private
result could produce a local `candidate_promoted` event without native approval.
These are concrete integration problems, not reasons to delete the original repo.

## Repairs implemented

- Complete the dependency chain with the hybrid research model, an extracted RMSNorm
  primitive (not the old default runtime), and embedding alignment. Adapted upstream
  toy-donor/packed-sequence tests exercise actual CPU tensor behavior.
- Donors require full immutable model/tokenizer revisions, an explicit external
  cache and licence reference; loading is local-only, remote code is refused,
  credentials are not implicitly passed and safetensors is required.
- The optional pretrained pipeline requires an existing external runtime root,
  a fresh disjoint output directory, bounded text/step/time settings, and installed
  optional dependencies. It retains incomplete/failure evidence. No model was
  downloaded and transformers/peft were not installed in this session.
- Adapter planning is nonmutating. Tensor comparisons reject empty/nonfinite data;
  checkpoint manifests refuse links, retain nested files and cannot overwrite an
  earlier manifest. Tied transplant parameters are counted once. Shape/name match
  does not prove semantic compatibility.
- Empty/ambiguous metric policies and malformed evidence are rejected. Bootstrap
  fractions remain descriptive resampling diagnostics, not posterior probabilities
  or automatically valid p-values. `accepted` is never release authorization.
- Finalist selection is frozen; changed/unselected or repeated final evaluations
  are refused within that selector instance. Results are diagnostic receipts,
  never `candidate_promoted` events. Private metric values are not placed in the
  general log. Durable cross-run exposure accounting remains Core's responsibility.

No app, dashboard, service, manifest grant, model baseline or GitHub Actions
configuration is added or changed. This remains an opt-in existing Research library.
No hidden evaluation suite or installed KiroCrew session was accessed.

## Tests and evidence scope

100 selected tests passed, zero skipped:
- 77 new library tests (imports, CPU hybrid/donor/embedding behavior, negative
  paths, frozen selection, safe loading/output and checkpoint-parity mechanics);
- 4 unchanged earlier migration tests, reconstructed against exact Git blob
  `17cdebf97f9f7c6a0b13925dfb0ef95176889b36`;
- 19 capture-orchestration tests, with GitHub and preservation ports represented
  by explicit test doubles. Bounded subprocess tests run real local subprocesses.

The pipeline test performs real small gradient updates and safetensors save/reload,
but its Transformers/PEFT providers are doubles. It is NOT pretrained-model or
actual-LoRA acceptance. The real hybrid forward, packed isolation and ridge
alignment tests also do not establish useful model quality or general RSI.

Environment: Python 3.13.5, PyTorch 2.10.0+cpu, safetensors 0.7.0, pytest 9.0.2.
Tests were run on the reconstructed selected source package, not a complete apps
checkout or all 162 upstream branches. Earlier 62/244-test counts are historical,
not added to this count. No GPU, MLX or native publication acceptance was run.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -p no:cacheprovider \
  venture-research/research_improvement/tests/test_model_research_migration.py \
  venture-research/research_improvement/tests/test_neural_library_closure.py \
  tools/repository_retirement/tests/test_capture_neural.py
```

## The remaining preservation work is executable, not completed

`tools/repository_retirement/capture_neural.py` supplies the acquisition step that
was missing from the earlier local-mirror-only retirement tooling. Preview is
read-only and has no network effect. With explicit `--execute`, it uses existing
owner-authenticated gh/Git access to the EXACT repository ID 1346771072, collects
all advertised refs, clones a fresh bare mirror, fetches required same-repository
LFS objects, captures paginated issues/PR discussions/reviews/releases/assets and
selected metadata, and delegates full bundle/independent restoration to existing
`retire.py`. Before/after ref equality is required. Missing submodule/wiki/discussion
or uploaded-attachment content remains a reported blocker, not an empty success.

It never pushes, changes credentials/scopes, enables workflows, checks out old
code or deletes anything. Results, logs, full history and assets stay outside
source. All operations are cooperative/bounded at their documented checkpoints;
this is not an OS-enforced storage sandbox or a transactional GitHub snapshot.
The existing verifier has its own per-command limits. Owner task supervision is
still required for the whole operation. Stop other repo writers during capture.

This acquisition was NOT run against the real remote: the container cannot resolve
GitHub, `gh` is unavailable here and Desktop Commander returned no connected device.
The connector can publish source but does not export binary Git mirrors. The test
fixture's successful capture is explicitly not a backup of the actual repository.

## Deletion decision

GitHub: NOT CLEARED. A restore-tested real history/metadata archive in owner custody
and an active dependency review are still missing.
Local clones: NOT CLEARED. They may contain uncommitted, ignored or unpushed work
not present on GitHub; the Mac filesystem was not inspected from this session.

The remaining GPU/model qualification, full live Venture rollout and future RSI
work are separate projects. They need not all be completed to retire a fully
preserved, dependency-free historical repo. Conversely, passing these library tests
cannot substitute for preserving its unique history or reviewing local-only files.

See RETIREMENT.md and KIROCREW_FINALIZE.md for the narrowly scoped final operation.
No conversation-only backup waiver is assumed for this nonempty research repository.

## Sources and provenance

Upstream model source: `nibelung-vault/neural-rule-packing-lab` at
`85aaba9879afffae008251109da46a173e01722e`:
- governance.py: 8d31e59fa3b9ed244772bde034569cf4096ccd9d
- controlled_evolution.py: b8f97856db75c89f630006a3cf52a56afd65f756
- pretrained/donor.py: 012b049abdf3358ef90336c3311fc6150bc8d6f4
- pretrained/integration.py: b599c8d0a2b0f0ad2c79cad6db0e8c8ee9139e8d
- pretrained/pipeline.py: 442a72c77fda8610f351d1709662959faf543e9b
- pretrained/transplant.py: 58fdcd91d5300ee8da76ffe78dfa376bf7b9ce53
- hybrid_model.py: c3545f7d7945c71f176e45ed2e1e8433ee0a7a95
- main_model.py (RMSNorm only): 6f3e577b9cafff8694660cd9c8053e2f645f813c
- pretrained/embedding_warm_start.py: 7f3c692719d7b9618e5e234f5192a90abcda35cc
- tests/test_pretrained_integration.py: 0df24f287c727c3c6935a6122f8fcb1e71844a73
- tests/test_hybrid_segments.py: 432dc773ac45929583afc84aba0400cf5e787664

Current component source is an owner-directed internal adaptation, not a new
redistribution licence or an unmodified copy. Earlier exact imports remain in Git
history. No upstream source, protected manifest or branch was changed.

Primary implementation references checked:
https://docs.github.com/en/repositories/archiving-a-github-repository/backing-up-a-repository
https://git-scm.com/docs/git-bundle
https://github.com/huggingface/transformers/blob/main/SECURITY.md
https://huggingface.co/docs/transformers/v4.42.0/main_classes/model
