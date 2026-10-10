# Consolidated research, agent and model experiment architecture

Revision: 2026-09-19; owners and paths re-checked against this repository on
2026-10-08. Status: defined architecture plus a locally executed CPU reference
slice. Native integration remains partly unbound; no autonomous general RSI or
foundation-model training service is claimed.

The Neural Rule Packing Lab repository this page was written against was deleted
on 2026-09-20 (`docs/consolidation/retirement/STATUS.md`). Its tiny worker and
the selected governance, evaluation and donor helpers now live in the Venture
Research library, `venture-control/modules/research/research_improvement/`.

## Ownership: reuse, do not multiply runtimes

| Concern | Owner | Current integration |
|---|---|---|
| User conversation / objectives | Venture chief-of-staff | Existing Venture/Control chat and scoped planning workflow |
| Source research and hypotheses | Venture Research and the knowledge library, optional native Research Lab | Reuse source-ledger rules and campaigns; do not auto-enable any built-in app |
| Experiment control | Existing native Tasks/workflows | The bounded `managed_cycle.py` CLI can be an approved task payload, not another queue or daemon |
| Model training / inference | Venture Research library | `backends/tiny_context.py`, a byte-identical import of the former model lab's worker (`worker.lock.json` pins its origin); `model_research/` holds the selected governance and donor helpers |
| Agent strategy experiment | Venture Research | Existing offline replay analyzer (`replay.py`); live prompt/skill optimization still separate |
| Durable outputs | Native Artifacts | Tested publication adapter; real owner client and admission still required |
| Cited durable knowledge | Native Knowledge Library | Proposed linked bundle with explicit artifact version; not another database |
| Baseline promotion | Independent reviewer and owner; `model_research/governance.py` supplies paired-evidence diagnostics only, never approval | No automatic promotion, even on passing local gates |

The former model lab's donor tooling, matched-budget comparisons and governance
were copied selectively into `model_research/` and `evaluation_review.py`; its
broader research is indexed in `docs/consolidation/neural-rule-packing/`. This
bridge composes those pieces instead of creating a competing model-training
framework. Source on main is not adoption into a protected architecture. Any
intentional protected-core change must follow a separately reviewed policy and
preserve rollback/provenance.

The one Venture dashboard with internal tabs exists (Overview & agents, Research,
Finance, Tasks & Artifacts, Workspace setup). An Experiments view may eventually
display native records, not maintain a second experiment database; it is not built.
No manifest, API permission, Core execution surface or dashboard is added here.

## Two mutation tracks, one evidence vocabulary

**Agent/workflow track:** hold model checkpoint fixed; vary a prompt, skill,
retrieval procedure, tool contract or exploration policy. Record exact changed
component, model, task set, budget and evaluator identity. Measure task outcome,
unsafe actions, retries, latency/cost and evidence quality. Offline tree replay
cannot know unseen branch outcomes; the current three policies are fixed, not
learned. Fresh prospective task evaluation is required before accepting a policy.

**Model-weight track:** hold task protocol/evaluator fixed; change trainable
parameters through explicit scratch initialization or adaptation of an exact
base checkpoint. Pin model architecture/tokenizer, dataset permissions/splits,
optimizer/hyperparameters, seeds, environment and hardware. Store real tensor
checkpoints and validate inference after export. The implemented backend adapts
a locally trained tiny model. The pinned-donor helpers in
`model_research/pretrained/` are the future integration point, not a reason to
silently download a different base model.

**Meta-improvement track (not implemented):** changes to the improvement/search
strategy are separate experiments. Do not merge a task score increase with a
claim that the system's ability to improve itself increased. Require independent
future task families and matched total resource budgets. New evaluator/scoring
rules need their own review; the candidate cannot edit them to make itself win.

## Lifecycle and artifacts

1. A source-backed hypothesis identifies expected gain, competing explanation,
   controls and falsification conditions. Research prose is not an executable grant.
2. Freeze an experiment plan before execution: exact scope/source/model/data,
   train/dev/heldout split, finite budget, candidate count, metrics and vetoes.
3. Admit only a bounded task through Core. The current local example is manually
   run on synthetic data, so its native task ID is null rather than invented.
4. Construct/train candidates using only training data. Save failures and costs;
   do not cherry-pick seeds or adjust gates after seeing outcomes.
5. Select on development results; freeze a finalist before final evaluation.
6. Evaluate retained capabilities, safety-relevant regressions and resource use.
   Do not optimize repeatedly against a protected test set and call it held out.
7. Export a versioned model package/report. Separate measured facts, interpretations,
   unsupported claims, rejected candidates and next hypotheses.
8. Owner-review a minimized publication snapshot. Save/read back a real native
   Artifact, then separately approve Knowledge publication of its exact bundle.
9. Independent review and existing protected-core policy govern any promotion.
   A candidate result, artifact save or source commit never advances a baseline.
10. The next research step may use approved findings. Failed or negative results
    remain useful knowledge; they must not be rewritten as success.

Artifacts hold human-readable reports and provenance; large checkpoints and raw
private corpora stay in their proper approved storage, referenced by immutable
identities. The Knowledge graph links experiment, hypothesis, model, baseline,
dataset and evaluator using the retained report as evidence. Links such as tests,
uses and depends_on do not assert that a hypothesis is universally true.

**The Knowledge graph is not the model's weights.** Ingestion improves retrieval
availability. A weight change requires an explicitly prepared and approved dataset,
training job, checkpoint and evaluation. Do not automatically turn every retrieved
paper, private note or generated answer into training data. Licensing, consent,
source quality, deduplication and train/evaluation contamination need review.

## Protected boundary

The experimenter must not control its own tool grants, owner identity, budgets,
protected evaluator, test answers, immutable receipts or final approval. Current
hashes detect source/evidence mismatch in a cooperative local workflow; they are
not cryptographic authority or an adversarial OS sandbox. The synthetic holdout
is not physically hidden from the operator. Real candidate code needs separate
read-only input mounts, denied network/credential access, a hidden evaluator,
protected exposure accounting, finite compute and externally retained decisions.

Core's source_id/namespace filters are not privacy ACLs: its documented graph leg
can traverse cross-source connections. Keep private evaluation details and personal
memory outside optimizer-readable shared Knowledge. Redact before reviewing the
publication hash; never scrub after approval and then claim the same bytes were
approved. Restricted artifact writes must fail, not fall back to a global store.

The publication adapter currently accepts only synthetic summaries. Its NativePorts
methods are dependency-injection interfaces, not newly available KiroCrew tools.
The actual owner route must supply identity/auth checks, existing HTTP/MCP artifact
operations, bounded calls, credential custody and the validated Knowledge importer.
No default token lookup or database constructor is present. Tests use port doubles;
no live caller authorization or native persistent graph was tested this turn.

## Benchmarking and evidence levels

Keep separate measures for training quality, task accuracy/NLL, retention, safety,
inference latency/throughput/memory, numerical export parity, cost and real workflow
outcome. A smaller checkpoint is not a measured speedup; a model that loads is not
a capable assistant. Here latency means warm one-example next-token forward time,
not autoregressive tokens/second, GPU speed or a production SLO. Quantization and
hardware portability are unimplemented in this reference backend.

Label outputs: proposed; synthetic mechanism; real-model; hardware-validated;
independently replicated; native-accepted; or promoted, using the existing model
lab's evidence vocabulary where applicable. This run has actual gradient updates
on a deliberately small synthetic model, but does not establish a pretrained-donor,
real-world language capability, safety certification or recursive improvement.
The old replay tool provides retrospective-only evidence. Native-published and
promoted labels remain false until their separate checks genuinely succeed.

Repeated selection should reuse the false-discovery and robustness checks adapted
from the former model lab into `evaluation_review.py`; protected-evaluation
exposure accounting stays external, and no parallel promotion service belongs in
Venture. Report all experiment costs, including rejected candidates,
evaluation and startup overhead. Predeclare equal-budget controls for causal
claims such as whether replay, meta-learning or a new architecture caused a gain.

## Concrete reference result and limits

See [model-cycle evidence](evidence/model-cycle-v1.json). Three seeds, two candidate
learning rates, 24 worker processes and real safetensors checkpoints completed.
Mean target accuracy increased from 9.8958% to 30.5990% on 256 synthetic target
examples per seed. Maximum echo-retention loss was 0.78125 percentage points.
A larger development gain was rejected at 3.515625-point retention loss versus
the fixed 3-point limit. All saved checkpoints reloaded with zero maximum logit
error. This proves the local gradient/checkpoint/comparison/rejection path works.

It does NOT prove replay's advantage over equal-budget ordinary training, and
30.6% target accuracy is not task mastery. The final run repeats fixed data/seeds
to check reproducibility, not independent replication. No protected baseline was
advanced. No weights are committed into source or sent to KiroCrew Knowledge.

## Next steps in dependency order

1. Run the complete apps checks in a full reviewed checkout, including the Research
   library tests (`venture-control/modules/research/research_improvement/tests/`)
   and source hygiene. Keep Actions unchanged; do not arm research jobs.
2. Bind the reference job to an existing native task and owner route. Verify real
   identities, budget/cancellation, exact paths, receipts and artifact/graph readback.
3. Evaluate one real agent/workflow change on held-out tasks with frozen models;
   compare to an equal-budget baseline and record failures as well as improvements.
4. Select a specific licensed pretrained donor with the owner. Pin tokenizer,
   revisions and permissioned data; specify available hardware/memory/cost limits.
   Connect the donor helpers in `model_research/pretrained/` through a reviewed
   backend rather than allowing arbitrary model-loading code in this synthetic worker.
5. Add protected evaluator isolation and existing sequential governance for repeated
   search, then test a bounded meta-improvement strategy on genuinely new families.
6. Only after that evidence consider a limited approved promotion and prospective
   rollback/canary. No unlimited self-modification, unattended model training or
   self-approved production promotion is part of the current implementation.

## Primary implementation sources inspected

KiroCrew revision 0e2bd2634e9e190cd9ff0918f8ac618211e6b6ad:
`docs/system-specs/modules/artifacts.md`, `knowledge.md`, and the Knowledge bundle
validator. Existing owner-reviewed example: kirocrew_apps
`learning-hub/backend/publication_routes.py` at 88524f413d8a385fd7386ec1cc4ed369157f70c1.
Model ownership: neural-rule-packing-lab README and
`docs/operations/PROTECTED_CORE_POLICY.md` at 64f929575aa7e0f90255310f70335265c4ebaafe.
The new worker was published at 85aaba9879afffae008251109da46a173e01722e. That
repository was deleted on 2026-09-20, so these pins are provenance only; the worker
is now `venture-control/modules/research/research_improvement/backends/tiny_context.py`.

Official APIs checked: https://huggingface.co/docs/safetensors/api/torch and
https://docs.pytorch.org/docs/stable/generated/torch.use_deterministic_algorithms.html.
Deterministic settings alone do not establish cross-version/hardware equivalence.
These documents guide interface choice, not certification of an installed system.
