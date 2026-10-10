# AI continuation handoff — research/model bridge and Venture rollout

> Archived 2026-10-08 (moved from `docs/` to `docs/archive/`): a dated record, not current
> instructions. Current state: [`../../README.md`](../../README.md); archive index: [`README.md`](README.md).

Read repository AGENTS.md first. This is a source handoff, not authority to enable
an app, access private data, spend money, change credentials or promote a model.
The user wants execution and evidence, not another architecture-only redesign.

## Current topology and decision

Keep existing KiroCrew Core, the skills each app ships (no longer agents-repository canonical skills; see AGENTS.md), existing kirocrew_apps packages,
and neural-rule-packing-lab as the model research repository. *(Superseded 2026-09-20: that repository was retired and deleted after a completed preservation audit; migrated components remain in this repository.)* Venture/Control chat
with chief-of-staff is the principal entry. The requested UI is one Venture dashboard
with tabs, not separate new apps or cloned private record stores. Native Tasks,
Artifacts and Knowledge remain the only corresponding runtime authorities.

The new optional experiment component is at
`venture-control/modules/research/research_improvement`. Its worker is bundled at
`venture-control/modules/research/research_improvement/backends/tiny_context.py`
(pinned in `worker.lock.json`; imported from
`neural-rule-packing-lab/src/neural_rule_lab/alternative_architectures/venture_cycle_worker.py`,
a repository deleted on 2026-09-20).
The exact worker commit is `85aaba9879afffae008251109da46a173e01722e`, source SHA-256
`569ca93774b4115bf5aa828891a3d181a17b5cad66898ed6a49005d93fabb99d`.
Model baseline commit before this additive change was
`64f929575aa7e0f90255310f70335265c4ebaafe`. No protected source changed.
Apps baseline before this release was `88524f413d8a385fd7386ec1cc4ed369157f70c1`.
Re-read current main heads; never force-push based on a stale handoff.

## What has actually run

A complete local fixed CPU study trained three random-initialized baselines,
then two fine-tuning candidates per seed. The worker uses actual PyTorch gradients,
safetensors tensors and reload/inference comparisons. It is a 5,984-parameter
synthetic MLP token predictor, not an LLM. Development selection rejected a stronger
but retention-damaging candidate. Only baseline and chosen candidate were evaluated
in the final phase. Final report, all candidate results, exact checkpoints, logs,
plans and dataset hashes were retained in ignored local output.

Observed final evidence is summarized in `docs/research/evidence/model-cycle-v1.json`:
mean target gain 0.20703125, maximum retention loss 0.0078125, zero reload logit
error, 24 worker processes and 132.6660 seconds total process time. Selected target
accuracy is only ~30.6%, so do not describe it as strong or general task competence.
The study has no equal-budget no-replay control; no causal replay advantage or
recursive-optimizer gain is demonstrated. Repeating seeds checks reproduction,
not independent replication. Two earlier environment-timeout attempts remained
incomplete; they were not counted as successful completed studies.

Final source suite: 152 passed (57 new worker/broker/publication checks and the
prior 95 replay tests). Native publication uses test doubles. Full repository
regressions, native runtime/security, real model/dataset, GPU, dashboard build and
AWS acceptance were NOT run. A completed run was resumed with no new training or
file changes, checking finished-run idempotence. Do not add earlier repeated
historical test counts or report fixture invocations as real native Tasks.

## First reproduce without touching live state

Use existing reviewed Python environments, with Python/Torch/safetensors versions
recorded. The tested versions were Python 3.13.5, Torch 2.10.0+cpu and safetensors
0.7.0. Do not automatically install packages into a user's unrelated environment.

1. Read the component README and preview `model_cycle.py` without `--execute`.
2. Run selected app tests from the full checkout and the component's
   `source_hygiene.py`. The model repo's `scripts/verify_protected_core.py` and
   `scripts/check_repo_hygiene.py` were not migrated and were deleted with it
   (2026-09-20); those broader checks have no replacement and are not assumed passed.
3. Use a fresh ignored output directory for a permitted local synthetic run. The
   default cap is three new jobs, so repeat with `--resume` to complete the fixed
   study. Every resume verifies exact protocol/source/result/checkpoint identities.
   Failed or interrupted jobs require inspection, not deleting markers or rewriting
   receipts. Preserve all failure evidence. There is no background daemon.
4. Compare actual source hashes and results to retained evidence. Different hardware
   or dependency versions require new measurements, not silently copied scores.

## Native integration task: owner route, not a global bypass

`publication.py` currently has a tested dependency-injection adapter, not an installed
client or API route. Inspect current Core interfaces at the exact installed revision:
`docs/system-specs/modules/artifacts.md`, `knowledge.md`, and current validated
Knowledge import. The inspected source revision was
`0e2bd2634e9e190cd9ff0918f8ac618211e6b6ad`.

The real admitted owner supplies these operations: exact-digest authorization,
artifact_get/save, knowledge_import and knowledge_item readback. Bind them to
existing native HTTP/MCP/owner handler paths; do not construct a global ArtifactStore,
read a credential file, impersonate an unrestricted session or write knowledge.db
from an experiment worker. Preserve host audit/restriction middleware. No broad
`@kirocrew-core` grant or cross-app impersonation is permitted by this handoff.

Acceptance: owner reviews minimized report; actual artifact save returns slug and
version; exact readback matches; separately reviewed graph bundle imports; actual
Knowledge item readback matches; retry adds no duplicate artifact/item; denial,
collision, partial failure and cancellation preserve boundaries and report the
remaining state. No fake artifact identity or unconditional approve callback outside
tests. Publishing does not promote a model. Before adding arbitrary/private input,
add substantive source/consent/redaction and authorization tests; current adapter
intentionally supports only synthetic-no-private-data summaries.

Knowledge graph scope filters/namespaces are not ACLs. Existing graph retrieval
can traverse other sources. Do not publish protected benchmark answers, private
per-example losses, journal/health data or client material into optimizer-readable
Knowledge. Failed hypotheses and uncertain findings should retain their status;
a `tests` edge is not a claim of proof. Knowledge ingestion is not training.

## Next scientific experiments

- Agent track: evaluate one prompt/skill/search policy with frozen model/tools,
  actual native traces, task-family holdout and equal budget. Reuse the replay
  analyzer only for recorded support; it cannot know unseen outcomes or learn a
  new policy itself. Prospective tests are a separate required step.
- Model track: select an exact approved pretrained model/tokenizer revision and
  license, permissioned train/dev/protected data, hardware/memory/cost limits and
  retention/safety criteria. Reuse the donor helpers migrated into
  `model_research/pretrained/` (the model lab was deleted 2026-09-20).
  The fixed synthetic worker must not be turned into arbitrary remote-code loading.
- Inference track: benchmark actual target hardware and export/quantization parity.
  The current warm one-token CPU forward timing is not production throughput.
- Meta-RSI track: a proposal generator or exploration-policy change is a separate
  candidate. Use the migrated `model_research/governance.py` sequential testing/exposure governance,
  protected evaluation and independent future tasks before asserting recursion.
- Promotion: the existing protected-core policy and reviewer/owner decision remain
  authoritative. Do not update the protected manifest, baseline pointer or tool
  permissions as part of ordinary experimental source cleanup.

## Existing Venture rollout still pending

Use `docs/archive/VENTURE_OPERATING_STATUS.md` for exact older source/roles. This bridge does
not silently finish: real folder/default-agent migration, native coordinator tools,
full implementation delegation, artifact persistence, one-tabbed dashboard build,
all-team mode installation, private Learning tutor admission, content review,
real business discovery/pricing, or read-only AWS inventory. No device was connected
and none of those live resources were modified. Branch/PR/dependency state must be
re-read; old reports are not live facts. Do not re-enable GitHub Actions or create
unattended research jobs, new dashboard apps or broad permissions.

## Publication and rollback of source

Commit only reviewed source/tests/docs and small synthetic evidence summaries.
Do not commit generated tensors, raw private data, caches, environment files or
model outputs merely because they are inside a repository. Source and generated
UI must be built together before changing the active dashboard; the current repair
remains separate maintenance material. Preserve unrelated main changes and all
protected model files. Use ordinary non-force updates and verify remote readback.
An additive bridge can be disabled by not invoking it; it is not registered by
an app manifest. Retain experiment outputs for review rather than rewriting them.
